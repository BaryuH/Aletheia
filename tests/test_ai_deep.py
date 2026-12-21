import json
import sys
from argparse import ArgumentParser
from pathlib import Path

import pytest

from aletheia.analyzers.ai_deep.config import add_training_arguments, resolve_training_arguments


def test_srm_only_ignores_a_uniform_brightness_offset():
    torch = pytest.importorskip("torch")
    from aletheia.analyzers.ai_deep.model import SegmentationModel

    torch.manual_seed(42)
    model = SegmentationModel("srm").eval()
    rgb = torch.rand(1, 3, 16, 16) * 0.5 + 0.1
    with torch.inference_mode():
        torch.testing.assert_close(model(rgb), model(rgb + 0.25), atol=1e-4, rtol=1e-3)


@pytest.mark.parametrize(("variant", "epochs"), [("rgb", 68), ("srm", 20), ("rgb-srm", 9)])
def test_training_resolves_its_own_variant_config(variant, epochs):
    parser = ArgumentParser()
    add_training_arguments(parser)
    args = parser.parse_args([])
    resolve_training_arguments(parser, args, variant=variant)

    assert args.config.name == f"{variant}.yaml"
    assert (args.image_size, args.epochs, args.patience) == (256, epochs, 0)
    assert (args.learning_rate, args.seed) == (0.001, 42)


def test_training_config_preserves_explicit_zero_cli_override(tmp_path):
    config = tmp_path / "experiment.yaml"
    config.write_text("learning_rate: 0.0003\nworkers: 2\npatience: 2\n", encoding="utf-8")
    parser = ArgumentParser()
    add_training_arguments(parser)
    args = parser.parse_args(["--config", str(config), "--workers", "0", "--patience", "0"])
    resolve_training_arguments(parser, args, variant="rgb")
    assert args.learning_rate == 0.0003
    assert args.workers == args.patience == 0
    assert args.epochs == 68


def test_training_config_rejects_misspelled_option(tmp_path, capsys):
    config = tmp_path / "experiment.yaml"
    config.write_text("learning_rtae: 0.0003\n", encoding="utf-8")
    parser = ArgumentParser()
    add_training_arguments(parser)
    with pytest.raises(SystemExit) as error:
        resolve_training_arguments(parser, parser.parse_args(["--config", str(config)]), variant="rgb")
    assert error.value.code == 2
    assert "unknown AI-deep training option 'learning_rtae'" in capsys.readouterr().err


@pytest.mark.parametrize("source", ["cli", "yaml"])
def test_training_config_rejects_negative_patience(tmp_path, capsys, source):
    if source == "cli":
        argv = ["--patience", "-1"]
    else:
        config = tmp_path / "experiment.yaml"
        config.write_text("patience: -1\n", encoding="utf-8")
        argv = ["--config", str(config)]
    parser = ArgumentParser()
    add_training_arguments(parser)
    with pytest.raises(SystemExit) as error:
        resolve_training_arguments(parser, parser.parse_args(argv), variant="rgb")
    assert error.value.code == 2
    assert "patience cannot be negative" in capsys.readouterr().err


def test_pipeline_forwards_per_variant_defaults_and_shared_overrides(tmp_path, monkeypatch):
    pytest.importorskip("torch")
    from aletheia.analyzers.ai_deep import run_ai_deep

    calls = {}

    def run(module, *args, **kwargs):
        assert module == "aletheia.analyzers.ai_deep.train"
        calls[args[args.index("--variant") + 1]] = dict(zip(args[::2], args[1::2], strict=True))

    monkeypatch.setattr(run_ai_deep, "_rows", lambda dataset: [])
    monkeypatch.setattr(run_ai_deep, "_autosplice", lambda source, scratch, splits: source)
    monkeypatch.setattr(run_ai_deep, "_checkpoints", lambda root, splits: {})
    monkeypatch.setattr(run_ai_deep, "_benchmark", lambda *args: None)
    monkeypatch.setattr(run_ai_deep, "_run", run)
    monkeypatch.setattr(sys, "argv", [
        "run_ai_deep", "--autosplice", str(tmp_path), "--output-dir", str(tmp_path / "runs"),
        "--device", "cpu", "--image-size", "64",
    ])
    run_ai_deep.main()

    assert {variant: int(args["--epochs"]) for variant, args in calls.items()} == {
        "rgb": 68, "srm": 20, "rgb-srm": 9,
    }
    for variant, args in calls.items():
        assert Path(args["--config"]).name == f"{variant}.yaml"
        assert args["--image-size"] == "64"
        assert args["--patience"] == "0"


