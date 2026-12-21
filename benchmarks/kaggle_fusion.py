"""Run the fixed-mean, image-only CASIA JPEG validation wiring check on Kaggle.

Attach jayaprakashpondy/casia2-dataset version 1 with Add Input (do not upload
images). From a clean detached checkout of the public repo at a full commit
SHA in /tmp, install the project in a Python 3.10–3.12 environment. Run:

    python -m benchmarks.kaggle_fusion --source '/kaggle/input/casia2-dataset/CASIA2 Dataset'

Use the actual mounted directory containing Au/ and Tp/; no archive extraction,
file renaming, alternate dataset search or missing-sample substitution takes place.
Default: 12 authentic + 12 manipulated validation IDs. --per-class scales the
balanced pilot; --all-validation requires every validation ID (v1 lacks some).
An optional trusted --ai-deep-checkpoint requires installing '.[deep]'. Without
one, ai_deep is explicitly omitted. No model selection or threshold search.
Only the checked JSON report leaves /tmp. Do not publish input images or weights.
"""

import argparse
import csv
import hashlib
import json
import math
import platform
import subprocess
import sys
from collections import defaultdict
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from benchmarks import run_benchmark

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/splits/casia2.csv"
DATASET = "jayaprakashpondy/casia2-dataset"
# Anonymous v1 datasets/list inventory, SHA-256 of sorted '<ID>\t<size>\n' lines.
PILOT_INVENTORY_SHA256 = "296617405cd02812fd0ee1387c2ab076a5a663a81077c57494e0bf26cc033b02"


def digest(path):
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            hasher.update(block)
    return hasher.hexdigest()


def rank(text):
    return hashlib.sha256(text.encode("utf-8")).digest()


def select(per_class):
    with MANIFEST.open(newline="", encoding="utf-8") as stream:
        rows = [r for r in csv.DictReader(stream) if r["split"] == "validation"]
    selected = {}
    for label, folder in enumerate(("Au", "Tp")):
        groups = defaultdict(list)
        for row in rows:
            if row["sample_id"].startswith(f"casia2/{folder}/"):
                groups[row["source_group"]].append(row["sample_id"])
        # One ID per group before a second from any group, independently by class.
        ordered = sorted((depth, rank(group), sid, group) for group, ids in groups.items()
                         for depth, sid in enumerate(sorted(ids, key=rank)))
        if per_class is not None and not 1 <= per_class <= len(ordered):
            raise ValueError(f"requested {per_class} per class; {folder} has {len(ordered)} validation IDs")
        for _, _, sid, group in ordered[:per_class]:
            selected[sid] = {"label": label, "source_group": group}
    return selected


def stage(source, staging, selected):
    source = source.resolve(strict=True)
    for folder in ("Au", "Tp"):
        (staging / "casia2" / folder).mkdir(parents=True)
    for sid, item in selected.items():
        relative = Path(sid).relative_to("casia2")
        path = source / relative
        if not path.is_file():
            raise ValueError(f"missing exact validation filename: {path}; refusing to substitute")
        with Image.open(path) as image:
            if image.format != "JPEG":
                raise ValueError(f"{sid}: encoded as {image.format}, not JPEG")
        item.update(bytes=path.stat().st_size, sha256=digest(path))
        (staging / sid).symlink_to(path)
    fingerprint = hashlib.sha256("".join(f"{sid}\t{selected[sid]['bytes']}\n"
                                         for sid in sorted(selected)).encode()).hexdigest()
    if len(selected) == 24 and fingerprint != PILOT_INVENTORY_SHA256:
        raise ValueError("pilot filename/byte-size inventory differs from public v1 listing")
    return fingerprint


def check_report(report, selected, names):
    rows = report["sample_scores"]
    if (len(rows) != len(selected) or {r['sample_id'] for r in rows} != selected.keys()
            or report['annotated'] != 0):
        raise ValueError("benchmark coverage differs from the image-only frozen selection")
    for row in rows:
        sid, scores = row["sample_id"], row["scores"]
        if row["label"] != selected[sid]["label"] or set(scores) != {*names, "fusion"}:
            raise ValueError(f"{sid}: label or analyzer set differs from the pilot")
        available = [scores[name] for name in names if scores[name] is not None]
        fused = scores["fusion"]
        if available:
            if fused is None or not math.isclose(fused, sum(available) / len(available), abs_tol=1e-12):
                raise ValueError(f"{sid}: fusion does not match the mean of available scores")
        elif fused is not None:
            raise ValueError(f"{sid}: fusion returned a score without evidence")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="mounted v1/CASIA2 Dataset directory")
    parser.add_argument("--output-dir", type=Path, default=Path("/kaggle/working/aletheia-fusion"))
    size = parser.add_mutually_exclusive_group()
    size.add_argument("--per-class", type=int, default=12)
    size.add_argument("--all-validation", action="store_true")
    parser.add_argument("--ai-deep-checkpoint", type=Path, help="optional trusted weights; keep stored settings")
    args = parser.parse_args()
    if not (3, 10) <= sys.version_info[:2] < (3, 13):
        parser.error("use the supported Python 3.10–3.12 environment")

    def git(*args):
        return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()

    if git("status", "--porcelain"):
        parser.error("run the committed code from a clean checkout in /tmp")
    commit = git("rev-parse", "HEAD")
    selected = select(None if args.all_validation else args.per_class)
    names = ["jpeg_struct", "copymove_noise"]
    options = []
    checkpoint = None
    if args.ai_deep_checkpoint is not None:
        checkpoint = {"file": args.ai_deep_checkpoint.name, "sha256": digest(args.ai_deep_checkpoint)}
        names.append("ai_deep")
        options = ["--ai-deep-checkpoint", str(args.ai_deep_checkpoint)]
    with TemporaryDirectory(prefix="aletheia-fusion-", dir="/tmp") as tmp:
        staging = Path(tmp) / "validation"
        reports = Path(tmp) / "reports"
        fingerprint = stage(args.source, staging, selected)
        run_benchmark.main(["--dataset", "casia2", "--attack", "none", "--analyzers", *names,
                            "--data-root", str(staging), "--output-dir", str(reports),
                            "--config", str(ROOT / "configs/default.yaml"),
                            "--dataset-config", str(ROOT / "configs/datasets.yaml"),
                            "--fusion", "--sample-scores", *options])
        path, = reports.glob("*.json")
        report = json.loads(path.read_text(encoding="utf-8"))
        check_report(report, selected, names)
    report["provenance"] = {
        "purpose": "image-level technical verification only, not an effectiveness evaluation",
        "dataset_source": DATASET, "dataset_version": 1, "source_directory": str(args.source.resolve()),
        "source_layout": "CASIA2 Dataset/{Au,Tp}", "split": "validation", "masks": "not provided",
        "selection": "all validation" if args.all_validation else f"group-round-robin, {args.per_class} per class",
        "manifest": "data/splits/casia2.csv", "manifest_sha256": digest(MANIFEST),
        "git_commit": commit, "python": platform.python_version(),
        "versions": {p: version(p) for p in ["numpy", "Pillow", "PyYAML"] + (["torch"] if checkpoint else [])},
        "inventory_sha256": fingerprint, "source_files": selected,
        "ai_deep": checkpoint if checkpoint else "omitted: no checkpoint supplied",
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    destination = args.output_dir / path.name
    destination.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(destination)


if __name__ == "__main__":
    main()
