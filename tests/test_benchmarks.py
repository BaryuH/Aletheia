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
    assert "sample_scores" not in report
    for entry in report["analyzers"].values():
        assert entry["abstained"] == 2
        assert entry["image_evaluated"] == entry["pixel_evaluated"] == 0
        assert all(value is None for value in entry["metrics"].values())
    (out / "unrelated.json").write_text("[]", encoding="utf-8")
    assert aggregate_results.main(["--output-dir", str(out)]) == 0
    rows = list(csv.DictReader(io.StringIO(capsys.readouterr().out)))
    assert sorted(row["analyzer"] for row in rows) == ["ai_deep", "jpeg_struct"]
    assert all(row["image_f1"] == "" and row["abstained"] == "2" and row["dataset"] == "casia2" for row in rows)


def test_cli_fusion_reuses_same_image_scores_and_reports_coverage(staged, tmp_path, monkeypatch, capsys):
    argv, _ = staged
    config_path = tmp_path / "runtime.yaml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    config["thresholds"]["fusion"] = 0.5
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
    # Independent experiment callers still unpack these four fields.
    assert run_benchmark._settings(config_path) == (tmp_path / "unused-raw", tmp_path / "unused-out", 0.8, 0.9)

    mask = _image(tmp_path / "mask.png", [[255]])
    samples = [ImageSample(sample_id=name, label=label, path=_image(tmp_path / f"{name}.png", [[index]]),
                           mask_path=mask if index == 0 else None)
               for index, (name, label) in enumerate([("all", 1), ("partial", 0), ("none", 1), ("unknown", None)])]
    raw = {"ai_deep": [0.0, 0.0, None, None], "jpeg_struct": [1.0, None, None, 0.25]}
    calls = {name: [] for name in raw}

    class Analyzer(BaseForensicAnalyzer):
        def __init__(self, name):
            self.name = name

        def analyze(self, image):
            index = int(image.rgb[0, 0, 0])
            calls[self.name].append(index)
            return ForensicResult(analyzer=self.name, score=raw[self.name][index],
                                  heatmap=np.ones((1, 1), dtype=np.float32))

    monkeypatch.setattr(run_benchmark, "create_dataset", lambda *args, **kwargs: samples)
    monkeypatch.setattr(run_benchmark, "create_analyzer", Analyzer)
    assert run_benchmark.main([*argv, "--output-dir", str(tmp_path / "reports"),
                               "--analyzers", *raw, "--fusion", "--sample-scores"]) == 0
    report = json.loads(Path(capsys.readouterr().out.strip()).read_text(encoding="utf-8"))
    assert calls == {name: [0, 1, 2, 3] for name in raw}
    assert (report["samples"], report["labeled"], report["annotated"]) == (4, 3, 1)
    assert report["thresholds"] == {"image": 0.8, "pixel": 0.9, "fusion": 0.5}
    fusion = report["analyzers"]["fusion"]
    assert fusion["thresholds"] == {"image": 0.5, "pixel": None}
    assert fusion["contributors_histogram"] == {"0": 1, "1": 2, "2": 1}
    assert (fusion["scored"], fusion["abstained"], fusion["image_evaluated"]) == (3, 1, 2)
    assert fusion["pixel_evaluated"] == fusion["heatmaps"] == 0
    assert fusion["metrics"] == {"image_auc": 1, "image_accuracy": 1, "image_f1": 1,
                                 "pixel_iou": None, "pixel_f1": None, "pixel_mcc": None}
    assert all(report["analyzers"][name]["pixel_evaluated"] == 1 for name in raw)
    assert report["sample_scores"] == [
        {"sample_id": sample.sample_id, "label": sample.label,
         "scores": {**{name: values[i] for name, values in raw.items()}, "fusion": score}}
        for i, (sample, score) in enumerate(zip(samples, [0.5, 0.0, None, 0.25]))
    ]


