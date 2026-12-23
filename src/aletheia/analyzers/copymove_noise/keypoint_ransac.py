"""Phát hiện copy-move bằng điểm đặc trưng (SIFT tự cài) + g2NN + Similarity/Affine RANSAC.

Cài đặt hoàn toàn bằng NumPy theo Lowe (2004) + Amerini et al. (2011) + RootSIFT (Arandjelovic 2012):
1. Xây dựng kim tự tháp Gaussian và Difference-of-Gaussians (DoG) để bất biến tỉ lệ.
2. Tìm cực trị 3x3x3 trong không gian tỉ lệ + lọc tương phản + loại điểm trên cạnh bằng Hessian 2x2 +
   chia lưới không gian 8x8 (tránh nền lá/chi tiết dày chiếm hết suất điểm của vật thể ít tương phản).
3. Gán hướng chính và hướng phụ (>= 0.8 * đỉnh) theo biểu đồ gradient để bất biến xoay.
4. Tính mô tả SIFT 4x4x8 = 128 chiều theo hướng xoay, cắt ngưỡng 0.2 và chuẩn hóa RootSIFT (căn bậc hai L1).
5. Tự ghép cặp điểm bằng g2NN (Generalized 2-Nearest-Neighbor) có loại trừ lân cận không gian.
6. Chạy Similarity RANSAC lặp (2 cặp điểm: tịnh tiến, xoay, co giãn, lật gương) rồi tinh chỉnh bằng
   Affine 6-DOF bình phương tối thiểu trên tập inlier.
7. Kiểm chứng dày đặc bằng warped zero-mean NCC + RGB MAD + Laplacian neo tại các inlier RANSAC
   để loại cặp trùng ngẫu nhiên trên nền và tạo mặt nạ sắc nét.
"""

from math import atan2, degrees, hypot

import numpy as np

from .common import (
    Evidence,
    gaussian_blur,
    laplacian_energy,
    squash,
    to_luma,
    verify_affine_pair_ncc,
)


def build_dog_pyramid(
    luma_unit: np.ndarray,
    *,
    num_octaves: int = 4,
    scales_per_octave: int = 3,
    sigma0: float = 1.6,
) -> tuple[list[list[np.ndarray]], list[list[np.ndarray]]]:
    """Xây dựng kim tự tháp Gaussian và hiệu DoG đa tầng tỉ lệ; đầu vào luma_unit là float64 trong [0, 1]."""
    k = 2.0 ** (1.0 / scales_per_octave)
    sigmas = [sigma0 * (k ** i) for i in range(scales_per_octave + 3)]
    deltas = [0.0] + [float(np.sqrt(max(sigmas[i] ** 2 - sigmas[i - 1] ** 2, 1e-6)))
                      for i in range(1, len(sigmas))]

    base = gaussian_blur(luma_unit, sigma0)
    gauss_pyr: list[list[np.ndarray]] = []
    dog_pyr: list[list[np.ndarray]] = []

    for _ in range(num_octaves):
        if min(base.shape) < 24:
            break
        octave_g = [base]
        for d_sig in deltas[1:]:
            octave_g.append(gaussian_blur(octave_g[-1], d_sig))
        octave_d = [octave_g[i + 1] - octave_g[i] for i in range(len(octave_g) - 1)]
        gauss_pyr.append(octave_g)
        dog_pyr.append(octave_d)
        base = octave_g[scales_per_octave][::2, ::2]
    return gauss_pyr, dog_pyr


