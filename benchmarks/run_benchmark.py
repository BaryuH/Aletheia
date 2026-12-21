"""Run registered forensic analyzers and write one JSON report per invocation."""

import argparse
import json
import os
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

import numpy as np
import yaml
from numpy.typing import NDArray
from PIL import Image

from aletheia.analyzers.ai_deep import AIDeepAnalyzer
from aletheia.analyzers.registry import create_analyzer, list_analyzers
from aletheia.attacks.suite import apply_profile, list_profiles
from aletheia.core.base import BaseDataset, BaseForensicAnalyzer
from aletheia.core.io import load_image, load_mask
from aletheia.core.metrics import image_metrics, pixel_metrics
from aletheia.core.schema import BenchmarkMetrics
from aletheia.datasets import create_dataset
from aletheia.fusion import mean_score

REPORT_FORMAT = "aletheia.benchmark.v1"


@dataclass
class _CheckpointRun:
    analyzer: AIDeepAnalyzer
    path: Path
    prediction_dir: Path | None
    predictions: dict[str, dict[str, str]] = field(default_factory=dict)

    def save_prediction(self, sample_id: str, heatmap: NDArray[np.floating], directory: Path) -> None:
        stem = f"sample-{sha256(sample_id.encode('utf-8')).hexdigest()}"
        heatmap_path = directory / f"{stem}.npy"
        mask_path = directory / f"{stem}.png"
        np.save(heatmap_path, heatmap, allow_pickle=False)
        mask = np.empty(heatmap.shape, dtype=np.uint8)
        np.greater_equal(heatmap, self.analyzer.pixel_threshold, out=mask)
        mask *= 255
        Image.fromarray(mask).save(mask_path)
        self.predictions[sample_id] = {"heatmap": str(heatmap_path), "mask": str(mask_path)}

    def metadata(self) -> dict:
        result = {
            "checkpoint": str(self.path), "variant": self.analyzer.variant,
            "thresholds": {"image": self.analyzer.image_threshold, "pixel": self.analyzer.pixel_threshold},
        }
        if self.prediction_dir is not None:
            result.update(prediction_dir=str(self.prediction_dir), predictions=self.predictions)
        return result


@dataclass
class _Accumulator:
    image_threshold: float
    pixel_threshold: float
    labels: list[int] = field(default_factory=list)
    scores: list[float] = field(default_factory=list)
    scored: int = 0
    heatmaps: int = 0
    pixel_evaluated: int = 0
    sums: dict[str, float] = field(default_factory=dict)
    counts: dict[str, int] = field(default_factory=dict)

    def add_score(self, label: int | None, score: float | None) -> None:
        if score is not None:
            self.scored += 1
            if label is not None:
                self.labels.append(label)
                self.scores.append(score)

    def add_pixel_metrics(self, values: dict[str, float | None]) -> None:
        self.pixel_evaluated += 1
        for key, value in values.items():
            if value is not None:
                self.sums[key] = self.sums.get(key, 0.0) + value
                self.counts[key] = self.counts.get(key, 0) + 1

    def result(self, total: int) -> dict:
        image = image_metrics(self.labels, self.scores, threshold=self.image_threshold) if self.scores else {}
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
             attack: str, image_threshold: float, pixel_threshold: float,
             checkpoint: _CheckpointRun | None = None, fusion: bool = False,
             fusion_threshold: float | None = None, sample_scores: bool = False) -> dict:
    """Pool labeled scores; macro-average defined pixel metrics over annotated images.

    Missing scores, heatmaps, labels or masks are never replaced with zeros. Image
    and localization coverage are independent. Each analyzer sees the same image.
    Fusion uses only the selected analyzers' raw scores from that image.
    """
    runs = []
    for analyzer in analyzers:
        loaded = checkpoint if checkpoint is not None and analyzer is checkpoint.analyzer else None
        stats = (_Accumulator(loaded.analyzer.image_threshold, loaded.analyzer.pixel_threshold)
                 if loaded is not None else _Accumulator(image_threshold, pixel_threshold))
        runs.append((analyzer, stats, loaded))
    if fusion_threshold is None:
        fusion_threshold = image_threshold
    fused = _Accumulator(fusion_threshold, pixel_threshold) if fusion else None
    histogram = [0] * (len(runs) + 1) if fusion else []
    records = [] if sample_scores else None
    sample_count = labeled = annotated = 0
    for sample in dataset:
        sample_count += 1
        labeled += sample.label is not None
        annotated += sample.mask_path is not None
        image = apply_profile(attack, load_image(sample.path))
        shape = image.rgb.shape[:2]
        mask = None
        scores = {} if fusion or sample_scores else None
        for analyzer, stats, loaded in runs:
            result = analyzer.analyze(image)
            stats.add_score(sample.label, result.score)
            if scores is not None:
                scores[analyzer.name] = float(result.score) if result.score is not None else None
            if result.heatmap is not None:
                if result.heatmap.shape != shape:
                    raise ValueError(f"{analyzer.name}: heatmap for {sample.sample_id} must have shape {shape}")
                stats.heatmaps += 1
                if loaded is not None and loaded.prediction_dir is not None:
                    loaded.save_prediction(sample.sample_id, result.heatmap, loaded.prediction_dir)
                if sample.mask_path is not None:
                    if mask is None:
                        mask = load_mask(sample.mask_path, shape)
                    stats.add_pixel_metrics(pixel_metrics(mask, result.heatmap, threshold=stats.pixel_threshold))
            del result  # Release this analyzer's heatmap before running the next.
        if scores is not None:
            if fused is not None:
                score, contributors = mean_score(scores.values())
                fused.add_score(sample.label, score)
                histogram[contributors] += 1
                scores["fusion"] = score
            if records is not None:
                records.append({"sample_id": sample.sample_id, "label": sample.label, "scores": scores})
    if not sample_count:
        raise ValueError("dataset contains no samples")
    results = {}
    for analyzer, stats, loaded in runs:
        result = stats.result(sample_count)
        if loaded is not None:
            result.update(loaded.metadata())
        results[analyzer.name] = result
    if fused is not None:
        results["fusion"] = {
            **fused.result(sample_count),
            "thresholds": {"image": fused.image_threshold, "pixel": None},
            "contributors_histogram": {str(n): count for n, count in enumerate(histogram)},
        }
    summary = {"samples": sample_count, "labeled": labeled, "annotated": annotated, "analyzers": results}
    if records is not None:
        summary["sample_scores"] = records
    return summary


