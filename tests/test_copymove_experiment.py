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
    assert locked_data["provenance"]["chosen_on"] == "validation"

    # 3. Locked test run uses validation-chosen config and writes valid benchmark JSON + samples.csv.
    test_out = tmp_path / "out_test"
    assert experiment.main([
        "--dataset", "comofod",
        "--data-root", str(stage_root / "test"),
        "--manifest", str(manifest),
        "--split", "test",
        "--variant", "cm_block_dct",
        "--config", str(locked_cfg),
        "--thresholds-chosen-on", "validation",
        "--output-dir", str(test_out),
    ]) == 0

    summary_rows = list(rows(test_out))
    assert len(summary_rows) == 1
    assert summary_rows[0]["analyzer"] == "cm_block_dct"
    assert summary_rows[0]["samples"] == 2
    run_path, = test_out.glob("*/run.json")
    run_meta = json.loads(run_path.read_text(encoding="utf-8"))
    assert run_meta["sample_ids"] == ["comofod/002_O.png", "comofod/002_F.png"]
    assert run_meta["thresholds"]["chosen_on"] == "validation"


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