@pytest.mark.parametrize("value", [None, False, "0.5", -0.1, 1.1, float("nan")])
def test_cli_rejects_invalid_explicit_fusion_threshold(staged, tmp_path, value, capsys):
    argv, _ = staged
    config_path = tmp_path / "runtime.yaml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    config["thresholds"]["fusion"] = value
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
    with pytest.raises(SystemExit) as caught:
        run_benchmark.main([*argv, "--fusion"])
    assert caught.value.code == 1
    assert "thresholds.fusion" in capsys.readouterr().err


@pytest.fixture
def rgb_checkpoint(tmp_path):
    torch = pytest.importorskip("torch")
    from aletheia.analyzers.ai_deep.model import CHECKPOINT_FORMAT, SegmentationModel

    model = SegmentationModel("rgb")
    with torch.no_grad():
        for parameter in model.parameters():
            parameter.zero_()
        model.head.bias.fill_(1)
    checkpoint = tmp_path / "rgb.pt"
    torch.save({
        "format": CHECKPOINT_FORMAT, "variant": "rgb", "image_size": 16, "epoch": 1,
        "image_threshold": 0.6, "pixel_threshold": 0.7,
        "model_state_dict": model.state_dict(),
    }, checkpoint)
    return checkpoint


def test_single_image_inference_exports_full_resolution_predictions(rgb_checkpoint, tmp_path, capsys):
    from aletheia.analyzers.ai_deep import infer

    image = _image(tmp_path / "sample.png", [[90, 120, 150], [100, 140, 180]])
    output = tmp_path / "predictions"
    assert infer.main(["--image", str(image), "--checkpoint", str(rgb_checkpoint),
                       "--device", "cpu", "--output-dir", str(output)]) == 0

    assert "rgb: manipulated (score=0.7311, threshold=0.6000)" in capsys.readouterr().out
    heatmap = np.load(output / "heatmap.npy", allow_pickle=False)
    assert heatmap.shape == (2, 3)
    np.testing.assert_allclose(heatmap, 1 / (1 + np.exp(-1)), rtol=1e-6)
    with Image.open(output / "heatmap.png") as preview, Image.open(output / "mask.png") as mask:
        np.testing.assert_array_equal(np.asarray(preview), np.rint(heatmap * 255).astype(np.uint8))
        np.testing.assert_array_equal(np.asarray(mask), np.full((2, 3), 255, dtype=np.uint8))


def test_single_image_inference_preserves_input_at_output_path(rgb_checkpoint, tmp_path, capsys):
    from aletheia.analyzers.ai_deep import infer

    image = _image(tmp_path / "mask.png", [[90]])
    original = image.read_bytes()
    with pytest.raises(SystemExit) as caught:
        infer.main(["--image", str(image), "--checkpoint", str(rgb_checkpoint),
                    "--device", "cpu", "--output-dir", str(tmp_path)])

    assert caught.value.code == 1
    assert "cannot replace" in capsys.readouterr().err
    assert image.read_bytes() == original
    assert not (tmp_path / "heatmap.npy").exists()


