"""CFA (Bayer demosaicing) trace analysis from scratch (Ferrara et al., 2012).

Physics / Why this works:
Digital cameras with a Bayer Color Filter Array acquire only half of the Green
pixels directly on a checkerboard lattice (coset A) and interpolate the other half
(coset B) from their neighbors. The bilinear prediction residual
    e(y, x) = G(y, x) - 0.25 * (G(y-1, x) + G(y+1, x) + G(y, x-1) + G(y, x+1))
therefore has systematically smaller variance on interpolated pixels than on
directly acquired pixels, giving a consistent nonzero log-variance ratio
    F(b) = log((var_A(b) + eps) / (var_B(b) + eps))
across authentic camera regions.

Editing (resampling, rotation, blurring, splicing, or odd-shifted copy-move)
either destroys the asymmetry (F -> 0) or flips its phase (F -> -F).
Honest abstention: if an image carries NO global CFA signal (e.g. downsampled
images, CGI, heavy JPEG compression), this module returns score=None instead of
hallucinating anomalies from random noise.
"""

import numpy as np

from .common import Evidence, gaussian_blur, squash, upsample_bilinear


def green_prediction_residual(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Compute bilinear prediction residual e and edge-suppression weights w on Green."""
    g = rgb[..., 1].astype(np.float64)
    # Interior pixels only (drop 1-pixel border where 4-neighbors are incomplete).
    pred = 0.25 * (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:])
    residual = g[1:-1, 1:-1] - pred
    # Down-weight strong semantic edges so variance reflects demosaicing, not contours.
    grad = np.abs(g[2:, 1:-1] - g[:-2, 1:-1]) + np.abs(g[1:-1, 2:] - g[1:-1, :-2])
    weights = 1.0 / (1.0 + (grad / 15.0) ** 2)
    return residual, weights


def cfa_detect(
    rgb: np.ndarray,
    *,
    block_size: int = 16,
    min_global_cfa: float = 0.15,
    eps: float = 0.05,
) -> Evidence:
    """Detect local disruption or phase flip of Bayer Green-channel CFA traces."""
    h, w = rgb.shape[:2]
    if min(h, w) < block_size * 4:
        return Evidence(score=None, heatmap=None, status="too_small")

    residual, weights = green_prediction_residual(rgb)
    rh, rw = residual.shape
    bh, bw = rh // block_size, rw // block_size
    if bh < 3 or bw < 3:
        return Evidence(score=None, heatmap=None, status="too_small")

    res_c = residual[:bh * block_size, :bw * block_size]
    w_c = weights[:bh * block_size, :bw * block_size]

    # Checkerboard cosets (y + x) % 2 == 0 vs 1 inside the cropped interior.
    yy, xx = np.mgrid[0:res_c.shape[0], 0:res_c.shape[1]]
    coset0 = ((yy + xx) & 1) == 0
    coset1 = ~coset0

    def _block_wvar(mask: np.ndarray) -> np.ndarray:
        wm = np.where(mask, w_c, 0.0).reshape(bh, block_size, bw, block_size).swapaxes(1, 2)
        we2 = np.where(mask, w_c * res_c * res_c, 0.0).reshape(bh, block_size, bw, block_size).swapaxes(1, 2)
        return we2.sum(axis=(2, 3)) / np.maximum(wm.sum(axis=(2, 3)), 1e-6)

    var0 = _block_wvar(coset0)
    var1 = _block_wvar(coset1)

    # Ignore completely flat/saturated blocks where neither coset has measurable residual.
    active = (var0 + var1) >= 0.04
    if float(active.mean()) < 0.2:
        return Evidence(
            score=None,
            heatmap=None,
            status="no_cfa_signal",
            cfa_present=False,
            global_cfa_strength=0.0,
        )

    feat = np.log((var0 + eps) / (var1 + eps))
    global_med = float(np.median(feat[active]))
    global_strength = abs(global_med)

    if global_strength < min_global_cfa:
        return Evidence(
            score=None,
            heatmap=None,
            status="no_cfa_signal",
            cfa_present=False,
            global_cfa_strength=round(global_strength, 4),
        )

    # Anomaly: how far each active block deviates from the dominant global CFA log-ratio.
    dev = np.where(active, np.abs(feat - global_med), 0.0)
    mad_scale = 1.4826 * float(np.median(dev[active]))
    # Floor scale at 25% of global CFA strength so clean images with tiny MAD do not over-fire.
    scale = max(mad_scale, 0.25 * global_strength)
    z_map = dev / scale
    z_smooth = gaussian_blur(z_map, sigma=0.75)

    excess_z = np.maximum(z_smooth - 1.5, 0.0)
    block_heat = squash(excess_z, half=2.5)
    heatmap = upsample_bilinear(block_heat, (h, w))

    peak_z = float(np.percentile(excess_z, 98))
    score = float(squash(peak_z, half=2.5))
    return Evidence(
        score=score,
        heatmap=heatmap,
        status="ok",
        cfa_present=True,
        global_cfa_strength=round(global_strength, 4),
        dominant_coset=0 if global_med > 0 else 1,
        max_deviation_z=round(float(z_smooth.max()), 3),
    )
