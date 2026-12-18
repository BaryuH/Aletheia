"""JPEG Ghost (Farid, 2009).

Resave at many qualities q and record the error of every block. A region that was once
saved at quality q1 changes least near q1 (its "ghost"). Each block's error curve is
rescaled to 0..1 so that texture, which raises errors at every q, does not matter.
A block is suspicious when, at some quality, it fits much better than the image's
typical block does.
"""

import numpy as np

from .bitstream import standard_table
from .dct import recompress
from .maps import Evidence, block_mean, robust_z, smooth, squash, outlier_score

QUALITIES = range(40, 100, 5)


def ghost(luma: np.ndarray, last_quality: int | None) -> Evidence:
    # At or above the last saved quality every block fits equally well, so stop below it.
    limit = (last_quality or 100) - 5
    qualities = [q for q in QUALITIES if q <= limit]
    if len(qualities) < 2:
        return Evidence(reason="last quality too low to scan below it")
    curves = []
    for q in qualities:
        resaved = recompress(luma, standard_table(q))
        h, w = resaved.shape
        curves.append(smooth(block_mean((luma[:h, :w] - resaved) ** 2)))
    curves = np.stack(curves)  # (qualities, blocks_y, blocks_x)
    low, high = curves.min(axis=0), curves.max(axis=0)
    curves = (curves - low) / np.maximum(high - low, 1e-9)
    typical = np.median(curves, axis=(1, 2))[:, None, None]
    gain = typical - curves  # > 0: this block fits quality q better than typical
    z = robust_z(gain.max(axis=0))
    best = np.asarray(qualities)[gain.argmax(axis=0)]
    suspicious = z > 3
    return Evidence(outlier_score(z), squash(z), qualities=qualities,
                    ghost_quality=int(np.median(best[suspicious])) if suspicious.any() else None)
