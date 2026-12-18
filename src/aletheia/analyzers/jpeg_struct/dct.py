"""The JPEG pipeline on the luminance channel, written with NumPy only.

encode: pixels -> subtract 128 -> 8x8 DCT -> divide by table and round
decode: multiply by table -> inverse DCT -> add 128 -> round and clip to 0..255
"""

import numpy as np

N = 8


def to_luma(rgb: np.ndarray) -> np.ndarray:
    """JPEG's Y channel (JFIF/BT.601 weights), as float."""
    rgb = rgb.astype(np.float64)
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def dct_matrix() -> np.ndarray:
    """C[u, x] = a(u) cos((2x + 1) u pi / 16). Row u is the u-th cosine pattern.

    a(0) = sqrt(1/8), otherwise sqrt(2/8), so C is orthonormal: C @ C.T = I.
    """
    u = np.arange(N)[:, None]
    x = np.arange(N)[None, :]
    scale = np.where(u == 0, np.sqrt(1 / N), np.sqrt(2 / N))
    return scale * np.cos((2 * x + 1) * u * np.pi / (2 * N))


C = dct_matrix()


def to_blocks(channel: np.ndarray) -> np.ndarray:
    """(H, W) -> (H//8, W//8, 8, 8). A partial block at the right/bottom edge is dropped."""
    h, w = channel.shape[0] // N * N, channel.shape[1] // N * N
    if not h or not w:
        raise ValueError("image is smaller than one 8x8 block")
    return channel[:h, :w].reshape(h // N, N, w // N, N).swapaxes(1, 2)


def from_blocks(blocks: np.ndarray) -> np.ndarray:
    by, bx = blocks.shape[:2]
    return blocks.swapaxes(1, 2).reshape(by * N, bx * N)


def dct2(blocks: np.ndarray) -> np.ndarray:
    """2-D DCT of every block: transform the rows, then the columns."""
    return C @ blocks @ C.T


def idct2(coefficients: np.ndarray) -> np.ndarray:
    return C.T @ coefficients @ C


def quantize(channel: np.ndarray, table: np.ndarray) -> np.ndarray:
    """Integer levels k = round(DCT / q) that a JPEG file would store."""
    return np.rint(dct2(to_blocks(channel) - 128) / table).astype(np.int64)


def dequantize(levels: np.ndarray, table: np.ndarray) -> np.ndarray:
    """Decoded pixels from stored levels: k * q, inverse DCT, back to 8-bit."""
    return np.clip(np.rint(idct2(levels * table) + 128), 0, 255)


def recompress(channel: np.ndarray, table: np.ndarray) -> np.ndarray:
    """Simulate saving and reopening the channel with this table (cropped to whole blocks)."""
    return from_blocks(dequantize(quantize(channel, table), table))
