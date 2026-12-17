"""Contracts shared by dataset, analyzer, fusion and evaluation code."""

from dataclasses import dataclass, field
from math import isfinite
from numbers import Real
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray


def _in_range(value: Real, name: str, low: float = 0.0) -> None:
    if (isinstance(value, bool) or not isinstance(value, Real)
            or not isfinite(value) or not low <= value <= 1.0):
        raise ValueError(f"{name} must be finite and in [{low}, 1]")


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class LoadedImage:
    """Original encoded bytes paired with decoded RGB pixels in stored orientation."""

    raw_bytes: bytes
    rgb: NDArray[np.uint8]

    def __post_init__(self) -> None:
        if not isinstance(self.raw_bytes, bytes) or not self.raw_bytes:
            raise ValueError("raw_bytes must be nonempty bytes")
        if (not isinstance(self.rgb, np.ndarray) or self.rgb.dtype != np.uint8
                or self.rgb.ndim != 3 or self.rgb.shape[2] != 3 or not self.rgb.size):
            raise ValueError("rgb must be a nonempty H×W×3 uint8 array")
        self.rgb.flags.writeable = False


@dataclass(frozen=True, slots=True, kw_only=True)
class ImageSample:
    """Lazy sample descriptor. Label: 0 authentic, 1 manipulated, None unknown."""

    sample_id: str
    path: Path
    label: int | None = None
    mask_path: Path | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.sample_id, str) or not self.sample_id.strip():
            raise ValueError("sample_id must be a nonempty string")
        if not isinstance(self.path, Path) or (self.mask_path is not None
                                               and not isinstance(self.mask_path, Path)):
            raise TypeError("sample paths must be pathlib.Path instances")
        if self.label is not None and (type(self.label) is not int or self.label not in (0, 1)):
            raise ValueError("label must be 0, 1 or None")


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class ForensicResult:
    """Scores indicate manipulation, never authenticity. None denotes no evidence."""

    analyzer: str
    score: float | None
    heatmap: NDArray[np.floating] | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.analyzer, str) or not self.analyzer.strip():
            raise ValueError("analyzer must be a nonempty identifier")
        if self.score is not None:
            _in_range(self.score, "score")
        if self.heatmap is not None:
            h = self.heatmap
            if (not isinstance(h, np.ndarray) or h.ndim != 2 or not h.size
                    or not np.issubdtype(h.dtype, np.floating)
                    or not (0 <= h.min() and h.max() <= 1)):
                raise ValueError("heatmap must be a nonempty H×W float array in [0, 1]")
        if not isinstance(self.details, dict):
            raise TypeError("details must be a dictionary")


@dataclass(frozen=True, slots=True, kw_only=True)
class BenchmarkMetrics:
    """None means not estimable, not zero. Pixel metrics are per-image macro means."""

    image_auc: float | None = None
    image_f1: float | None = None
    image_accuracy: float | None = None
    pixel_iou: float | None = None
    pixel_f1: float | None = None
    pixel_mcc: float | None = None

    def __post_init__(self) -> None:
        for name in self.__slots__:
            value = getattr(self, name)
            if value is not None:
                _in_range(value, name, -1.0 if name == 'pixel_mcc' else 0.0)
