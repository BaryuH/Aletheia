"""Block-DCT copy-move detection from scratch (Fridrich et al., 2003 + NCC verification).

Pipeline:
1. Extract overlapping 8x8 luminance blocks on a strided grid (stride=2).
2. Filter out flat AND smooth-gradient (sky/bokeh) blocks using BOTH variance and
   2nd-derivative Laplacian energy (linear ramps have Laplacian == 0).
3. Compute exact orthonormal 2D DCT (C @ B @ C.T) and keep the first 16 zigzag
   low-frequency coefficients plus per-block mean RGB.
4. Quantize feature vectors and sort lexicographically in O(N log N).
5. Compare each block to its next W sorted neighbors and accumulate canonical
   shift vectors (dy, dx) in a Hough vote table.
6. Verify top shift peaks with sub-stride {-1, 0, +1}^2 RGB MAD + zero-mean patch
   NCC, then refine each surviving shift with dense warped RGB+NCC localization.
7. Flag natural repetitive textures when many distinct shifts cover a wide area.
"""

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from .common import (
    Evidence,
    box_mean,
    gaussian_blur,
    laplacian_energy,
    squash,
    to_luma,
    verify_affine_pair_ncc,
)

BLOCK_SIZE = 8
NUM_COEFFS = 16
# About 8 MiB per float64 stack of 8x8 windows; process at least one complete grid row.
_BLOCKS_PER_BATCH = 16_384


def dct_matrix(n: int = BLOCK_SIZE) -> np.ndarray:
    """Orthonormal n x n DCT-II matrix: C[u, x] = a(u) cos((2x + 1) u pi / (2n))."""
    u = np.arange(n, dtype=np.float64)[:, None]
    x = np.arange(n, dtype=np.float64)[None, :]
    scale = np.where(u == 0, np.sqrt(1.0 / n), np.sqrt(2.0 / n))
    return scale * np.cos((2.0 * x + 1.0) * u * np.pi / (2.0 * n))


def zigzag_indices(n: int = BLOCK_SIZE, k: int = NUM_COEFFS) -> tuple[np.ndarray, np.ndarray]:
    """First k (row, col) coordinates in JPEG zigzag order (low -> high frequency)."""
    coords: list[tuple[int, int]] = []
    for diag in range(2 * n - 1):
        r0 = max(0, diag - n + 1)
        r1 = min(n - 1, diag)
        line = [(r, diag - r) for r in range(r0, r1 + 1)]
        coords.extend(reversed(line) if diag % 2 == 0 else line)
    rows, cols = zip(*coords[:k])
    return np.asarray(rows, dtype=np.intp), np.asarray(cols, dtype=np.intp)


_C8 = dct_matrix(BLOCK_SIZE)
_ZZ_R, _ZZ_C = zigzag_indices(BLOCK_SIZE, NUM_COEFFS)
_Q_STEPS = np.array([8, 6, 6, 8, 8, 8, 10, 10, 10, 10, 12, 12, 12, 12, 12, 16], dtype=np.float64)