def test_checkpoint_metrics_csv_and_predictions(staged, rgb_checkpoint, tmp_path, capsys):
    argv, root = staged
    release = root / "release"
    _image(release / "Tp" / "tampered.png", [[90, 120, 150], [100, 140, 180]])
    (release / "masks").mkdir()
    _image(release / "masks" / "tampered.png", [[255, 255, 255], [0, 0, 0]])
    out = tmp_path / "reports"
    prediction_root = tmp_path / "predictions"
    assert run_benchmark.main([
        *argv, "--data-root", str(root), "--output-dir", str(out),
        "--analyzers", "jpeg_struct", "ai_deep", "--ai-deep-checkpoint", str(rgb_checkpoint),
        "--ai-deep-device", "cpu", "--prediction-dir", str(prediction_root), "--fusion",
    ]) == 0
    path = Path(capsys.readouterr().out.strip())
    assert path.parent == out
    report = json.loads(path.read_text(encoding="utf-8"))
    assert report["thresholds"] == {"image": 0.8, "pixel": 0.9, "fusion": 0.8}
    fused = report["analyzers"]["fusion"]
    assert fused["contributors_histogram"] == {"0": 0, "1": 2, "2": 0}
    assert fused["metrics"]["image_f1"] == 0
    deep = report["analyzers"]["ai_deep"]
    assert deep["checkpoint"] == str(rgb_checkpoint.resolve())
    assert deep["variant"] == "rgb"
    assert deep["thresholds"] == {"image": 0.6, "pixel": 0.7}
    assert (deep["image_evaluated"], deep["pixel_evaluated"]) == (2, 1)
    assert deep["metrics"] == pytest.approx({
        "image_auc": 0.5, "image_f1": 2 / 3, "image_accuracy": 0.5,
        "pixel_iou": 0.5, "pixel_f1": 2 / 3, "pixel_mcc": 0,
    })

    directory = Path(deep["prediction_dir"])
    assert directory == prediction_root / report["run_id"]
    expected_shapes = {"casia2/Au/original.png": (1, 1), "casia2/Tp/tampered.png": (2, 3)}
    assert deep["predictions"].keys() == expected_shapes.keys()
    for sample_id, shape in expected_shapes.items():
        files = deep["predictions"][sample_id]
        heatmap_path, mask_path = Path(files["heatmap"]), Path(files["mask"])
        assert heatmap_path.parent == mask_path.parent == directory
        heatmap = np.load(heatmap_path, allow_pickle=False)
        assert heatmap.shape == shape
        assert np.issubdtype(heatmap.dtype, np.floating)
        np.testing.assert_allclose(heatmap, 1 / (1 + np.exp(-1)), rtol=1e-6)
        with Image.open(mask_path) as mask:
            assert mask.format == "PNG"
            np.testing.assert_array_equal(np.asarray(mask), np.full(shape, 255, dtype=np.uint8))

    assert aggregate_results.main(["--output-dir", str(out)]) == 0
    reader = csv.DictReader(io.StringIO(capsys.readouterr().out))
    assert reader.fieldnames[-1] == "variant"
    rows = {row["analyzer"]: row for row in reader}
    assert (rows["fusion"]["image_threshold"], rows["fusion"]["pixel_threshold"]) == ("0.8", "")
    assert (rows["ai_deep"]["image_threshold"], rows["ai_deep"]["pixel_threshold"],
            rows["ai_deep"]["variant"]) == ("0.6", "0.7", "rgb")
    assert (rows["jpeg_struct"]["image_threshold"], rows["jpeg_struct"]["pixel_threshold"],
            rows["jpeg_struct"]["variant"]) == ("0.8", "0.9", "")


@pytest.mark.parametrize(("options", "error"), [
    (["--analyzers", "jpeg_struct", "--ai-deep-checkpoint", "rgb.pt"],
     "--ai-deep-checkpoint requires selecting ai_deep"),
    (["--prediction-dir", "predictions"], "--prediction-dir requires --ai-deep-checkpoint"),
])
def test_checkpoint_options_require_matching_selection(staged, options, error, capsys):
    argv, _ = staged
    with pytest.raises(SystemExit) as caught:
        run_benchmark.main([*argv, *options])
    assert caught.value.code == 2
    assert error in capsys.readouterr().err


@pytest.mark.parametrize("malformed", [False, True])
def test_checkpoint_failure_does_not_write_outputs(staged, malformed, tmp_path, capsys):
    torch = pytest.importorskip("torch")
    argv, root = staged
    checkpoint = tmp_path / "rgb.pt"
    if malformed:
        torch.save({"variant": "rgb"}, checkpoint)
    output = tmp_path / "reports"
    predictions = tmp_path / "predictions"
    with pytest.raises(SystemExit) as caught:
        run_benchmark.main([
            *argv, "--data-root", str(root), "--output-dir", str(output),
            "--analyzers", "ai_deep", "--ai-deep-checkpoint", str(checkpoint),
            "--ai-deep-device", "cpu", "--prediction-dir", str(predictions),
        ])
    assert caught.value.code == 1
    captured = capsys.readouterr()
    assert not captured.out
    assert f"--ai-deep-checkpoint {checkpoint}:" in captured.err
    assert not output.exists()
    assert not predictions.exists()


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
