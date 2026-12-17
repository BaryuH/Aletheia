"""Stable interfaces for independently developed modules."""

from abc import ABC, abstractmethod
from collections.abc import Iterator

from .schema import ForensicResult, ImageSample, LoadedImage


class BaseForensicAnalyzer(ABC):
    name: str

    @abstractmethod
    def analyze(self, image: LoadedImage) -> ForensicResult:
        """Analyze without modifying input; any heatmap must match image.rgb.shape[:2]."""


class BaseDataset(ABC):
    @abstractmethod
    def __iter__(self) -> Iterator[ImageSample]:
        """Yield sample descriptors in deterministic order, without decoding images."""
