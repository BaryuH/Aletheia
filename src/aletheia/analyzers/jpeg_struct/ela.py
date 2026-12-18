"""Error Level Analysis (Krawetz, 2007).

Save the image once more and measure how much each block changes. A block that already
went through this quantization barely moves; a block with a different history moves more.
Weakness: edges and texture always change more, even in authentic images.
"""

import numpy as np

from .bitstream import standard_table
from .dct import recompress
from .maps import Evidence, block_mean, robust_z, smooth, squash, outlier_score

QUALITY = 90


def ela(luma: np.ndarray, quality: int = QUALITY) -> Evidence:
    resaved = recompress(luma, standard_table(quality))
    h, w = resaved.shape
    error = np.abs(luma[:h, :w] - resaved)  # the "error level" of every pixel
    z = robust_z(smooth(block_mean(error)))
    return Evidence(outlier_score(z), squash(z), quality=quality,
                    mean_error=round(float(error.mean()), 4))
