"""Bounded, single-frame raster decoding; never re-encode forensic evidence."""

from contextlib import contextmanager
from io import BytesIO
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from PIL import Image

from .schema import LoadedImage

MAX_BYTES = 64 * 1024 * 1024
MAX_PIXELS = 32_000_000
_FORMATS = ("JPEG", "PNG", "TIFF", "BMP", "WEBP", "PPM")


def _read(path: Path) -> bytes:
    with path.open("rb") as source:
        if path.stat().st_size > MAX_BYTES:
            raise ValueError(f"{path}: input exceeds {MAX_BYTES} bytes")
        return source.read(MAX_BYTES + 1)


@contextmanager
def _open(raw_bytes: bytes):
    if not isinstance(raw_bytes, bytes) or not 0 < len(raw_bytes) <= MAX_BYTES:
        raise ValueError(f"expected 1..{MAX_BYTES} encoded bytes")
    with BytesIO(raw_bytes) as buffer, Image.open(buffer, formats=_FORMATS) as image:
        if image.width * image.height > MAX_PIXELS:
            raise ValueError(f"image exceeds {MAX_PIXELS} pixels")
        if getattr(image, 'n_frames', 1) != 1:
            raise ValueError("expected a single-frame image")
        yield image


def decode_image(raw_bytes: bytes) -> LoadedImage:
    with _open(raw_bytes) as source:
        rgb = np.asarray(source.convert("RGB"))
    return LoadedImage(raw_bytes=raw_bytes, rgb=rgb)


def load_image(path: Path) -> LoadedImage:
    return decode_image(_read(path))


def load_mask(path: Path, shape: tuple[int, int]) -> NDArray[np.bool_]:
    """Binary grayscale labels: zero = authentic, any nonzero value = manipulated."""
    with _open(_read(path)) as mask:
        if (mask.height, mask.width) != shape:
            raise ValueError(f"{path}: mask dimensions do not match image dimensions {shape}")
        if mask.mode not in ("1", "L", "I", "I;16", "I;16B", "I;16L"):
            raise ValueError(f"{path}: stage a single-channel grayscale mask, got {mask.mode}")
        return np.asarray(mask) != 0
