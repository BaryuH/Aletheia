"""Tests for CoMoFoD CSV manifest staging, strict ID verification, and experiment CLI."""

import csv
import json
from pathlib import Path

import numpy as np
import pytest
import yaml
from PIL import Image

from aletheia.analyzers.copymove_noise import experiment
from aletheia.datasets import create_dataset
from benchmarks.aggregate_results import rows


def _write_case(folder: Path, case_id: str, seed: int) -> None:
    """Write a small synthetic _O, _F, _B CoMoFoD triple."""
    rng = np.random.default_rng(seed)
    img = rng.integers(30, 220, size=(128, 128, 3), dtype=np.uint8)
    forged = img.copy()
    forged[72:112, 72:112] = img[16:56, 16:56]
    mask = np.zeros((128, 128), dtype=np.uint8)
    mask[16:56, 16:56] = 255
    mask[72:112, 72:112] = 255
    Image.fromarray(img, mode="RGB").save(folder / f"{case_id}_O.png")
    Image.fromarray(forged, mode="RGB").save(folder / f"{case_id}_F.png")
    Image.fromarray(mask, mode="L").save(folder / f"{case_id}_B.png")


def _write_manifest(path: Path, cases: list[tuple[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["sample_id", "source_group", "split"])
        for case_id, split in cases:
            writer.writerow([f"comofod/{case_id}_F.png", f"comofod/{case_id}", split])
            writer.writerow([f"comofod/{case_id}_O.png", f"comofod/{case_id}", split])


def test_stage_verify_select_thresholds_and_run_locked_test(tmp_path: Path):
    raw_archive = tmp_path / "CoMoFoD_small_v2"
    raw_archive.mkdir()
    _write_case(raw_archive, "001", seed=1)
    _write_case(raw_archive, "002", seed=2)

    manifest = tmp_path / "comofod.csv"
    _write_manifest(manifest, [("001", "validation"), ("002", "test")])

    # 1. Stage raw bytes strictly according to CSV manifest.
    stage_root = tmp_path / "staged"
    assert experiment.main([
        "--stage-from", str(raw_archive),
        "--manifest", str(manifest),
        "--stage-root", str(stage_root),
    ]) == 0
    # Raw bytes must be identical (never decoded & re-saved).
    assert (stage_root / "validation/comofod/001_O.png").read_bytes() == (raw_archive / "001_O.png").read_bytes()
    assert (stage_root / "test/comofod/002_B.png").exists()

    # 2. Validation run with --select-thresholds verifies CSV IDs and exports locked configs.
    val_out = tmp_path / "out_val"
    assert experiment.main([
        "--dataset", "comofod",
        "--data-root", str(stage_root / "validation"),
        "--manifest", str(manifest),
        "--split", "validation",
        "--variant", "cm_block_dct",
        "--select-thresholds",
        "--output-dir", str(val_out),
    ]) == 0

    locked_cfg = val_out / "locked_configs/locked_cm_block_dct.yaml"
    assert locked_cfg.exists()
    locked_data = yaml.safe_load(locked_cfg.read_text(encoding="utf-8"))
    assert locked_data["provenance"]["selected_thresholds"]["image"] == locked_data["thresholds"]["image"]

    # 3. Locked test run uses validation-chosen config and writes valid benchmark JSON + samples.csv.
    test_out = tmp_path / "out_test"
    assert experiment.main([
        "--dataset", "comofod",
        "--data-root", str(stage_root / "test"),
        "--manifest", str(manifest),
        "--split", "test",
        "--variant", "cm_block_dct",
        "--config", str(locked_cfg),
        "--output-dir", str(test_out),
    ]) == 0

    summary_rows = list(rows(test_out))
    assert len(summary_rows) == 1
    assert summary_rows[0]["analyzer"] == "cm_block_dct"
    assert summary_rows[0]["samples"] == 2
    run_path, = test_out.glob("*/run.json")
    run_meta = json.loads(run_path.read_text(encoding="utf-8"))
    assert run_meta["sample_ids"] == ["comofod/002_O.png", "comofod/002_F.png"]
    assert run_meta["thresholds"]["image_source"] == run_meta["thresholds"]["pixel_source"] == "validation"
    assert run_meta["thresholds"]["validation_run_id"] == locked_data["provenance"]["validation_run_id"]


@pytest.mark.parametrize(("variant", "source"), [
    ("cm_cfa", "default_no_evidence"), ("cm_block_dct", "validation"),
])
def test_lock_with_no_masks_distinguishes_missing_pixel_and_image_evidence(tmp_path, variant, source):
    manifest = tmp_path / "frozen.csv"
    _write_manifest(manifest, [("001", "validation"), ("002", "test")])
    for split, case in (("validation", "001"), ("test", "002")):
        folder = tmp_path / split / "comofod"
        folder.mkdir(parents=True)
        for role in ("O", "F"):
            Image.new("RGB", (80, 80)).save(folder / f"{case}_{role}.png")
    base = ["--dataset", "comofod", "--variant", variant, "--manifest", str(manifest)]
    val, out = tmp_path / "selection", tmp_path / "reports"
    experiment.main([*base, "--split", "validation", "--select-thresholds", "--data-root",
                     str(tmp_path / "validation"), "--output-dir", str(val)])
    config = val / "locked_configs" / f"locked_{variant}.yaml"
    lock = yaml.safe_load(config.read_text(encoding="utf-8"))
    selection = lock["provenance"]["selected_thresholds"]
    assert selection["pixel"] is None and selection["pixel_val_f1"] is None
    assert (selection["image"] is None) == (source == "default_no_evidence")
    test_args = [*base, "--split", "test", "--config", str(config), "--data-root",
                 str(tmp_path / "test"), "--output-dir", str(out)]
    experiment.main(test_args)
    result, = rows(out)
    assert result["image_threshold_source"] == source
    assert result["pixel_threshold_source"] == "default_no_evidence"
    assert result["pixel_threshold"] == 0.5 and result["pixel_f1"] is None
    if variant == "cm_cfa":
        assert result["scored"] == 0 and result["image_f1"] is None

    # A config for another variant or a manually changed threshold cannot masquerade as this lock.
    with pytest.raises(SystemExit):
        experiment.main([*test_args, "--variant", "cm_patchmatch"])
    lock["thresholds"]["pixel"] = 0.8
    config.write_text(yaml.safe_dump(lock), encoding="utf-8")
    with pytest.raises(SystemExit):
        experiment.main(test_args)


def test_verify_dataset_ids_rejects_missing_or_extra_samples(tmp_path: Path):
    raw_dir = tmp_path / "validation/comofod"
    raw_dir.mkdir(parents=True)
    _write_case(raw_dir, "001", seed=3)

    manifest = tmp_path / "comofod.csv"
    _write_manifest(manifest, [("001", "validation"), ("003", "validation")])

    ds = create_dataset("comofod", Path("configs/datasets.yaml"), data_root=tmp_path / "validation")
    with pytest.raises(ValueError, match="missing 2 IDs"):
        experiment.verify_dataset_ids(ds, manifest, "validation")


def test_select_thresholds_forbidden_on_test_split(tmp_path: Path):
    with pytest.raises(SystemExit):
        experiment.main([
            "--dataset", "comofod",
            "--data-root", str(tmp_path),
            "--manifest", str(tmp_path / "m.csv"),
            "--split", "test",
            "--select-thresholds",
        ])
