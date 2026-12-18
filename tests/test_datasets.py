"""Dataset adapters operate on filenames alone; empty files stand in for staged bytes."""

from pathlib import Path

import pytest

from aletheia.datasets import create_dataset

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "datasets.yaml"


def stage(root: Path, *files: str) -> None:
    for name in files:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()


@pytest.mark.parametrize(
    ("name", "authentic", "manipulated"),
    [("casia2", "Au", "Tp"), ("columbia", "4cam_auth", "4cam_splc"),
     ("autosplice", "authentic", "manipulated"), ("cocoglide", "authentic", "manipulated")],
)
def test_folder_classes_and_optional_masks(tmp_path, name, authentic, manipulated):
    root = tmp_path / name
    (root / authentic).mkdir(parents=True)
    (root / manipulated).mkdir()
    dataset = create_dataset(name, CONFIG, data_root=tmp_path)
    # Material staged after construction is enumerated, not a snapshot from __init__.
    stage(root, f"{manipulated}/Z.png", f"{authentic}/same.jpg", "masks/SAME.png",
          f"{manipulated}/same.TIF", f"{authentic}/A.jpg")
    expected = [
        (f"{authentic}/A.jpg", 0, None),
        (f"{authentic}/same.jpg", 0, None),
        (f"{manipulated}/same.TIF", 1, root / "masks/SAME.png"),
        (f"{manipulated}/Z.png", 1, None),
    ]
    assert [(s.sample_id, s.path, s.label, s.mask_path) for s in dataset] == [
        (f"{name}/{rel}", root / rel, label, mask) for rel, label, mask in expected
    ]


def test_comofod_pairs_by_full_case_id(tmp_path):
    root = tmp_path / "comofod"
    stage(root, "02_F.png", "01_crop_B.png", "02_O.tif", "01_crop_O.PNG", "01_crop_F.png")
    assert [(s.sample_id, s.label, s.mask_path) for s in create_dataset("comofod", CONFIG, tmp_path)] == [
        ("comofod/01_crop_O.PNG", 0, None),
        ("comofod/01_crop_F.png", 1, root / "01_crop_B.png"),
        ("comofod/02_O.tif", 0, None),
        ("comofod/02_F.png", 1, None),
    ]


def test_config_and_override_relative_to_different_bases(tmp_path, monkeypatch):
    config_dir = tmp_path / "settings"
    config_dir.mkdir()
    config = config_dir / "local.yaml"
    config.write_text("data_root: ../disk\ndatasets:\n  autosplice:\n    directory: cocoglide\n", encoding="utf-8")
    working = tmp_path / "work"
    for root, filename in [(tmp_path / "disk", "first.png"), (working / "disk", "second.png")]:
        stage(root / "cocoglide", f"manipulated/{filename}")
        (root / "cocoglide" / "authentic").mkdir()
    monkeypatch.chdir(working)
    sample, = create_dataset("autosplice", config)
    assert sample.path == tmp_path / "disk/cocoglide/manipulated/first.png"
    assert sample.label == 1 and sample.mask_path is None
    alternate, = create_dataset("autosplice", config, Path("disk"))
    assert alternate.path == working / "disk/cocoglide/manipulated/second.png"


@pytest.mark.parametrize(("extra", "error"), [
    (("masks/absent.png",), "no corresponding"),
    (("masks/edit.png", "masks/edit.bmp"), "Ambiguous"),
    (("Tp/EDIT.jpg",), "Ambiguous"),
    (("Tp/nested/item.png",), "flat directory"),
    (("masks/edit.jpg",), "Unsupported"),
])
def test_invalid_folder_stage_rejected_before_first_sample(tmp_path, extra, error):
    stage(tmp_path / "casia2", "Au/valid.jpg", "Tp/edit.png", *extra)
    with pytest.raises(ValueError, match=error):
        next(iter(create_dataset("casia2", CONFIG, tmp_path)))


@pytest.mark.parametrize(("extra", "error"), [
    ("02_F.png", "Incomplete"), ("02_B.png", "Incomplete"),
    ("01_M.png", "Expected a staged"), ("01_F_JC1.jpg", "Expected a staged"),
    ("01_F.bmp", "Ambiguous"),
])
def test_invalid_comofod_stage_rejected_before_first_sample(tmp_path, extra, error):
    stage(tmp_path / "comofod", "01_O.png", "01_F.png", extra)
    with pytest.raises(ValueError, match=error):
        next(iter(create_dataset("comofod", CONFIG, tmp_path)))


def test_missing_folders_and_empty_split(tmp_path):
    root = tmp_path / "casia2"
    (root / "Au").mkdir(parents=True)
    with pytest.raises(FileNotFoundError, match="Tp"):
        create_dataset("casia2", CONFIG, tmp_path)
    (root / "Tp").mkdir()
    with pytest.raises(ValueError, match="No staged images"):
        next(iter(create_dataset("casia2", CONFIG, tmp_path)))


@pytest.mark.parametrize(("contents", "error"), [
    ("datasets: []", "'datasets' mapping"),
    ("datasets: {}", "casia2.directory"),
    ("datasets: {casia2: {directory: ../escape}}", "relative dataset subdirectory"),
    ("datasets: {casia2: {directory: first, directory: second}}", "Duplicate"),
])
def test_invalid_config(tmp_path, contents, error):
    config = tmp_path / "config.yaml"
    config.write_text(contents, encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        create_dataset("casia2", config, tmp_path)


def test_unknown_dataset(tmp_path):
    with pytest.raises(ValueError, match="Unknown dataset"):
        create_dataset("colombia", CONFIG, tmp_path)
