"""Summarize benchmark JSON artifacts as CSV on stdout (blank cells mean undefined)."""

import argparse
import csv
import json
import os
import sys
from collections.abc import Iterator, Sequence
from dataclasses import fields
from pathlib import Path

import yaml

from aletheia.core.schema import BenchmarkMetrics
from benchmarks.run_benchmark import REPORT_FORMAT, _settings

_RUN = ("run_id", "dataset", "attack", "samples", "labeled", "annotated")
_COVERAGE = ("scored", "abstained", "image_evaluated", "heatmaps", "pixel_evaluated")
_METRICS = tuple(f.name for f in fields(BenchmarkMetrics))
_COLUMNS = (*_RUN, "analyzer", "image_threshold", "pixel_threshold", *_COVERAGE, *_METRICS,
            "image_threshold_source", "pixel_threshold_source", "variant")


def rows(directory: Path) -> Iterator[dict]:
    """Keep independent runs and analyzers separate; ignore unrelated JSON documents."""
    if not directory.is_dir():
        raise ValueError(f"not an output directory: {directory}")
    for path in sorted(directory.glob("*.json")):
        try:
            with path.open(encoding="utf-8") as stream:
                obj = json.load(stream)
            if not isinstance(obj, dict) or obj.get("format") != REPORT_FORMAT:
                continue
            run = {key: obj[key] for key in _RUN}
            for name, result in obj["analyzers"].items():
                thresholds = result.get("thresholds", obj["thresholds"])
                yield {
                    **run, "analyzer": name, "image_threshold": thresholds["image"],
                    "pixel_threshold": thresholds["pixel"],
                    **{key: result[key] for key in _COVERAGE},
                    **{key: result["metrics"][key] for key in _METRICS},
                    **{f"{level}_threshold_source": thresholds.get(f"{level}_source", thresholds.get("chosen_on"))
                       for level in ("image", "pixel")},
                    "variant": result.get("variant"),
                }
        except (ValueError, KeyError, AttributeError, TypeError) as exc:
            raise ValueError(f"{path}: invalid benchmark artifact: {exc}") from exc


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="directory containing benchmark JSON files")
    parser.add_argument("--config", type=Path, default=Path("configs/default.yaml"))
    args = parser.parse_args(argv)
    try:
        directory = args.output_dir or os.environ.get("ALETHEIA_OUTPUT_DIR") or _settings(args.config)[1]
        writer = csv.DictWriter(sys.stdout, fieldnames=_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows(Path(directory)))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        parser.exit(1, f"aggregate: {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
