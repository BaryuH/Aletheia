"""Phát hiện copy-move bằng Block-DCT viết từ đầu (Fridrich et al., 2003 + kiểm chứng NCC).

Quy trình:
1. Trích các khối sáng 8x8 chồng lấp trên lưới bước nhảy stride=2.
2. Loại bỏ khối phẳng VÀ khối chuyển sắc mượt (trời/bokeh) bằng cả phương sai lẫn
   năng lượng đạo hàm bậc hai Laplacian (gradient tuyến tính có Laplacian == 0).
3. Tính 2D DCT trực chuẩn (C @ B @ C.T), giữ 16 hệ số tần số thấp theo thứ tự zigzag
   kèm giá trị RGB trung bình của mỗi khối.
4. Lượng tử hóa vector đặc trưng và sắp xếp từ điển trong O(N log N).
5. So sánh mỗi khối với W láng giềng kế tiếp sau sắp xếp và bỏ phiếu vector dịch chuyển
   chuẩn hóa (dy, dx) trong bảng Hough.
6. Kiểm chứng các đỉnh dịch chuyển mạnh nhất bằng RGB MAD + patch NCC với tinh chỉnh
   bước phụ {-1, 0, +1}^2, rồi định vị sắc nét bằng warped RGB+NCC dày đặc.
7. Giảm điểm nếu phát hiện mẫu lặp tự nhiên (nhiều vector dịch chuyển phủ diện tích rộng).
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
# Khoảng 8 MiB cho mỗi lô float64 các cửa sổ 8x8; xử lý tối thiểu trọn 1 hàng lưới để tiết kiệm RAM.
_BLOCKS_PER_BATCH = 16_384


def dct_matrix(n: int = BLOCK_SIZE) -> np.ndarray:
    """Tạo ma trận DCT-II trực chuẩn kích thước n x n: C[u, x] = a(u) * cos((2x + 1) * u * pi / (2n))."""
    u = np.arange(n, dtype=np.float64)[:, None]
    x = np.arange(n, dtype=np.float64)[None, :]
    scale = np.where(u == 0, np.sqrt(1.0 / n), np.sqrt(2.0 / n))
    return scale * np.cos((2.0 * x + 1.0) * u * np.pi / (2.0 * n))


def zigzag_indices(n: int = BLOCK_SIZE, k: int = NUM_COEFFS) -> tuple[np.ndarray, np.ndarray]:
    """Trả về k tọa độ (hàng, cột) đầu tiên theo thứ tự quét zigzag JPEG (tần số thấp -> cao)."""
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
    """Trích 16 hệ số DCT 8x8 tần số thấp, bản lượng tử hóa và RGB trung bình cho các khối có kết cấu."""
    smooth_luma = gaussian_blur(luma, sigma=0.7)
    windows = sliding_window_view(smooth_luma, (BLOCK_SIZE, BLOCK_SIZE))[::stride, ::stride]
    gh, gw = windows.shape[:2]
    half = BLOCK_SIZE // 2
    ys_c = slice(half, half + gh * stride, stride)
    xs_c = slice(half, half + gw * stride, stride)
    lap_grid = lap_e[ys_c, xs_c]

    # Đếm trước số khối đạt ngưỡng theo từng dải hàng để chỉ cấp phát bộ nhớ một lần.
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
    quantized = np.empty((n, NUM_COEFFS), dtype=np.int32, order="F")  # Bố trí cột liên tiếp cho lexsort.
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
    """Tính Zero-mean NCC cho từng cặp mảng mẫu RGB (4, 4, 3) để kiểm chứng tương đồng cục bộ."""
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
    """So sánh các khối láng giềng sau lexsort theo từng lô và tích lũy phiếu bầu Hough cho vector dịch chuyển."""
    gh, gw = grid
    # Bin ngang có dấu nằm trong [-gw//2, gw//2] (vì dy chuẩn hóa luôn không âm).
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
    """Lấy mẫu tối đa ~4000 cặp tọa độ (pa, pb) chuẩn hóa thuộc một bin dịch chuyển thắng cuộc."""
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
    """Phát hiện vùng copy-move tịnh tiến bằng sắp xếp Block-DCT 8x8, bỏ phiếu Hough và kiểm chứng NCC."""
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

    # Kiểm chứng tối đa 12 đỉnh dịch chuyển mạnh nhất bằng RGB MAD và zero-mean NCC với bước phụ {-1, 0, +1}^2.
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

        # Chọn độ lệch bước phụ (dy_sub, dx_sub) duy nhất cho số cặp đạt ngưỡng lớn nhất.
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

    # Kiểm chứng dày đặc bằng warped RGB+NCC trên top 3 vector dịch chuyển để tạo mặt nạ sắc nét
    # và loại bỏ các cặp trùng ngẫu nhiên trên nền mượt.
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