@pytest.mark.parametrize(("epochs", "patience", "completed", "best_epoch"), [
    (6, 2, 5, 3),
    (5, 2, 5, 3),
    (6, 0, 6, 6),
])
def test_training_patience_preserves_strict_best_checkpoint(
    tmp_path, monkeypatch, capsys, epochs, patience, completed, best_epoch,
):
    torch = pytest.importorskip("torch")
    from aletheia.analyzers.ai_deep import train
    from aletheia.core.schema import ImageSample

    samples = (
        ImageSample(sample_id="authentic", path=tmp_path / "authentic.png", label=0),
        ImageSample(sample_id="edited", path=tmp_path / "edited.png", label=1,
                    mask_path=tmp_path / "mask.png"),
    )
    monkeypatch.setattr(train, "create_dataset", lambda *args, **kwargs: samples)
    scores = (0.6, 0.6, 0.7, 0.6, 0.7, 0.8)
    epoch = 0
    parameter_name = None

    def train_epoch(model, loader, optimizer, device):
        nonlocal epoch, parameter_name
        epoch += 1
        parameter_name, parameter = next(model.named_parameters())
        with torch.no_grad():
            parameter.fill_(epoch)
        return 0.0

    def validate(model, loader, device, *, measure_fft):
        return {
            "selection_score": scores[epoch - 1],
            "image_threshold": epoch / 10,
            "pixel_threshold": (epoch + 1) / 10,
        }, None

    monkeypatch.setattr(train, "_train_epoch", train_epoch)
    monkeypatch.setattr(train, "_validate", validate)
    config = tmp_path / "experiment.yaml"
    config.write_text(f"patience: {patience}\n", encoding="utf-8")
    output = tmp_path / "runs"
    monkeypatch.setattr(sys, "argv", [
        "train", "--config", str(config), "--epochs", str(epochs), "--device", "cpu", "--benchmark-every", "2",
        "--cpu-threads", str(torch.get_num_threads()), "--output-dir", str(output),
    ])
    with torch.random.fork_rng(devices=[]):
        train.main()

    (run,) = output.iterdir()
    report = json.loads((run / "report.json").read_text(encoding="utf-8"))
    assert report["epochs_ran"] == completed
    assert report["stopped_early"] is (completed < epochs)
    assert [item["selection_score"] for item in report["history"]] == list(scores[:completed])
    assert all("cuda_peak_allocated_mib" not in item and "cuda_peak_reserved_mib" not in item
               for item in report["history"])
    assert report["best"] == report["history"][best_epoch - 1]
    assert (f"Early stopping at epoch {completed}:" in capsys.readouterr().out) == (completed < epochs)

    checkpoint = torch.load(run / "best.pt", map_location="cpu", weights_only=True)
    assert checkpoint["epoch"] == report["best"]["epoch"] == best_epoch
    assert checkpoint["image_threshold"] == report["best"]["image_threshold"]
    assert checkpoint["pixel_threshold"] == report["best"]["pixel_threshold"]
    weights = checkpoint["model_state_dict"][parameter_name]
    torch.testing.assert_close(weights, torch.full_like(weights, best_epoch))
    assert [item["milestone"] for item in report["milestones"]] == ([2, 4, 5] if completed == 5 else [2, 4, 6])
    assert [item["best_epoch"] for item in report["milestones"]] == [1, 3, best_epoch]
    assert len(list(run.glob("best-epoch-*.pt"))) == (2 if completed == 5 else 3)
    for item in report["milestones"]:
        snapshot = torch.load(run / item["checkpoint"], map_location="cpu", weights_only=True)
        epoch = item["best_epoch"]
        assert snapshot["epoch"] == epoch
        assert snapshot["pixel_threshold"] == report["history"][epoch - 1]["pixel_threshold"]
        torch.testing.assert_close(snapshot["model_state_dict"][parameter_name], torch.full_like(weights, epoch))