def detect_keypoints(
    dog_pyr: list[list[np.ndarray]],
    img_shape: tuple[int, int],
    *,
    scales_per_octave: int = 3,
    sigma0: float = 1.6,
    contrast_thresh: float = 0.010,
    edge_ratio: float = 10.0,
    grid_cells: int = 8,
    per_cell_cap: int = 30,
    max_keypoints: int = 1600,
) -> list[tuple[int, int, int, int, float, float]]:
    """Tìm cực trị DoG trong lân cận 3x3x3, loại điểm cạnh bằng Hessian 2x2 và phân bổ đều theo lưới 8x8."""
    k = 2.0 ** (1.0 / scales_per_octave)
    edge_limit = ((edge_ratio + 1.0) ** 2) / edge_ratio
    h_img, w_img = img_shape
    buckets: dict[tuple[int, int], list[tuple[float, int, int, int, int, float]]] = {}

    for oct_idx, octave_d in enumerate(dog_pyr):
        scale_mult = 1 << oct_idx
        for s in range(1, scales_per_octave + 1):
            prev_l, curr_l, next_l = octave_d[s - 1], octave_d[s], octave_d[s + 1]
            center = curr_l[1:-1, 1:-1]
            strong = np.abs(center) >= contrast_thresh
            if not np.any(strong):
                continue

            is_max = strong.copy()
            is_min = strong.copy()
            for layer in (prev_l, curr_l, next_l):
                for dy in (-1, 0, 1):
                    ys = slice(1 + dy, curr_l.shape[0] - 1 + dy)
                    for dx in (-1, 0, 1):
                        if layer is curr_l and dy == 0 and dx == 0:
                            continue
                        xs = slice(1 + dx, curr_l.shape[1] - 1 + dx)
                        nb = layer[ys, xs]
                        is_max &= center > nb
                        is_min &= center < nb

            extrema = is_max | is_min
            if not np.any(extrema):
                continue

            # Loại điểm nằm dọc cạnh phẳng bằng tỉ lệ vết/định thức ma trận Hessian 2x2 (Lowe 2004).
            dxx = curr_l[1:-1, 2:] + curr_l[1:-1, :-2] - 2.0 * center
            dyy = curr_l[2:, 1:-1] + curr_l[:-2, 1:-1] - 2.0 * center
            dxy = 0.25 * (curr_l[2:, 2:] - curr_l[2:, :-2] - curr_l[:-2, 2:] + curr_l[:-2, :-2])
            tr = dxx + dyy
            det = dxx * dyy - dxy * dxy
            corner = extrema & (det > 1e-12) & ((tr * tr) < edge_limit * det)

            ys, xs = np.nonzero(corner)
            sigma_oct = sigma0 * (k ** s)
            margin = max(4, int(round(3.0 * sigma_oct)))
            h_o, w_o = curr_l.shape
            for py, px in zip((ys + 1).tolist(), (xs + 1).tolist()):
                if margin <= py < h_o - margin and margin <= px < w_o - margin:
                    by = min(grid_cells - 1, int((py * scale_mult) * grid_cells / max(h_img, 1)))
                    bx = min(grid_cells - 1, int((px * scale_mult) * grid_cells / max(w_img, 1)))
                    buckets.setdefault((by, bx), []).append(
                        (float(abs(curr_l[py, px])), oct_idx, s, py, px, sigma_oct)
                    )

    # Phân bổ không gian giữ tối đa per_cell_cap điểm mạnh nhất mỗi ô 8x8 để vùng nhiều kết cấu
    # không chiếm hết suất điểm của vật thể copy-move có độ tương phản vừa phải.
    balanced: list[tuple[float, int, int, int, int, float]] = []
    for cell_items in buckets.values():
        cell_items.sort(key=lambda item: item[0], reverse=True)
        balanced.extend(cell_items[:per_cell_cap])
    balanced.sort(key=lambda item: item[0], reverse=True)
    return [(o, s, y, x, sig, resp) for resp, o, s, y, x, sig in balanced[:max_keypoints]]


def _precompute_gradients(gauss_pyr: list[list[np.ndarray]]) -> list[list[tuple[np.ndarray, np.ndarray]]]:
    """Tính trước độ lớn và góc gradient bằng sai phân trung tâm cho mọi tầng trong kim tự tháp Gaussian."""
    grads: list[list[tuple[np.ndarray, np.ndarray]]] = []
    for octave in gauss_pyr:
        oct_g: list[tuple[np.ndarray, np.ndarray]] = []
        for img in octave:
            gy = np.zeros_like(img)
            gx = np.zeros_like(img)
            gy[1:-1, :] = 0.5 * (img[2:, :] - img[:-2, :])
            gx[:, 1:-1] = 0.5 * (img[:, 2:] - img[:, :-2])
            oct_g.append((np.hypot(gx, gy), np.arctan2(gy, gx)))
        grads.append(oct_g)
    return grads