def extract_dct_features(
    luma: np.ndarray,
    rgb: np.ndarray,
    lap_e: np.ndarray,
    stride: int = 2,
    min_variance: float = 35.0,
    min_lap: float = 2.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, tuple[int, int]]:
    """Extract low-frequency 8x8 DCT + mean RGB vectors for textured blocks on a strided grid."""
    smooth_luma = gaussian_blur(luma, sigma=0.7)
    windows = sliding_window_view(smooth_luma, (BLOCK_SIZE, BLOCK_SIZE))[::stride, ::stride]
    gh, gw = windows.shape[:2]
    half = BLOCK_SIZE // 2
    ys_c = slice(half, half + gh * stride, stride)
    xs_c = slice(half, half + gw * stride, stride)
    lap_grid = lap_e[ys_c, xs_c]

    # Count first: allocate the outputs once even when almost every block is textured.
    # Copy only this strip so var reduces contiguous 8x8 blocks as in the full-grid version.
    rows = max(1, _BLOCKS_PER_BATCH // gw)
    starts = range(0, gh, rows)
    active = np.empty((gh, gw), dtype=bool)
    for start in starts:
        strip = slice(start, start + rows)
        variances = np.ascontiguousarray(windows[strip]).var(axis=(-2, -1))
        active[strip] = (variances >= min_variance) & (lap_grid[strip] >= min_lap)

    n = np.count_nonzero(active)
    if n < 2:
        n = 0
    features = np.empty((n, NUM_COEFFS), dtype=np.float64)
    quantized = np.empty((n, NUM_COEFFS), dtype=np.int32, order="F")  # contiguous lexsort keys
    coords = np.empty((n, 2), dtype=np.int32)
    block_rgb = np.empty((n, 3), dtype=np.float64)
    if not n:
        return features, quantized, block_rgb, coords, (gh, gw)

    pos = 0
    for start in starts:
        ys, xs = np.nonzero(active[start:start + rows])
        if not ys.size:
            continue
        ys += start
        dest = slice(pos, pos + ys.size)
        coords[dest, 0], coords[dest, 1] = ys, xs
        blocks = windows[ys, xs]
        blocks -= 128.0
        dct = (_C8 @ blocks) @ _C8.T
        features[dest] = dct[:, _ZZ_R, _ZZ_C]
        quantized[dest] = np.rint(features[dest] / _Q_STEPS)
        pos += ys.size

    del windows, smooth_luma, active, blocks, dct
    for channel in range(3):
        means = box_mean(rgb[..., channel], half)[ys_c, xs_c]
        block_rgb[:, channel] = means[coords[:, 0], coords[:, 1]]
        del means
    return features, quantized, block_rgb, coords, (gh, gw)


def _patch_ncc(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Zero-mean Normalized Cross-Correlation per block pair over (4, 4, 3) RGB samples."""
    af = a.reshape(a.shape[0], -1)
    bf = b.reshape(b.shape[0], -1)
    a0 = af - af.mean(axis=1, keepdims=True)
    b0 = bf - bf.mean(axis=1, keepdims=True)
    num = np.einsum("ij,ij->i", a0, b0)
    den = np.sqrt(np.einsum("ij,ij->i", a0, a0) * np.einsum("ij,ij->i", b0, b0)) + 1e-6
    return num / den


def _neighbor_votes(
    features, rgb_means, coords, grid, window, max_feat_sq, max_rgb_diff, min_dist_grid_sq,
):
    """Compare sorted neighbors in bounded slices. Keep their indices, not duplicate coordinates."""
    gh, gw = grid
    # The signed horizontal bin lies in [-gw//2, gw//2] (canonical dy is nonnegative).
    span = 2 * (gw // 2) + 1
    counts = np.zeros((gh // 2 + 1) * span, dtype=np.intp)
    candidates = []
    n = len(coords)
    for offset in range(1, min(window + 1, n)):
        for start in range(0, n - offset, _BLOCKS_PER_BATCH):
            stop = min(start + _BLOCKS_PER_BATCH, n - offset)
            left, right = slice(start, stop), slice(start + offset, stop + offset)
            df = features[left] - features[right]
            feat_sq = np.einsum("ij,ij->i", df, df)
            drgb = np.abs(rgb_means[left] - rgb_means[right]).max(axis=1)
            ids = np.flatnonzero((feat_sq <= max_feat_sq) & (drgb <= max_rgb_diff)) + start
            if not ids.size:
                continue
            dc = coords[ids + offset] - coords[ids]
            far = dc[:, 0] * dc[:, 0] + dc[:, 1] * dc[:, 1] >= min_dist_grid_sq
            if not far.any():
                continue
            ids, dc = ids[far], dc[far]
            flip = (dc[:, 0] < 0) | ((dc[:, 0] == 0) & (dc[:, 1] < 0))
            dc[flip] *= -1
            bins = np.rint(dc / 2.0).astype(np.intp)
            keys = bins[:, 0] * span + bins[:, 1] + gw // 2
            np.add.at(counts, keys, 1)
            candidates.append((ids, offset, keys))
    return counts, candidates


def _sample_shift_pairs(candidates, coords, key, count):
    """Gather only the original [::step] sample for a winning bin, in neighbor visit order."""
    step = max(1, count // 4000)
    pa = np.empty(((count + step - 1) // step, 2), dtype=coords.dtype)
    pb = np.empty_like(pa)
    pos = skip = 0
    for ids, offset, keys in candidates:
        matches = ids[keys == key]
        selected = matches[skip::step]
        skip = (skip - matches.size) % step
        if not selected.size:
            continue
        a, b = coords[selected], coords[selected + offset]
        flip = (b[:, 0] < a[:, 0]) | ((b[:, 0] == a[:, 0]) & (b[:, 1] < a[:, 1]))
        dest = slice(pos, pos + selected.size)
        pa[dest] = np.where(flip[:, None], b, a)
        pb[dest] = np.where(flip[:, None], a, b)
        pos += selected.size
    return pa, pb


def block_dct_detect(
    rgb: np.ndarray,
    *,
    stride: int = 2,
    window: int = 10,
    min_variance: float = 35.0,
    min_lap: float = 2.0,
    max_feat_dist: float = 18.0,
    max_rgb_diff: float = 7.0,
    max_patch_mad: float = 5.0,
    min_patch_ncc: float = 0.85,
    min_spatial_px: float = 20.0,
    min_shift_pairs: int = 10,
) -> Evidence:
    """Detect translated copy-move regions via sorted 8x8 DCT + zero-mean NCC verification."""
    h, w = rgb.shape[:2]
    if min(h, w) < BLOCK_SIZE * 4:
        return Evidence(score=None, heatmap=None, status="too_small")

    luma = to_luma(rgb)
    lap_e = laplacian_energy(luma, radius=3)

    features, quantized, block_rgb, coords, (gh, gw) = extract_dct_features(
        luma, rgb, lap_e, stride=stride, min_variance=min_variance, min_lap=min_lap,
    )
    n_blocks = features.shape[0]
    if n_blocks < min_shift_pairs * 2:
        return Evidence(
            score=0.0,
            heatmap=np.zeros((h, w), dtype=np.float32),
            active_blocks=int(n_blocks),
            candidate_pairs=0,
            strong_shifts=0,
            dominant_shift=None,
            dominant_pairs=0,
            repetitive_pattern_suspected=False,
        )

    order = np.lexsort(quantized.T[::-1])
    del quantized
    sorted_feat = features[order]
    del features
    sorted_rgb = block_rgb[order]
    del block_rgb
    sorted_coords = coords[order]
    del coords, order

    counts, candidates = _neighbor_votes(
        sorted_feat, sorted_rgb, sorted_coords, (gh, gw), window,
        max_feat_dist * max_feat_dist, max_rgb_diff, (min_spatial_px / stride) ** 2,
    )
    del sorted_feat, sorted_rgb
    n_pairs = int(counts.sum())
    strong_idx = np.flatnonzero(counts >= max(1, min_shift_pairs))
    if strong_idx.size == 0:
        return Evidence(
            score=0.0,
            heatmap=np.zeros((h, w), dtype=np.float32),
            active_blocks=int(n_blocks),
            candidate_pairs=n_pairs,
            strong_shifts=0,
            dominant_shift=None,
            dominant_pairs=int(counts.max()),
            repetitive_pattern_suspected=False,
        )

    # Verify top candidate shifts using sub-stride {-1,0,+1}^2 RGB MAD AND zero-mean NCC.
    strong_order = strong_idx[np.argsort(counts[strong_idx])[::-1]]
    oy, ox = np.mgrid[0:BLOCK_SIZE:2, 0:BLOCK_SIZE:2]

    verified_clusters: list[tuple[int, np.ndarray, np.ndarray, tuple[float, float]]] = []
    for idx in strong_order[:12]:
        pa_chk, pb_chk = _sample_shift_pairs(candidates, sorted_coords, idx, counts[idx])

        ay = pa_chk[:, 0:1, None] * stride + oy[None, :, :]
        ax = pa_chk[:, 1:2, None] * stride + ox[None, :, :]
        patch_a = rgb[ay, ax].astype(np.float32, copy=False)
        by0 = pb_chk[:, 0:1, None] * stride + oy[None, :, :]
        bx0 = pb_chk[:, 1:2, None] * stride + ox[None, :, :]

        # Pick the single sub-stride offset (dy_sub, dx_sub) with the highest verified count.
        best_good = np.zeros(pa_chk.shape[0], dtype=bool)
        best_sub = (0, 0)
        for dy_sub in (-1, 0, 1):
            by_s = np.clip(by0 + dy_sub, 0, h - 1)
            for dx_sub in (-1, 0, 1):
                bx_s = np.clip(bx0 + dx_sub, 0, w - 1)
                patch_b = rgb[by_s, bx_s].astype(np.float32, copy=False)
                mad = np.abs(patch_a - patch_b).mean(axis=(1, 2, 3))
                good = (mad <= max_patch_mad) & (_patch_ncc(patch_a, patch_b) >= min_patch_ncc)
                if int(good.sum()) > int(best_good.sum()):
                    best_good = good
                    best_sub = (dy_sub, dx_sub)

        n_good = int(best_good.sum())
        if n_good >= min_shift_pairs:
            med_shift = np.median(pb_chk[best_good] - pa_chk[best_good], axis=0)
            shift_px = (
                float(med_shift[0] * stride + best_sub[0]),
                float(med_shift[1] * stride + best_sub[1]),
            )
            verified_clusters.append((n_good, pa_chk[best_good], pb_chk[best_good], shift_px))

    del candidates, counts, sorted_coords, strong_idx, strong_order
    if not verified_clusters:
        return Evidence(
            score=0.0,
            heatmap=np.zeros((h, w), dtype=np.float32),
            active_blocks=int(n_blocks),
            candidate_pairs=n_pairs,
            strong_shifts=0,
            dominant_shift=None,
            dominant_pairs=0,
            repetitive_pattern_suspected=False,
        )

    verified_clusters.sort(key=lambda item: item[0], reverse=True)
    strong_shift_count = len(verified_clusters)

    # Dense shifted RGB+NCC confirmation on top 3 shifts produces pixel-sharp object masks
    # and eliminates residual smooth-background coincidences.
    heatmap = np.zeros((h, w), dtype=np.float64)
    total_confirmed = 0
    best_shift_px = None
    best_pairs = 0
    half_b = BLOCK_SIZE / 2.0
    rgb_f64 = rgb.astype(np.float64, copy=False)

    for cnt, pa_v, pb_v, (dy_px, dx_px) in verified_clusters[:3]:
        T = np.array([[1.0, 0.0, dx_px], [0.0, 1.0, dy_px]], dtype=np.float64)
        src_xy = np.column_stack((pa_v[:, 1] * stride + half_b, pa_v[:, 0] * stride + half_b))
        dst_xy = np.column_stack((pb_v[:, 1] * stride + half_b, pb_v[:, 0] * stride + half_b))
        hmap_c, conf_px = verify_affine_pair_ncc(
            luma, rgb_f64, lap_e, T, src_xy, dst_xy,
            ncc_thresh=0.82, max_rgb_mad=10.0, min_var=25.0, min_lap=1.6,
            min_comp_area=48, seed_radius=10,
        )
        if conf_px >= 100:
            np.maximum(heatmap, hmap_c, out=heatmap)
            total_confirmed += conf_px
            if best_shift_px is None:
                best_shift_px = (dy_px, dx_px)
                best_pairs = cnt
        del hmap_c

    del rgb_f64
    if total_confirmed == 0:
        return Evidence(
            score=0.0,
            heatmap=np.zeros((h, w), dtype=np.float32),
            active_blocks=int(n_blocks),
            candidate_pairs=n_pairs,
            strong_shifts=strong_shift_count,
            dominant_shift=verified_clusters[0][3],
            dominant_pairs=verified_clusters[0][0],
            repetitive_pattern_suspected=False,
        )

    heatmap = gaussian_blur(heatmap, sigma=1.5)
    peak = float(heatmap.max())
    if peak > 0:
        heatmap = np.clip(heatmap / peak, 0.0, 1.0)

    coverage = float((heatmap > 0.15).mean())
    repetitive_suspected = (strong_shift_count >= 5) and (coverage > 0.30)

    raw_strength = float(total_confirmed) / 600.0
    score = float(squash(raw_strength, half=1.5))
    if repetitive_suspected:
        damping = 1.0 / (1.0 + max(0, strong_shift_count - 3))
        score *= damping
        heatmap *= damping

    return Evidence(
        score=score,
        heatmap=heatmap.astype(np.float32),
        active_blocks=int(n_blocks),
        candidate_pairs=n_pairs,
        strong_shifts=strong_shift_count,
        dominant_shift=best_shift_px,
        dominant_pairs=best_pairs,
        confirmed_pixels=int(total_confirmed),
        coverage_fraction=round(coverage, 4),
        repetitive_pattern_suspected=repetitive_suspected,
    )
