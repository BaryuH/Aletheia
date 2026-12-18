"""Run ELA, JPEG Ghost and double quantization separately on one dataset.

python -m aletheia.analyzers.jpeg_struct.experiment --dataset casia2 --data-root data/raw_jpeg
       [--every N] [--output-dir outputs]

Writes, for one run_id:
  outputs/<dataset>-none-<run_id>.json        the shared benchmark report (aletheia-aggregate reads it)
  outputs/jpeg_struct_<dataset>_<run_id>/
      samples.csv     one row per image: label, each method's score, pixel metrics, JPEG facts
      run.json        command, code version, thresholds, and the sample_id list
All methods see the same images in the same order; nothing is tuned on these results.
"""

import argparse
import csv
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from aletheia.core.base import BaseDataset, BaseForensicAnalyzer
from aletheia.core.io import LoadedImage, load_mask
from aletheia.core.metrics import image_metrics, pixel_metrics
from aletheia.datasets import create_dataset
from benchmarks.run_benchmark import REPORT_FORMAT, _save, _settings, evaluate

from .analyzer import JpegStructAnalyzer

VARIANTS = {"jpeg_ela": ("ela",), "jpeg_ghost": ("ghost",), "jpeg_dq": ("double_quant",)}


class Tracked(BaseDataset):
    """Yields every n-th sample and remembers which one the analyzers are looking at."""

    def __init__(self, dataset: BaseDataset, every: int):
        self.dataset, self.every, self.current, self.samples = dataset, every, None, []

    def __iter__(self):
        for index, sample in enumerate(self.dataset):
            if index % self.every == 0:
                self.current = sample
                self.samples.append(sample)
                yield sample


class Recorder(BaseForensicAnalyzer):
    """Passes results through unchanged and keeps per-image numbers for error analysis."""

    def __init__(self, inner: JpegStructAnalyzer, tracked: Tracked, pixel_threshold: float):
        self.inner, self.tracked, self.threshold = inner, tracked, pixel_threshold
        self.name = inner.name
        self.rows: dict[str, dict] = {}

    def analyze(self, image: LoadedImage):
        result = self.inner.analyze(image)
        sample = self.tracked.current
        row = {"score": result.score, "status": result.details.get("status")}
        method = self.inner.methods[0]
        for key in ("estimated_quality", "standard_table", "recompressed"):
            row[key] = result.details.get(key)
        extra = result.details.get(method, {})
        row["ghost_quality"] = extra.get("ghost_quality")
        row["periods"] = len(extra.get("periods", {}) or {})
        if result.heatmap is not None and sample.mask_path is not None:
            mask = load_mask(sample.mask_path, result.heatmap.shape)
            row.update(pixel_metrics(mask, result.heatmap, threshold=self.threshold))
            row["mask_fraction"] = float(mask.mean())
            row["heat_in"] = float(result.heatmap[mask].mean()) if mask.any() else None
            row["heat_out"] = float(result.heatmap[~mask].mean()) if (~mask).any() else None
            # Threshold-free: do pixels inside the mask get higher values than outside?
            row["pixel_auc"] = image_metrics(mask.ravel(), result.heatmap.ravel())["auc"]
        self.rows[sample.sample_id] = row
        return result


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset", required=True, choices=("casia2", "columbia", "comofod", "autosplice"))
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    parser.add_argument("--config", type=Path, default=Path("configs/default.yaml"))
    parser.add_argument("--variant", choices=VARIANTS,
                        help="run one method with this config's thresholds (default: all share the pair)")
    parser.add_argument("--thresholds-chosen-on", choices=("validation",),
                        help="declare the selection split for locked thresholds; omit if not documented")
    parser.add_argument("--dataset-config", type=Path, default=Path("configs/datasets.yaml"))
    parser.add_argument("--every", type=int, default=1, help="use every n-th sample (quick trial runs)")
    argv = sys.argv[1:] if argv is None else argv
    args = parser.parse_args(argv)
    if args.every < 1:
        parser.error("--every must be positive")

    _, _, image_threshold, pixel_threshold = _settings(args.config)
    tracked = Tracked(create_dataset(args.dataset, args.dataset_config, data_root=args.data_root), args.every)
    variants = VARIANTS if args.variant is None else {args.variant: VARIANTS[args.variant]}
    recorders = [Recorder(JpegStructAnalyzer(methods, name), tracked, pixel_threshold)
                 for name, methods in variants.items()]
    thresholds = {"image": image_threshold, "pixel": pixel_threshold, "chosen_on": args.thresholds_chosen_on}
    started = datetime.now(timezone.utc)
    summary = evaluate(tracked, recorders, attack="none",
                       image_threshold=image_threshold, pixel_threshold=pixel_threshold)
    run_id = uuid4().hex
    report = {
        "format": REPORT_FORMAT, "run_id": run_id, "created_utc": started.isoformat(),
        "dataset": args.dataset, "attack": "none",
        "config": str(args.config.resolve()), "dataset_config": str(args.dataset_config.resolve()),
        "data_root": str(args.data_root.resolve()),
        "thresholds": thresholds,
        "pixel_aggregation": "macro_per_image", **summary,
    }
    print(_save(report, args.output_dir))

    folder = args.output_dir / f"jpeg_struct_{args.dataset}_{run_id}"
    folder.mkdir(parents=True)
    columns = ["sample_id", "label", "has_mask"]
    fields = ["score", "status", "estimated_quality", "standard_table", "recompressed", "ghost_quality",
              "periods", "iou", "f1", "mcc", "pixel_auc", "heat_in", "heat_out", "mask_fraction"]
    with (folder / "samples.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns + [f"{r.name}.{f}" for r in recorders for f in fields])
        for sample in tracked.samples:
            row = [sample.sample_id, sample.label, sample.mask_path is not None]
            for recorder in recorders:
                values = recorder.rows.get(sample.sample_id, {})
                row += [values.get(f) for f in fields]
            writer.writerow(row)
    (folder / "run.json").write_text(json.dumps({
        "run_id": run_id, "command": [sys.executable, "-m", __spec__.name, *argv],
        "started_utc": started.isoformat(), "finished_utc": datetime.now(timezone.utc).isoformat(),
        "commit": _git("rev-parse", "HEAD"), "uncommitted_changes": bool(_git("status", "--porcelain")),
        "variants": variants, "config": report["config"], "thresholds": thresholds,
        "every": args.every, "sample_ids": [s.sample_id for s in tracked.samples],
    }, indent=1), encoding="utf-8")
    print(folder)
    return 0


if __name__ == "__main__":
    sys.exit(main())