def compute_sift_features(
    gauss_pyr: list[list[np.ndarray]],
    raw_keypoints: list[tuple[int, int, int, int, float, float]],
    *,
    max_total_descriptors: int = 1800,
) -> tuple[np.ndarray, np.ndarray]:
    """Gán hướng chủ đạo (và hướng phụ >= 0.8*đỉnh) rồi trích vector mô tả RootSIFT 128 chiều bất biến xoay."""
    if not raw_keypoints:
        return np.empty((0, 4), dtype=np.float64), np.empty((0, 128), dtype=np.float32)

    grads = _precompute_gradients(gauss_pyr)
    sample_axis = np.arange(-7.5, 8.0, 1.0, dtype=np.float64)
    su, sv = np.meshgrid(sample_axis, sample_axis, indexing="ij")
    gauss_w = np.exp(-(su * su + sv * sv) / (2.0 * (8.0 ** 2))).ravel()
    cell_r = np.clip(((su + 8.0) // 4.0).astype(np.intp), 0, 3).ravel()
    cell_c = np.clip(((sv + 8.0) // 4.0).astype(np.intp), 0, 3).ravel()
    cell_base = (cell_r * 4 + cell_c) * 8

    kp_rows: list[tuple[float, float, float, float]] = []
    desc_rows: list[np.ndarray] = []

    for oct_idx, s, py, px, sigma_oct, _ in raw_keypoints:
        if len(desc_rows) >= max_total_descriptors:
            break
        mag_img, ang_img = grads[oct_idx][s]
        h_o, w_o = mag_img.shape

        # 1. Biểu đồ hướng 36 bin (làm mượt vòng tròn) kèm hướng phụ đạt >= 80% đỉnh chính.
        o_rad = max(3, int(round(3.0 * 1.5 * sigma_oct)))
        y0, y1 = max(0, py - o_rad), min(h_o, py + o_rad + 1)
        x0, x1 = max(0, px - o_rad), min(w_o, px + o_rad + 1)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        dy, dx = yy - py, xx - px
        w_orient = np.exp(-(dy * dy + dx * dx) / (2.0 * (1.5 * sigma_oct) ** 2))
        weights = mag_img[y0:y1, x0:x1] * w_orient
        bins = (np.floor(((ang_img[y0:y1, x0:x1] + np.pi) / (2.0 * np.pi)) * 36.0).astype(np.intp)) % 36
        hist = np.bincount(bins.ravel(), weights=weights.ravel(), minlength=36)
        hist = 0.25 * np.roll(hist, 1) + 0.5 * hist + 0.25 * np.roll(hist, -1)
        peak_val = float(hist.max())
        if peak_val <= 1e-12:
            continue

        peak_bin = int(np.argmax(hist))
        orient_bins = [peak_bin]
        # Theo Lowe (2004): sinh thêm 1 hướng phụ nếu có cực đại tách biệt đạt >= 80% giá trị đỉnh.
        sec_thresh = 0.80 * peak_val
        for b in range(36):
            circ_dist = min((b - peak_bin) % 36, (peak_bin - b) % 36)
            if circ_dist >= 3 and hist[b] >= sec_thresh and hist[b] > hist[(b - 1) % 36] and hist[b] > hist[(b + 1) % 36]:
                orient_bins.append(b)
                break

        scale_factor = float(1 << oct_idx)
        step = 0.75 * sigma_oct

        for obin in orient_bins:
            left, mid, right = hist[(obin - 1) % 36], hist[obin], hist[(obin + 1) % 36]
            denom = left - 2.0 * mid + right
            delta = 0.5 * (left - right) / denom if abs(denom) > 1e-12 else 0.0
            theta = ((obin + delta + 0.5) / 36.0) * 2.0 * np.pi - np.pi

            cos_t, sin_t = float(np.cos(theta)), float(np.sin(theta))
            rot_y = py + step * (sin_t * sv + cos_t * su)
            rot_x = px + step * (cos_t * sv - sin_t * su)
            if rot_y.min() < 1 or rot_y.max() >= h_o - 2 or rot_x.min() < 1 or rot_x.max() >= w_o - 2:
                continue

            ry0 = np.floor(rot_y).astype(np.intp)
            rx0 = np.floor(rot_x).astype(np.intp)
            wy = rot_y - ry0
            wx = rot_x - rx0

            sample_mag = (
                mag_img[ry0, rx0] * (1.0 - wy) * (1.0 - wx)
                + mag_img[ry0, rx0 + 1] * (1.0 - wy) * wx
                + mag_img[ry0 + 1, rx0] * wy * (1.0 - wx)
                + mag_img[ry0 + 1, rx0 + 1] * wy * wx
            ).ravel()
            sample_ang = ang_img[np.rint(rot_y).astype(np.intp), np.rint(rot_x).astype(np.intp)].ravel()
            rel_ang = (sample_ang - theta) % (2.0 * np.pi)
            ang_pos = rel_ang * (8.0 / (2.0 * np.pi))
            bin0 = np.floor(ang_pos).astype(np.intp) % 8
            frac = ang_pos - np.floor(ang_pos)
            bin1 = (bin0 + 1) % 8

            w_sample = sample_mag * gauss_w
            desc = np.zeros(128, dtype=np.float64)
            np.add.at(desc, cell_base + bin0, w_sample * (1.0 - frac))
            np.add.at(desc, cell_base + bin1, w_sample * frac)

            norm = float(np.linalg.norm(desc))
            if norm <= 1e-12:
                continue
            desc = np.minimum(desc / norm, 0.2)
            norm2 = float(np.linalg.norm(desc))
            if norm2 <= 1e-12:
                continue
            desc /= norm2
            desc = np.sqrt(desc / (desc.sum() + 1e-12))

            kp_rows.append((px * scale_factor, py * scale_factor, sigma_oct * scale_factor, theta))
            desc_rows.append(desc.astype(np.float32))

    if not desc_rows:
        return np.empty((0, 4), dtype=np.float64), np.empty((0, 128), dtype=np.float32)
    return np.asarray(kp_rows, dtype=np.float64), np.vstack(desc_rows)


def match_g2nn(
    keypoints: np.ndarray,
    descriptors: np.ndarray,
    *,
    ratio_thresh: float = 0.62,
    max_desc_dist: float = 0.72,
    min_spatial_px: float = 20.0,
    max_copies: int = 5,
) -> tuple[np.ndarray, np.ndarray]:
    """Tự ghép cặp điểm đặc trưng theo thuật toán g2NN (Amerini et al., 2011) hỗ trợ nhiều bản sao."""
    n = descriptors.shape[0]
    if n < 6:
        return np.empty((0, 2), dtype=np.float64), np.empty((0, 2), dtype=np.float64)

    sim = descriptors.astype(np.float64) @ descriptors.astype(np.float64).T
    dist = np.sqrt(np.maximum(2.0 - 2.0 * sim, 0.0))

    coords = keypoints[:, :2]
    dx = coords[:, 0:1] - coords[:, 0:1].T
    dy = coords[:, 1:2] - coords[:, 1:2].T
    too_close = (dx * dx + dy * dy) < (min_spatial_px * min_spatial_px)
    dist[too_close] = np.inf

    k_check = min(max_copies + 1, n - 1)
    if k_check < 2:
        return np.empty((0, 2), dtype=np.float64), np.empty((0, 2), dtype=np.float64)

    part_idx = np.argpartition(dist, k_check - 1, axis=1)[:, :k_check]
    part_dist = np.take_along_axis(dist, part_idx, axis=1)
    local_order = np.argsort(part_dist, axis=1)
    sorted_idx = np.take_along_axis(part_idx, local_order, axis=1)
    sorted_dist = np.take_along_axis(part_dist, local_order, axis=1)

    pairs_seen: set[tuple[int, int]] = set()
    src_list: list[np.ndarray] = []
    dst_list: list[np.ndarray] = []
    for i in range(n):
        row_d = sorted_dist[i]
        if not np.isfinite(row_d[1]) or row_d[0] > max_desc_dist:
            continue
        accepted_k = 0
        for k in range(1, k_check):
            if not np.isfinite(row_d[k]):
                break
            if row_d[k - 1] <= max_desc_dist and row_d[k - 1] < ratio_thresh * row_d[k]:
                accepted_k = k
                break
        for m in range(accepted_k):
            j = int(sorted_idx[i, m])
            if (i, j) not in pairs_seen:
                pairs_seen.add((i, j))
                src_list.append(coords[i])
                dst_list.append(coords[j])
            if (j, i) not in pairs_seen:
                pairs_seen.add((j, i))
                src_list.append(coords[j])
                dst_list.append(coords[i])

    if not src_list:
        return np.empty((0, 2), dtype=np.float64), np.empty((0, 2), dtype=np.float64)
    return np.asarray(src_list, dtype=np.float64), np.asarray(dst_list, dtype=np.float64)


def _fit_similarity(p1: np.ndarray, p2: np.ndarray, q1: np.ndarray, q2: np.ndarray, reflect: bool = False) -> np.ndarray | None:
    """Tính nghiệm đóng phép biến đổi đồng dạng 4-DOF (hoặc có lật gương) từ 2 cặp điểm tương ứng."""
    dp = p2 - p1
    dq = q2 - q1
    len_p = hypot(dp[0], dp[1])
    len_q = hypot(dq[0], dq[1])
    if len_p < 8.0 or len_q < 8.0:
        return None
    scale = len_q / len_p
    if not (0.35 <= scale <= 2.8):
        return None
    dp_c = complex(dp[0], -dp[1]) if reflect else complex(dp[0], dp[1])
    z = complex(dq[0], dq[1]) / dp_c
    a, b = z.real, z.imag
    mat = np.array([[a, b], [b, -a]], dtype=np.float64) if reflect else np.array([[a, -b], [b, a]], dtype=np.float64)
    t = q1 - mat @ p1
    return np.column_stack((mat, t))


def _fit_affine_ols(src: np.ndarray, dst: np.ndarray) -> np.ndarray | None:
    """Ước lượng bình phương tối thiểu (OLS) phép biến đổi affine 6-DOF ánh xạ src [N, 2] -> dst [N, 2]."""
    if src.shape[0] < 3:
        return None
    design = np.column_stack((src, np.ones(src.shape[0], dtype=np.float64)))
    params, _, rank, _ = np.linalg.lstsq(design, dst, rcond=None)
    if rank < 3:
        return None
    return params.T


def _apply_affine(T: np.ndarray, pts: np.ndarray) -> np.ndarray:
    """Áp dụng ma trận affine 2x3 lên tập điểm tọa độ pts [N, 2]."""
    return pts @ T[:, :2].T + T[:, 2]


def _transform_valid(T: np.ndarray, src_in: np.ndarray, dst_in: np.ndarray, min_spatial_px: float) -> bool:
    """Kiểm tra tính hợp lệ hình học: loại phép biến đổi suy biến, cộng tuyến, phóng đại cực đoan hoặc dịch chuyển quá nhỏ."""
    det = float(np.linalg.det(T[:, :2]))
    if not (0.12 <= abs(det) <= 8.0):
        return False
    if src_in.shape[0] >= 3:
        centered = src_in - src_in.mean(axis=0)
        svals = np.linalg.svd(centered, compute_uv=False)
        if svals[0] < 8.0 or (svals[1] / (svals[0] + 1e-9)) < 0.04:
            return False
    if float(np.median(np.hypot(*(dst_in - src_in).T))) < min_spatial_px:
        return False
    return True


def ransac_verify(
    pts_src: np.ndarray,
    pts_dst: np.ndarray,
    *,
    inlier_thresh: float = 4.0,
    min_inliers: int = 4,
    min_spatial_px: float = 20.0,
    iterations: int = 1000,
    max_models: int = 3,
    seed: int = 0,
) -> list[dict]:
    """Chạy Similarity RANSAC lặp và tinh chỉnh Affine OLS để tìm nhiều mô hình biến đổi copy-move."""
    rng = np.random.default_rng(seed)
    remaining = np.ones(pts_src.shape[0], dtype=bool)
    models: list[dict] = []

    for _ in range(max_models):
        idx_pool = np.flatnonzero(remaining)
        if idx_pool.size < min_inliers:
            break
        src_pool = pts_src[idx_pool]
        dst_pool = pts_dst[idx_pool]
        n_pool = idx_pool.size

        best_inliers = np.zeros(n_pool, dtype=bool)
        best_count = 0
        best_T: np.ndarray | None = None

        n_iters = min(iterations, max(80, n_pool * (n_pool - 1)))
        for it in range(n_iters):
            i1, i2 = rng.choice(n_pool, size=2, replace=False)
            reflect = (it % 5) == 0
            T = _fit_similarity(src_pool[i1], src_pool[i2], dst_pool[i1], dst_pool[i2], reflect=reflect)
            if T is None:
                continue
            pred = _apply_affine(T, src_pool)
            err = np.hypot(pred[:, 0] - dst_pool[:, 0], pred[:, 1] - dst_pool[:, 1])
            inliers = err <= inlier_thresh
            count = int(inliers.sum())
            if count > best_count:
                best_count = count
                best_inliers = inliers
                best_T = T

        if best_T is None or best_count < min_inliers:
            break

        refined = _fit_affine_ols(src_pool[best_inliers], dst_pool[best_inliers])
        T_final = refined if refined is not None else best_T
        pred = _apply_affine(T_final, src_pool)
        err = np.hypot(pred[:, 0] - dst_pool[:, 0], pred[:, 1] - dst_pool[:, 1])
        final_inliers = err <= inlier_thresh
        if int(final_inliers.sum()) < min_inliers:
            break

        src_in = src_pool[final_inliers]
        dst_in = dst_pool[final_inliers]
        if not _transform_valid(T_final, src_in, dst_in, min_spatial_px):
            remaining[idx_pool[final_inliers]] = False
            continue

        det = float(np.linalg.det(T_final[:, :2]))
        scale = float(np.sqrt(abs(det)))
        angle_deg = float(degrees(atan2(T_final[1, 0], T_final[0, 0])))
        models.append({
            "transform": T_final,
            "src": src_in,
            "dst": dst_in,
            "inliers": int(final_inliers.sum()),
            "scale": round(scale, 3),
            "angle_deg": round(angle_deg, 1),
            "reflected": det < 0,
            "translation": [round(float(T_final[0, 2]), 1), round(float(T_final[1, 2]), 1)],
        })

        used_src = set(map(tuple, np.rint(src_in).astype(int).tolist()))
        used_dst = set(map(tuple, np.rint(dst_in).astype(int).tolist()))
        for global_i in idx_pool.tolist():
            ps = tuple(np.rint(pts_src[global_i]).astype(int).tolist())
            pd = tuple(np.rint(pts_dst[global_i]).astype(int).tolist())
            if (ps in used_src and pd in used_dst) or (ps in used_dst and pd in used_src):
                remaining[global_i] = False

    return models


def keypoint_ransac_detect(
    rgb: np.ndarray,
    *,
    contrast_thresh: float = 0.010,
    ratio_thresh: float = 0.62,
    min_spatial_px: float = 20.0,
    inlier_thresh: float = 4.0,
    min_inliers: int = 4,
    min_ncc_pixels: int = 140,
    seed: int = 0,
) -> Evidence:
    """Phát hiện copy-move tịnh tiến, xoay hoặc co giãn bằng SIFT tự cài + g2NN + RANSAC + warped RGB NCC."""
    h, w = rgb.shape[:2]
    if min(h, w) < 64:
        return Evidence(score=None, heatmap=None, status="too_small")

    luma = to_luma(rgb)
    rgb_f64 = rgb.astype(np.float64, copy=False)
    lap_e = laplacian_energy(luma, radius=3)

    gauss_pyr, dog_pyr = build_dog_pyramid(luma / 255.0)
    raw_kps = detect_keypoints(dog_pyr, (h, w), contrast_thresh=contrast_thresh)
    keypoints, descriptors = compute_sift_features(gauss_pyr, raw_kps)
    pts_src, pts_dst = match_g2nn(
        keypoints, descriptors, ratio_thresh=ratio_thresh, min_spatial_px=min_spatial_px,
    )
    models = ransac_verify(
        pts_src, pts_dst,
        inlier_thresh=inlier_thresh,
        min_inliers=min_inliers,
        min_spatial_px=min_spatial_px,
        seed=seed,
    )

    if not models:
        return Evidence(
            score=0.0,
            heatmap=np.zeros((h, w), dtype=np.float32),
            keypoints=int(keypoints.shape[0]),
            g2nn_matches=int(pts_src.shape[0] // 2),
            verified_models=0,
            total_inliers=0,
            transforms=[],
            repetitive_pattern_suspected=False,
        )

    heatmap = np.zeros((h, w), dtype=np.float64)
    verified_models: list[dict] = []
    ncc_pixels = 0
    for model in models:
        hmap_m, conf_px = verify_affine_pair_ncc(
            luma, rgb_f64, lap_e, model["transform"], model["src"], model["dst"],
            ncc_thresh=0.80, max_rgb_mad=12.0, min_var=25.0, min_lap=1.8,
            min_comp_area=48, seed_radius=12,
        )
        if conf_px >= min_ncc_pixels:
            heatmap = np.maximum(heatmap, hmap_m)
            ncc_pixels += conf_px
            verified_models.append(model)

    if not verified_models:
        return Evidence(
            score=0.0,
            heatmap=np.zeros((h, w), dtype=np.float32),
            keypoints=int(keypoints.shape[0]),
            g2nn_matches=int(pts_src.shape[0] // 2),
            verified_models=0,
            total_inliers=0,
            ncc_verified_fraction=0.0,
            transforms=[],
            repetitive_pattern_suspected=False,
        )

    heatmap = gaussian_blur(heatmap, sigma=1.5)
    peak = float(heatmap.max())
    if peak > 0:
        heatmap = np.clip(heatmap / peak, 0.0, 1.0)

    ncc_fraction = float(ncc_pixels) / float(h * w)
    total_inliers = sum(m["inliers"] for m in verified_models)
    coverage = float((heatmap > 0.15).mean())
    repetitive_suspected = coverage > 0.55

    inlier_strength = max(0.0, float(total_inliers - min_inliers + 1)) / float(max(min_inliers, 1))
    area_strength = float(ncc_pixels) / 600.0
    score = float(squash(0.5 * inlier_strength + 0.5 * area_strength, half=1.5))
    if repetitive_suspected:
        score *= 0.25
        heatmap *= 0.25

    summary_transforms = [
        {k: m[k] for k in ("inliers", "scale", "angle_deg", "reflected", "translation")}
        for m in verified_models
    ]
    return Evidence(
        score=score,
        heatmap=heatmap.astype(np.float32),
        keypoints=int(keypoints.shape[0]),
        g2nn_matches=int(pts_src.shape[0] // 2),
        verified_models=len(verified_models),
        total_inliers=int(total_inliers),
        ncc_verified_fraction=round(ncc_fraction, 5),
        coverage_fraction=round(coverage, 4),
        transforms=summary_transforms,
        repetitive_pattern_suspected=repetitive_suspected,
    )
