"""DWT high-frequency sensor noise inconsistency from scratch (Mahdian & Saic, 2009).

Pipeline:
1. Convert RGB to BT.601 luminance Y.
2. Apply separable 2D Daubechies-4 (db4, 8-tap, 4 vanishing moments) high-pass
   wavelet filter along rows and columns, then downsample by 2 -> HH1 subband.
   Why db4? Four vanishing moments cancel constant, linear, quadratic, and cubic
   smooth image structure, isolating sensor noise far cleaner than 2-tap Haar.
3. Divide HH1 into blocks and estimate each block's noise std via Donoho's MAD
   estimator: sigma_b = median(|HH1_b|) / 0.6745 (immune to sharp object edges).
4. Compute two-sided robust z-score on log(sigma_b + eps) so BOTH unusually noisy
   splices AND unusually smooth (blurred, resampled, inpainted) regions stand out.
"""

import numpy as np

from .common import (
    Evidence,
    convolve1d_reflect,
    gaussian_blur,
    robust_z,
    squash,
    to_luma,
    upsample_bilinear,
)

# Exact orthonormal Daubechies-4 (db4) scaling filter h0 and QMF wavelet high-pass h1.
DB4_LOW = np.array([
    -0.010597401785069032,
     0.0328830116668852,
     0.030841381835560764,
    -0.18703481171909309,
    -0.027983769416859854,
     0.6308807679298589,
     0.7148465705529157,
     0.2303778133088965,
], dtype=np.float64)

DB4_HIGH = np.array([((-1) ** k) * DB4_LOW[7 - k] for k in range(8)], dtype=np.float64)

# For Z ~ N(0, 1), P(|Z| <= 0.67448975) = 0.5 -> Donoho's robust noise scale factor.
MAD_GAUSS_NORM = 0.67448975


def extract_hh1(luma: np.ndarray) -> np.ndarray:
    """Compute diagonal detail subband HH1 of 1-level 2D db4 DWT."""
    high_rows = convolve1d_reflect(luma, DB4_HIGH, axis=0)[::2, :]
    hh1 = convolve1d_reflect(high_rows, DB4_HIGH, axis=1)[:, ::2]
    return hh1


def dwt_noise_detect(
    rgb: np.ndarray,
    *,
    block_size: int = 16,
    z_half: float = 3.0,
) -> Evidence:
    """Estimate local DWT HH1 noise std and flag anomalous noise regions."""
    h, w = rgb.shape[:2]
    if min(h, w) < block_size * 4:
        return Evidence(score=None, heatmap=None, status="too_small")

    luma = to_luma(rgb)
    hh1 = extract_hh1(luma)
    bh = hh1.shape[0] // block_size
    bw = hh1.shape[1] // block_size
    if bh < 3 or bw < 3:
        return Evidence(score=None, heatmap=None, status="too_small")

    cropped = hh1[:bh * block_size, :bw * block_size]
    blocks = cropped.reshape(bh, block_size, bw, block_size).swapaxes(1, 2)
    sigma_map = np.median(np.abs(blocks), axis=(2, 3)) / MAD_GAUSS_NORM

    # Work in log-sigma space so multiplicative noise ratios (2x noisier vs 2x smoother) are symmetric.
    log_sigma = np.log(sigma_map + 0.25)
    z_two_sided = np.abs(robust_z(log_sigma))
    # Mild block smoothing keeps single textured blocks from firing alone.
    z_smooth = gaussian_blur(z_two_sided, sigma=0.75)

    # Suppress noise-map noise below 1.5 robust stds so natural texture variation stays low.
    excess_z = np.maximum(z_smooth - 1.5, 0.0)
    block_heat = squash(excess_z, half=z_half)
    heatmap = upsample_bilinear(block_heat, (h, w))

    # Image score uses the 98th percentile of smoothed excess z-scores (regions are often small).
    peak_z = float(np.percentile(excess_z, 98))
    score = float(squash(peak_z, half=z_half))

    q25, q50, q75 = np.percentile(sigma_map, [25, 50, 75])
    return Evidence(
        score=score,
        heatmap=heatmap,
        block_grid=[int(bh), int(bw)],
        median_sigma=round(float(q50), 4),
        sigma_iqr=round(float(q75 - q25), 4),
        max_robust_z=round(float(z_smooth.max()), 3),
    )
