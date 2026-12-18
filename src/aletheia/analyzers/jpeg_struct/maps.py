"""Turn per-block measurements into scores and heatmaps that all three methods share.

A map is (blocks_y, blocks_x). "Suspicious" always means "unlike the rest of this image",
so every method is compared against the image's own typical block, never a fixed value.
"""

import numpy as np

from .dct import N, to_blocks

Z_HALF = 3.0  # a block 3 robust standard deviations above typical maps to 0.5


def block_mean(values: np.ndarray) -> np.ndarray:
    return to_blocks(values).mean(axis=(2, 3))


def smooth(block_map: np.ndarray, radius: int = 1) -> np.ndarray:
    """Average each block with its neighbours so one noisy block does not decide alone."""
    padded = np.pad(block_map, radius, mode="edge")
    size = 2 * radius + 1
    total = sum(padded[i:i + block_map.shape[0], j:j + block_map.shape[1]]
                for i in range(size) for j in range(size))
    return total / size ** 2


def robust_z(block_map: np.ndarray) -> np.ndarray:
    """(value - median) / (1.4826 * MAD). Median and MAD ignore the few odd blocks we look for."""
    median = np.median(block_map)
    scale = 1.4826 * np.median(np.abs(block_map - median))
    if scale <= 1e-12:
        scale = float(block_map.std()) or 1.0
    return (block_map - median) / scale


def squash(z: np.ndarray | float) -> np.ndarray | float:
    """Map 0..infinity to 0..1: z/(z + 3). Negative z (less suspicious than typical) is 0."""
    z = np.maximum(z, 0)
    return z / (z + Z_HALF)


def outlier_score(z: np.ndarray) -> float:
    """Image score: how far the most suspicious 1% of blocks stand out."""
    return float(squash(np.percentile(z, 99)))


def to_pixels(block_map: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """Repeat each block value over its 8x8 pixels; edge pixels outside whole blocks copy the nearest block."""
    pixels = np.repeat(np.repeat(block_map, N, axis=0), N, axis=1)
    pad = ((0, shape[0] - pixels.shape[0]), (0, shape[1] - pixels.shape[1]))
    return np.clip(np.pad(pixels, pad, mode="edge"), 0, 1).astype(np.float32)


class Evidence:
    """What one method returns: image score, block map (both None = abstain) and notes."""

    def __init__(self, score: float | None = None, block_map: np.ndarray | None = None, **details):
        self.score, self.block_map, self.details = score, block_map, details
