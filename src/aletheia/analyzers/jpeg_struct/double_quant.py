"""Double quantization (simplified from Lin, He, Tang & Tang, 2009).

If the image was saved with step q1 and then q2, the levels k of one DCT frequency can
only take some values: the histogram has empty or crowded bins repeating with a period p.
A block whose levels sit in the "should be empty" bins was not quantized with q1, so it
probably came from elsewhere.

Posterior per coefficient, from the histogram h and its local average m over one period:
    P(tampered | k) = m / (m + h(k))
empty bin -> 1, crowded bin -> close to 0, ordinary bin -> 0.5.
"""

import numpy as np

from .bitstream import zigzag_order
from .dct import quantize
from .maps import Evidence, smooth

FREQUENCIES = zigzag_order()[1:13]  # the first 12 AC frequencies: low ones carry most data
MAX_PERIOD = 12
MIN_STRENGTH = 0.6  # how deep the periodic dips must be (0 = none, 1 = empty bins)
MIN_COUNT = 200  # nonzero coefficients needed for a usable histogram


def local_mean(hist: np.ndarray, p: int) -> np.ndarray:
    """Average over a window of exactly one period, centred on each bin."""
    padded = np.pad(hist, (p, p), mode="edge")
    window = np.convolve(padded, np.ones(p) / p, mode="same")
    return window[p:-p]


def find_period(hist: np.ndarray) -> tuple[int, float]:
    """Best period p >= 2 and its strength, from bins 1..K of |k| (bin 0 is skipped)."""
    best_p, best = 1, 0.0
    strengths = {}
    for p in range(2, min(MAX_PERIOD, (len(hist) - 1) // 3) + 1):
        ratio = hist / np.maximum(local_mean(hist, p), 1e-9)  # removes the falling trend
        k = np.arange(p, len(hist) - p)  # skip edges where the window is incomplete
        phases = [ratio[k[k % p == r]].mean() for r in range(p)]
        strengths[p] = 1 - min(phases) / max(max(phases), 1e-9)
    if strengths:
        top = max(strengths.values())
        # A pattern with period p also repeats every 2p: keep the smallest period.
        best_p = min(p for p, s in strengths.items() if s >= 0.9 * top)
        best = strengths[best_p]
    return best_p, best


def double_quant(luma: np.ndarray, table: np.ndarray) -> Evidence:
    levels = np.abs(quantize(luma, table))  # (by, bx, 8, 8); the histogram is symmetric in sign
    total = np.zeros(levels.shape[:2])
    used = np.zeros(levels.shape[:2])
    periods = {}
    for row, col in FREQUENCIES:
        k = levels[:, :, row, col]
        nonzero = k[k > 0]
        if nonzero.size < MIN_COUNT:
            continue
        top = int(np.percentile(nonzero, 99))  # ignore the long sparse tail
        hist = np.bincount(np.minimum(k.ravel(), top + 1), minlength=top + 2)[:top + 1].astype(float)
        p, strength = find_period(hist)
        if strength < MIN_STRENGTH:
            continue
        periods[f"{row},{col}"] = p
        m = local_mean(hist, p)
        posterior = m / np.maximum(m + hist, 1e-9)
        informative = (k > 0) & (k <= top)
        total += np.where(informative, posterior[np.minimum(k, top)], 0)
        used += informative
    if not periods:
        return Evidence(double_compressed=False, reason="no periodic DCT histogram found")
    known = used > 0
    block_map = np.full(total.shape, np.median(total[known] / used[known]) if known.any() else 0.0)
    block_map[known] = total[known] / used[known]
    block_map = smooth(block_map)
    return Evidence(float(np.percentile(block_map, 99)), block_map,
                    double_compressed=True, periods=periods)
