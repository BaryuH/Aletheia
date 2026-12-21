"""Stage the extracted AutoSplice JPEG-75 release using the frozen split manifest."""

import argparse
import csv
import errno
import os
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from .autosplice import AutoSpliceDataset

_SPLITS = {"train": "train", "validation": "val", "test": "test"}
_RELEASE_FOLDERS = {"authentic": "Authentic", "manipulated": "Forged_JPEG75"}
_SAMPLE_ID = re.compile(r"autosplice/(authentic|manipulated)/([0-9]+)(_[0-9]+)?\.jpg")
_LINK_UNAVAILABLE = {errno.EXDEV, errno.EPERM, errno.EACCES, errno.ENOSYS, errno.ENOTSUP}


def _read_manifest(manifest: Path, source: Path) -> dict[str, dict[str, tuple[Path, Path | None]]]:
    splits: dict[str, dict[str, tuple[Path, Path | None]]] = {split: {} for split in _SPLITS}
    group_splits: dict[str, str] = {}
    originals: set[str] = set()
    seen: set[str] = set()
    with manifest.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["sample_id", "source_group", "split"]:
            raise ValueError(f"{manifest}: expected sample_id,source_group,split columns")
        for row in reader:
            where = f"{manifest}:{reader.line_num}"
            sample_id, group, split = (row[key] for key in reader.fieldnames)
            match = _SAMPLE_ID.fullmatch(sample_id or "")
            if None in row or match is None or split not in splits:
                raise ValueError(f"{where}: invalid AutoSplice sample ID or split: {row}")
            label, source_id, edit = match.groups()
            manipulated = label == "manipulated"
            if manipulated != (edit is not None) or group != f"autosplice/{source_id}":
                raise ValueError(f"{where}: {sample_id} does not match source_group {group!r}")
            if sample_id in seen:
                raise ValueError(f"{where}: duplicate sample_id {sample_id}")
            seen.add(sample_id)
            if group_splits.setdefault(group, split) != split:
                raise ValueError(f"{where}: source group {group} appears in multiple splits")
            if not manipulated:
                originals.add(group)
            file_name = sample_id.rsplit("/", 1)[1]
            mask = source / "Mask" / f"{source_id}_mask.png" if manipulated else None
            splits[split][sample_id] = (source / _RELEASE_FOLDERS[label] / file_name, mask)

    missing = sorted(group_splits.keys() - originals)
    if missing:
        raise ValueError(f"{manifest}: missing authentic row for source group {missing[0]}")
    for split, entries in splits.items():
        if not any(mask is not None for _, mask in entries.values()):
            raise ValueError(f"{manifest}: {split} has no edited images")
    return splits


def _link_or_copy(source: Path, target: Path) -> None:
    try:
        os.link(source, target)
    except OSError as exc:
        if exc.errno not in _LINK_UNAVAILABLE:
            raise
        shutil.copyfile(source, target)


def _write_split(root: Path, entries: dict[str, tuple[Path, Path | None]]) -> int:
    dataset = root / "autosplice"
    for folder in ("authentic", "manipulated", "masks"):
        (dataset / folder).mkdir(parents=True)

    mask_sizes: dict[Path, tuple[int, int]] = {}
    expected_masks: set[str] = set()
    for sample_id, (source, mask) in entries.items():
        target = root / sample_id
        with Image.open(source) as image:
            if image.format != "JPEG":
                raise ValueError(f"{source}: expected a JPEG image")
            size = image.size
        if mask is not None:
            if mask not in mask_sizes:
                with Image.open(mask) as annotation:
                    if annotation.format != "PNG" or annotation.mode not in ("1", "L", "I;16", "I"):
                        raise ValueError(f"{mask}: expected a grayscale PNG mask")
                    mask_sizes[mask] = annotation.size
            if mask_sizes[mask] != size:
                raise ValueError(f"{mask}: dimensions {mask_sizes[mask]} do not match {source} {size}")
            _link_or_copy(mask, dataset / "masks" / f"{target.stem}.png")
            expected_masks.add(sample_id)
        _link_or_copy(source, target)

    samples = {sample.sample_id: sample.mask_path for sample in AutoSpliceDataset(dataset)}
    if samples.keys() != entries.keys() or {key for key, mask in samples.items() if mask} != expected_masks:
        raise ValueError(f"{root}: staged image or mask IDs do not match the manifest")
    return len(expected_masks)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="folder containing Authentic, Forged_JPEG75 and Mask")
    parser.add_argument("--manifest", type=Path, default=Path("data/splits/autosplice.csv"))
    parser.add_argument("--output-root", type=Path, required=True, help="new directory for train, val and test")
    args = parser.parse_args()
    try:
        if args.output_root.exists() or args.output_root.is_symlink():
            raise FileExistsError(f"{args.output_root} already exists; choose a new directory")
        splits = _read_manifest(args.manifest, args.source)
        args.output_root.parent.mkdir(parents=True, exist_ok=True)
        # Publish only after all three splits have passed loader validation.
        with TemporaryDirectory(prefix=".autosplice-", dir=args.output_root.parent) as temp:
            staged = Path(temp) / "staged"
            counts = {split: _write_split(staged / _SPLITS[split], entries) for split, entries in splits.items()}
            shutil.copyfile(args.manifest, staged / "manifest.csv")
            staged.rename(args.output_root)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(1, f"stage-autosplice: {exc}\n")
    for split, entries in splits.items():
        print(f"{_SPLITS[split]}: {len(entries)} images, {counts[split]} masks")
    print(f"Verified split root: {args.output_root}")


if __name__ == "__main__":
    main()
