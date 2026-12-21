"""Train the three AI-deep variants and benchmark AutoSplice and/or CocoGlide."""

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory, mkdtemp
from zipfile import BadZipFile, ZipFile

from PIL import Image

from aletheia.datasets import create_dataset

from .config import REPO_ROOT, add_training_arguments, resolve_training_arguments, training_cli
from .model import VARIANTS, resolve_device

_DATASET_CONFIG = REPO_ROOT / "configs/datasets.yaml"


def _manifest(dataset: str) -> Path:
    return REPO_ROOT / "data/splits" / f"{dataset}.csv"


def _rows(dataset: str) -> list[dict[str, str]]:
    with _manifest(dataset).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _run(module: str, *args: str | Path | int, stdout=None) -> None:
    subprocess.run([sys.executable, "-m", module, *map(str, args)], cwd=REPO_ROOT, check=True, stdout=stdout)


def _extract(archive: Path, target: Path, folders: tuple[str, ...]) -> None:
    # Read only the flat release folders we use, independently of the ZIP's outer wrapper.
    for folder in folders:
        (target / folder).mkdir(parents=True)
    with ZipFile(archive) as release:
        for entry in release.infolist():
            path = PurePosixPath(entry.filename)
            if entry.is_dir() or path.parent.name not in folders or path.name.startswith("."):
                continue
            if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue
            if "\\" in path.name or ":" in path.name:
                raise ValueError(f"{archive}: invalid member name {entry.filename!r}")
            with release.open(entry) as src, (target / path.parent.name / path.name).open("xb") as out:
                shutil.copyfileobj(src, out)


def _verify(dataset: str, root: Path, expected: set[str]) -> None:
    paths = {sample.sample_id: sample.mask_path for sample in create_dataset(dataset, _DATASET_CONFIG, root)}
    if paths.keys() != expected:
        missing = sorted(expected - paths.keys())[:3]
        extra = sorted(paths.keys() - expected)[:3]
        raise ValueError(f"{root}: IDs do not match the frozen manifest; missing={missing}, extra={extra}")
    for sample_id, mask in paths.items():
        if sample_id.startswith(f"{dataset}/manipulated/") and mask is None:
            raise ValueError(f"{root}: no mask for {sample_id}")
    print(f"Verified {root}: {len(paths)} images, {sum(mask is not None for mask in paths.values())} masks",
          flush=True)


def _autosplice(source: Path, scratch: Path, splits: dict[str, set[str]]) -> Path:
    if source.is_dir():
        for name, folder in (("train", "train"), ("validation", "val"), ("test", "test")):
            _verify("autosplice", source / folder, splits[name])
        return source

    root = scratch / "autosplice-split"
    with TemporaryDirectory(dir=scratch) as extracted:
        release = Path(extracted)
        _extract(source, release, ("Authentic", "Forged_JPEG75", "Mask"))
        _run("aletheia.datasets.stage_autosplice", "--source", release, "--manifest",
             _manifest("autosplice"), "--output-root", root)
    return root


def _cocoglide(source: Path, scratch: Path) -> Path:
    rows = _rows("cocoglide")
    expected = {row["sample_id"] for row in rows}
    if source.is_dir():
        root = source
    else:
        root = scratch / "cocoglide-test"
        dataset = root / "cocoglide"
        for folder in ("authentic", "manipulated", "masks"):
            (dataset / folder).mkdir(parents=True)
        originals = {row["source_group"]: Path(row["sample_id"]).stem for row in rows
                     if row["sample_id"].startswith("cocoglide/authentic/")}
        with TemporaryDirectory(dir=scratch) as extracted:
            release = Path(extracted)
            _extract(source, release, ("real", "fake", "mask"))
            for row in rows:
                sample_id = row["sample_id"]
                _, category, name = sample_id.split("/")
                image = release / ("real" if category == "authentic" else "fake") / name
                os.link(image, root / sample_id)
                if category == "manipulated":
                    mask = release / "mask" / f"{originals[row['source_group']]}_mask.png"
                    with Image.open(image) as edited, Image.open(mask) as annotation:
                        if (annotation.size != edited.size
                                or annotation.mode not in ("1", "L", "I", "I;16", "I;16L", "I;16B")):
                            raise ValueError(f"{mask}: expected a grayscale mask matching {name} ({edited.size})")
                    os.link(mask, dataset / "masks" / name)
    _verify("cocoglide", root, expected)
    return root


