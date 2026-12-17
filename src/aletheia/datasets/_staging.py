"""Metadata-only enumeration of flat, explicitly staged image collections."""

from collections.abc import Iterator
from pathlib import Path

from aletheia.core.base import BaseDataset
from aletheia.core.schema import ImageSample

IMAGE_SUFFIXES = frozenset({".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".pgm", ".ppm"})
MASK_SUFFIXES = frozenset({".png", ".bmp", ".tif", ".tiff", ".pgm"})


def require_directory(path: Path) -> Path:
    if not path.exists():
        raise FileNotFoundError(f"Missing dataset directory: {path}")
    if not path.is_dir():
        raise NotADirectoryError(f"Expected a dataset directory: {path}")
    return path


def staged_files(directory: Path) -> Iterator[Path]:
    for path in directory.iterdir():
        if path.name.startswith("."):
            continue
        if not path.is_file():
            raise ValueError(f"Expected a flat directory of files; unexpected entry: {path}")
        yield path


def insert_unique(index: dict[str, Path], key: str, path: Path) -> None:
    if key in index:
        raise ValueError(f"Ambiguous sample or mask: {index[key]} and {path}")
    index[key] = path


def index_stems(directory: Path, suffixes: frozenset[str]) -> dict[str, Path]:
    index: dict[str, Path] = {}
    for path in staged_files(directory):
        if path.suffix.lower() not in suffixes:
            raise ValueError(f"Unsupported staged file: {path}")
        insert_unique(index, path.stem.casefold(), path)
    return index


class FolderDataset(BaseDataset):
    """Authentic and manipulated images in separate folders; masks match manipulated stems."""

    name: str
    authentic_folder: str
    manipulated_folder: str

    def __init__(self, root: Path):
        self.root = require_directory(root)
        self.authentic = require_directory(root / self.authentic_folder)
        self.manipulated = require_directory(root / self.manipulated_folder)
        self.masks = root / "masks"
        if self.masks.exists():
            require_directory(self.masks)

    def __iter__(self) -> Iterator[ImageSample]:
        authentic = index_stems(self.authentic, IMAGE_SUFFIXES)
        manipulated = index_stems(self.manipulated, IMAGE_SUFFIXES)
        if not authentic and not manipulated:
            raise ValueError(f"No staged images in {self.root}")
        masks = index_stems(self.masks, MASK_SUFFIXES) if self.masks.exists() else {}
        for key, mask in masks.items():
            if key not in manipulated:
                raise ValueError(f"Mask has no corresponding manipulated image: {mask}")

        for label, images in ((0, authentic), (1, manipulated)):
            for key in sorted(images):
                path = images[key]
                yield ImageSample(
                    sample_id=f"{self.name}/{path.parent.name}/{path.name}",
                    path=path,
                    label=label,
                    mask_path=masks.get(key) if label else None,
                )
