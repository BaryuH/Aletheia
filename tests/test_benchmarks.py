import csv
import io
import json
from pathlib import Path

import numpy as np
import pytest
import yaml
from PIL import Image

from aletheia.core.base import BaseDataset, BaseForensicAnalyzer
from aletheia.core.schema import ForensicResult, ImageSample
from benchmarks import aggregate_results, run_benchmark


def _image(path, pixels):
    Image.fromarray(np.array(pixels, dtype=np.uint8)).save(path)
    return path


@pytest.fixture
def staged(tmp_path):
    root = tmp_path / "raw"
    for folder in ("Au", "Tp"):
        (root / "release" / folder).mkdir(parents=True)
    _image(root / "release" / "Au" / "original.png", [[0]])
    _image(root / "release" / "Tp" / "tampered.png", [[255]])
    ds_config = tmp_path / "datasets.yaml"
    ds_config.write_text("datasets:\n  casia2:\n    directory: release\n", encoding="utf-8")
    config = tmp_path / "runtime.yaml"
    config.write_text(yaml.safe_dump({
        "runtime": {"data_root": str(tmp_path / "unused-raw"), "output_dir": str(tmp_path / "unused-out")},
        "thresholds": {"image": 0.8, "pixel": 0.9},
    }), encoding="utf-8")
    return ["--dataset", "casia2", "--config", str(config), "--dataset-config", str(ds_config)], root


def test_cli_selection_abstentions_and_csv(staged, tmp_path, monkeypatch, capsys):
    argv, root = staged
    out = tmp_path / "reports"
    monkeypatch.setenv("ALETHEIA_DATA_ROOT", str(tmp_path / "wrong"))
    monkeypatch.setenv("ALETHEIA_OUTPUT_DIR", str(tmp_path / "wrong"))
    assert run_benchmark.main([*argv, "--data-root", str(root), "--output-dir", str(out),
                               "--analyzers", "jpeg_struct", "ai_deep"]) == 0
    path = Path(capsys.readouterr().out.strip())
    assert path.parent == out
    report = json.loads(path.read_text(encoding="utf-8"))
    assert report["samples"] == report["labeled"] == 2
    assert report["attack"] == "none"
    assert report["thresholds"] == {"image": 0.8, "pixel": 0.9}
    assert set(report["analyzers"]) == {"jpeg_struct", "ai_deep"}
    for entry in report["analyzers"].values():
        assert entry["abstained"] == 2
        assert entry["image_evaluated"] == entry["pixel_evaluated"] == 0
        assert all(value is None for value in entry["metrics"].values())
    (out / "unrelated.json").write_text("[]", encoding="utf-8")
    assert aggregate_results.main(["--output-dir", str(out)]) == 0
    rows = list(csv.DictReader(io.StringIO(capsys.readouterr().out)))
    assert sorted(row["analyzer"] for row in rows) == ["ai_deep", "jpeg_struct"]
    assert all(row["image_f1"] == "" and row["abstained"] == "2" and row["dataset"] == "casia2" for row in rows)


def test_env_paths_and_reserved_attack(staged, tmp_path, monkeypatch, capsys):
    argv, root = staged
    out = tmp_path / "env-out"
    monkeypatch.setenv("ALETHEIA_DATA_ROOT", str(root))
    monkeypatch.setenv("ALETHEIA_OUTPUT_DIR", str(out))
    with pytest.raises(SystemExit) as caught:
        run_benchmark.main([*argv, "--attack", "blur"])
    assert caught.value.code != 0
    assert "not implemented" in capsys.readouterr().err
    assert not list(out.glob("*.json"))
    assert run_benchmark.main(argv) == 0
    assert Path(capsys.readouterr().out.strip()).parent == out
    assert aggregate_results.main([]) == 0
    assert "casia2" in capsys.readouterr().out


def test_evaluate_pools_only_labeled_scores_and_macro_averages_annotated_heatmaps(tmp_path):
    samples = [
        ImageSample(sample_id="a", label=0, path=_image(tmp_path / "a.png", [[7]]),
                    mask_path=_image(tmp_path / "am.png", [[0]])),
        ImageSample(sample_id="b", label=1, path=_image(tmp_path / "b.png", [[9, 9], [7, 7]]),
                    mask_path=_image(tmp_path / "bm.png", [[255, 0], [0, 0]])),
        ImageSample(sample_id="abstain", label=1, path=_image(tmp_path / "c.png", [[0]])),
        ImageSample(sample_id="unlabeled", path=_image(tmp_path / "d.png", [[7]])),
    ]

    class Dataset(BaseDataset):
        def __iter__(self):
            return iter(samples)

    class Analyzer(BaseForensicAnalyzer):
        name = "intensity"

        def analyze(self, image):
            heatmap = image.rgb[:, :, 0].astype(np.float32) / 10
            score = float(heatmap.max())
            if score == 0:
                return ForensicResult(analyzer=self.name, score=None)
            return ForensicResult(analyzer=self.name, score=score, heatmap=heatmap)

    report = run_benchmark.evaluate(Dataset(), [Analyzer()], attack="none", image_threshold=0.8, pixel_threshold=0.8)
    stats = report["analyzers"]["intensity"]
    assert (stats["scored"], stats["abstained"], stats["image_evaluated"]) == (3, 1, 2)
    assert (stats["heatmaps"], stats["pixel_evaluated"]) == (3, 2)
    assert stats["metrics"] == pytest.approx({
        "image_auc": 1, "image_accuracy": 1, "image_f1": 1,
        "pixel_iou": (1 + 0.5) / 2, "pixel_f1": (1 + 2 / 3) / 2,
        "pixel_mcc": (0 + 1 / np.sqrt(3)) / 2,
    })
