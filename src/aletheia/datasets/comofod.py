"""CoMoFoD original/forged pairs with optional binary region masks."""

from collections.abc import Iterator
from pathlib import Path

from aletheia.core.base import BaseDataset
from aletheia.core.schema import ImageSample

from ._staging import IMAGE_SUFFIXES, MASK_SUFFIXES, insert_unique, require_directory, staged_files


class CoMoFoDDataset(BaseDataset):
    name = "comofod"

    def __init__(self, root: Path):
        self.root = require_directory(root)

    def __iter__(self) -> Iterator[ImageSample]:
        groups: dict[str, dict[str, Path]] = {}
        for path in staged_files(self.root):
            stem, _, role = path.stem.rpartition("_")
            role = role.upper()
            if not stem or role not in {"O", "F", "B"}:
                raise ValueError(f"Expected a staged CoMoFoD _O, _F or _B file: {path}")
            if path.suffix.lower() not in (MASK_SUFFIXES if role == "B" else IMAGE_SUFFIXES):
                raise ValueError(f"Unsupported staged file: {path}")
            insert_unique(groups.setdefault(stem.casefold(), {}), role, path)
        if not groups:
            raise ValueError(f"No staged images in {self.root}")
        for stem, files in groups.items():
            if "O" not in files or "F" not in files:
                raise ValueError(f"Incomplete CoMoFoD pair for {stem!r} in {self.root}: need _O and _F")
        for stem in sorted(groups):
            files = groups[stem]
            for label, role in ((0, "O"), (1, "F")):
                path = files[role]
                yield ImageSample(
                    sample_id=f"{self.name}/{path.name}",
                    path=path,
                    label=label,
                    mask_path=files.get("B") if label else None,
                )