def _checkpoints(root: Path, splits: dict[str, set[str]]) -> dict[str, Path]:
    checkpoints = {}
    for variant in VARIANTS:
        matches = sorted((root / variant).glob("*/best.pt"))
        if len(matches) != 1:
            raise ValueError(f"{root / variant}: expected exactly one training run with best.pt, found {len(matches)}")
        checkpoint = matches[0]
        report_path = checkpoint.with_name("report.json")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if report["variant"] != variant:
            raise ValueError(f"{report_path}: expected model variant {variant}")
        for label, split in (("train", "train"), ("val", "validation")):
            if set(report["splits"][label]["sample_ids"]) != splits[split]:
                raise ValueError(f"{report_path}: {label} IDs do not match the frozen AutoSplice manifest")
        checkpoints[variant] = checkpoint
    return checkpoints


def _benchmark(dataset: str, data_root: Path, run_root: Path, checkpoints: dict[str, Path],
               device: str, predictions: bool) -> None:
    reports = run_root / f"{dataset}-test"
    artifacts = ("--prediction-dir", reports / "predictions") if predictions else ()
    for variant, checkpoint in checkpoints.items():
        print(f"Benchmark {dataset} / {variant}: {checkpoint}", flush=True)
        _run("benchmarks.run_benchmark", "--dataset", dataset, "--analyzers", "ai_deep",
             "--attack", "none", "--data-root", data_root, "--ai-deep-checkpoint", checkpoint,
             "--ai-deep-device", device, "--output-dir", reports, *artifacts)
    csv_path = run_root / f"{dataset}-comparison.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        _run("benchmarks.aggregate_results", "--output-dir", reports, stdout=stream)
    print(f"Comparison: {csv_path}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--autosplice", type=Path, help="AutoSplice.zip or an already staged train/val/test root")
    parser.add_argument("--cocoglide", type=Path, help="CocoGlide.zip or an already staged parent of cocoglide/")
    parser.add_argument("--checkpoints-from", type=Path,
                        help="existing run containing <variant>/<id>/best.pt and report.json; skip training")
    parser.add_argument("--output-dir", type=Path, default=REPO_ROOT / "outputs", help="parent for a new result directory")
    parser.add_argument("--work-dir", type=Path, help="parent for temporary data (defaults to the system temp directory)")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--save-predictions", action="store_true", help="save full-resolution heatmaps and binary masks")
    add_training_arguments(parser)
    args = parser.parse_args()
    if not (args.autosplice or args.cocoglide):
        parser.error("provide --autosplice and/or --cocoglide")
    if args.autosplice is None and args.checkpoints_from is None:
        parser.error("CocoGlide-only runs require --checkpoints-from; train on AutoSplice, never on CocoGlide")
    training_options = {}
    if args.checkpoints_from is None:
        for variant in VARIANTS:
            variant_args = argparse.Namespace(**vars(args))
            resolve_training_arguments(parser, variant_args, variant=variant)
            training_options[variant] = training_cli(variant_args)

    try:
        device = resolve_device(args.device).type
        splits = {split: set() for split in ("train", "validation", "test")}
        for row in _rows("autosplice"):
            splits[row["split"]].add(row["sample_id"])
        checkpoints = (_checkpoints(args.checkpoints_from.resolve(), splits)
                       if args.checkpoints_from is not None else None)
        output = args.output_dir.resolve()
        output.mkdir(parents=True, exist_ok=True)
        run_root = Path(mkdtemp(dir=output, prefix="ai-deep-"))
        print(f"Results: {run_root}", flush=True)
        with TemporaryDirectory(dir=args.work_dir, prefix="aletheia-data-") as temp:
            scratch = Path(temp).resolve()
            auto_root = (_autosplice(args.autosplice.resolve(), scratch, splits)
                         if args.autosplice is not None else None)
            coco_root = _cocoglide(args.cocoglide.resolve(), scratch) if args.cocoglide is not None else None
            if checkpoints is None:
                for variant, options in training_options.items():
                    _run("aletheia.analyzers.ai_deep.train", "--variant", variant, "--device", device,
                         "--split-root", auto_root, "--output-dir", run_root / variant, *options)
                checkpoints = _checkpoints(run_root, splits)
            if auto_root is not None:
                _benchmark("autosplice", auto_root / "test", run_root, checkpoints, device, args.save_predictions)
            if coco_root is not None:
                _benchmark("cocoglide", coco_root, run_root, checkpoints, device, args.save_predictions)
    except (OSError, ValueError, TypeError, KeyError, BadZipFile, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"ai-deep pipeline: {exc}\n")


if __name__ == "__main__":
    main()