def _read_settings(path: Path) -> tuple[Path, Path, float, float, float]:
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError(f"{path}: expected a mapping")
    runtime, thresholds = config.get("runtime"), config.get("thresholds")
    if not isinstance(runtime, dict) or not isinstance(thresholds, dict):
        raise ValueError(f"{path}: expected runtime and thresholds mappings")
    for key in ("data_root", "output_dir"):
        if not isinstance(runtime.get(key), str) or not runtime[key].strip():
            raise ValueError(f"{path}: runtime.{key} must be a nonempty path")
    thresholds.setdefault("fusion", thresholds.get("image"))
    for key in ("image", "pixel", "fusion"):
        value = thresholds.get(key)
        if type(value) not in (int, float) or not 0 <= value <= 1:
            raise ValueError(f"{path}: thresholds.{key} must be a number in [0, 1]")
    return (Path(runtime["data_root"]), Path(runtime["output_dir"]), thresholds["image"], thresholds["pixel"],
            thresholds["fusion"])


def _settings(path: Path) -> tuple[Path, Path, float, float]:
    """Paths and module thresholds used by existing experiment and CSV callers."""
    return _read_settings(path)[:4]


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
    parser.add_argument("--fusion", action="store_true", help="also evaluate the per-image mean of available raw scores")
    parser.add_argument("--sample-scores", action="store_true", help="include sample IDs, labels and raw scores in the report")
    parser.add_argument("--attack", choices=list_profiles(), default="none")
    parser.add_argument("--config", type=Path, default=Path("configs/default.yaml"))
    parser.add_argument("--dataset-config", type=Path, default=Path("configs/datasets.yaml"))
    parser.add_argument("--data-root", type=Path, help="replace runtime.data_root")
    parser.add_argument("--output-dir", type=Path, help="replace runtime.output_dir")
    parser.add_argument("--ai-deep-checkpoint", type=Path, help="trained checkpoint for ai_deep")
    parser.add_argument("--ai-deep-device", choices=("auto", "cpu", "cuda"), default="auto",
                        help="inference device for the checkpoint (default: auto)")
    parser.add_argument("--prediction-dir", type=Path,
                        help="save checkpoint heatmaps and binary PNG masks under this directory")
    args = parser.parse_args(argv)
    if len(set(args.analyzers)) != len(args.analyzers):
        parser.error("select each analyzer only once")
    if args.ai_deep_checkpoint is not None and AIDeepAnalyzer.name not in args.analyzers:
        parser.error("--ai-deep-checkpoint requires selecting ai_deep")
    if args.prediction_dir is not None and args.ai_deep_checkpoint is None:
        parser.error("--prediction-dir requires --ai-deep-checkpoint")
    try:
        data_root, output_dir, image_threshold, pixel_threshold, fusion_threshold = _read_settings(args.config)
        data_root = args.data_root or Path(os.environ.get("ALETHEIA_DATA_ROOT") or data_root)
        output_dir = args.output_dir or Path(os.environ.get("ALETHEIA_OUTPUT_DIR") or output_dir)
        dataset = create_dataset(args.dataset, args.dataset_config, data_root=data_root)
        run_id = uuid4().hex
        checkpoint = None
        if args.ai_deep_checkpoint is not None:
            try:
                loaded = AIDeepAnalyzer.from_checkpoint(args.ai_deep_checkpoint, device=args.ai_deep_device)
            except (OSError, ValueError, RuntimeError) as exc:
                raise ValueError(f"--ai-deep-checkpoint {args.ai_deep_checkpoint}: {exc}") from exc
            prediction_dir = None
            if args.prediction_dir is not None:
                prediction_dir = args.prediction_dir.resolve() / run_id
                prediction_dir.mkdir(parents=True)
            checkpoint = _CheckpointRun(loaded, args.ai_deep_checkpoint.resolve(), prediction_dir)
        analyzers = [checkpoint.analyzer if checkpoint is not None and name == AIDeepAnalyzer.name
                     else create_analyzer(name) for name in args.analyzers]
        summary = evaluate(dataset, analyzers, attack=args.attack, image_threshold=image_threshold,
                           pixel_threshold=pixel_threshold, checkpoint=checkpoint, fusion=args.fusion,
                           fusion_threshold=fusion_threshold, sample_scores=args.sample_scores)
        thresholds = {"image": image_threshold, "pixel": pixel_threshold}
        if args.fusion:
            thresholds["fusion"] = fusion_threshold
        path = _save({
            "format": REPORT_FORMAT, "run_id": run_id,
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "dataset": args.dataset, "attack": args.attack,
            "config": str(args.config.resolve()), "dataset_config": str(args.dataset_config.resolve()),
            "data_root": str(data_root.resolve()),
            "thresholds": thresholds,
            "pixel_aggregation": "macro_per_image", **summary,
        }, output_dir)
    except (OSError, ValueError, NotImplementedError, yaml.YAMLError) as exc:
        parser.exit(1, f"benchmark: {exc}\n")
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
