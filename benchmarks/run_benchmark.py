"""Run registered forensic analyzers and write one JSON report per invocation."""

import argparse
import json
import os
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import yaml

from aletheia.analyzers.registry import create_analyzer, list_analyzers
from aletheia.attacks.suite import apply_profile, list_profiles
from aletheia.core.base import BaseDataset, BaseForensicAnalyzer
from aletheia.core.io import load_image, load_mask
from aletheia.core.metrics import image_metrics, pixel_metrics
from aletheia.core.schema import BenchmarkMetrics
from aletheia.datasets import create_dataset

REPORT_FORMAT = "aletheia.benchmark.v1"


@dataclass
class _Accumulator:
    labels: list[int] = field(default_factory=list)
    scores: list[float] = field(default_factory=list)
    scored: int = 0
    heatmaps: int = 0
    pixel_evaluated: int = 0
    sums: dict[str, float] = field(default_factory=dict)
    counts: dict[str, int] = field(default_factory=dict)

    def add_pixel_metrics(self, values: dict[str, float | None]) -> None:
        self.pixel_evaluated += 1
        for key, value in values.items():
            if value is not None:
                self.sums[key] = self.sums.get(key, 0.0) + value
                self.counts[key] = self.counts.get(key, 0) + 1

    def result(self, total: int, image_threshold: float) -> dict:
        image = image_metrics(self.labels, self.scores, threshold=image_threshold) if self.scores else {}
        pixel = {key: value / self.counts[key] for key, value in self.sums.items()}
        metrics = BenchmarkMetrics(
            image_auc=image.get("auc"), image_f1=image.get("f1"), image_accuracy=image.get("accuracy"),
            pixel_iou=pixel.get("iou"), pixel_f1=pixel.get("f1"), pixel_mcc=pixel.get("mcc"),
        )
        return {
            "scored": self.scored, "abstained": total - self.scored,
            "image_evaluated": len(self.scores), "heatmaps": self.heatmaps,
            "pixel_evaluated": self.pixel_evaluated, "metrics": asdict(metrics),
        }


def evaluate(dataset: BaseDataset, analyzers: Sequence[BaseForensicAnalyzer], *,
             attack: str, image_threshold: float, pixel_threshold: float) -> dict:
    """Pool labeled scores; macro-average defined pixel metrics over annotated images.

    Missing scores, heatmaps, labels or masks are never replaced with zeros. Image
    and localization coverage are independent. Each analyzer sees the same image.
    """
    totals = [_Accumulator() for _ in analyzers]
    sample_count = labeled = annotated = 0
    for sample in dataset:
        sample_count += 1
        labeled += sample.label is not None
        annotated += sample.mask_path is not None
        image = apply_profile(attack, load_image(sample.path))
        shape = image.rgb.shape[:2]
        mask = None
        for analyzer, stats in zip(analyzers, totals, strict=True):
            result = analyzer.analyze(image)
            if result.score is not None:
                stats.scored += 1
                if sample.label is not None:
                    stats.labels.append(sample.label)
                    stats.scores.append(result.score)
            if result.heatmap is not None:
                if result.heatmap.shape != shape:
                    raise ValueError(f"{analyzer.name}: heatmap for {sample.sample_id} must have shape {shape}")
                stats.heatmaps += 1
                if sample.mask_path is not None:
                    if mask is None:
                        mask = load_mask(sample.mask_path, shape)
                    stats.add_pixel_metrics(pixel_metrics(mask, result.heatmap, threshold=pixel_threshold))
    if not sample_count:
        raise ValueError("dataset contains no samples")
    return {
        "samples": sample_count, "labeled": labeled, "annotated": annotated,
        "analyzers": {analyzer.name: stats.result(sample_count, image_threshold)
                      for analyzer, stats in zip(analyzers, totals, strict=True)},
    }


def _settings(path: Path) -> tuple[Path, Path, float, float]:
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError(f"{path}: expected a mapping")
    runtime, thresholds = config.get("runtime"), config.get("thresholds")
    if not isinstance(runtime, dict) or not isinstance(thresholds, dict):
        raise ValueError(f"{path}: expected runtime and thresholds mappings")
    for key in ("data_root", "output_dir"):
        if not isinstance(runtime.get(key), str) or not runtime[key].strip():
            raise ValueError(f"{path}: runtime.{key} must be a nonempty path")
    for key in ("image", "pixel"):
        value = thresholds.get(key)
        if type(value) not in (int, float) or not 0 <= value <= 1:
            raise ValueError(f"{path}: thresholds.{key} must be a number in [0, 1]")
    return Path(runtime["data_root"]), Path(runtime["output_dir"]), thresholds["image"], thresholds["pixel"]


def _save(report: dict, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{report['dataset']}-{report['attack']}-{report['run_id']}.json"
    # A concurrent summarizer should only ever see complete JSON documents.
    temp = path.with_suffix(".tmp")
    try:
        with temp.open("w", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, allow_nan=False)
            stream.write("\n")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return path


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=("casia2", "columbia", "comofod", "autosplice", "cocoglide"), required=True)
    names = list_analyzers()
    parser.add_argument("--analyzers", nargs="+", choices=names, default=names, help="default: all registered analyzers")
    parser.add_argument("--attack", choices=list_profiles(), default="none")
    parser.add_argument("--config", type=Path, default=Path("configs/default.yaml"))
    parser.add_argument("--dataset-config", type=Path, default=Path("configs/datasets.yaml"))
    parser.add_argument("--data-root", type=Path, help="replace runtime.data_root")
    parser.add_argument("--output-dir", type=Path, help="replace runtime.output_dir")
    args = parser.parse_args(argv)
    if len(set(args.analyzers)) != len(args.analyzers):
        parser.error("select each analyzer only once")
    try:
        data_root, output_dir, image_threshold, pixel_threshold = _settings(args.config)
        data_root = args.data_root or Path(os.environ.get("ALETHEIA_DATA_ROOT") or data_root)
        output_dir = args.output_dir or Path(os.environ.get("ALETHEIA_OUTPUT_DIR") or output_dir)
        dataset = create_dataset(args.dataset, args.dataset_config, data_root=data_root)
        analyzers = [create_analyzer(name) for name in args.analyzers]
        summary = evaluate(dataset, analyzers, attack=args.attack, image_threshold=image_threshold,
                           pixel_threshold=pixel_threshold)
        path = _save({
            "format": REPORT_FORMAT, "run_id": uuid4().hex,
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "dataset": args.dataset, "attack": args.attack,
            "config": str(args.config.resolve()), "dataset_config": str(args.dataset_config.resolve()),
            "data_root": str(data_root.resolve()),
            "thresholds": {"image": image_threshold, "pixel": pixel_threshold},
            "pixel_aggregation": "macro_per_image", **summary,
        }, output_dir)
    except (OSError, ValueError, NotImplementedError, yaml.YAMLError) as exc:
        parser.exit(1, f"benchmark: {exc}\n")
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
