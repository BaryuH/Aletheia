"""Phát hiện copy-move dày đặc bằng PatchMatch từ đầu (Barnes 2009 + Cozzolino 2015 + Warped NCC).

Quy trình:
1. Tính biên độ mô-men Zernike bất biến xoay |Z_{n,m}| (bậc <= 4) kết hợp trung bình màu
   (Cb, Cr) trên lưới bước nhảy stride=3.
2. Chạy PatchMatch lặp qua lại (quét xuôi/ngược) với cả bước lan truyền 4 hướng lân cận
   VÀ bộ dự đoán affine bậc 1 của Cozzolino (2*f(y-1) - f(y-2)), kèm tìm kiếm ngẫu nhiên thu hẹp dần.
3. Lọc trung vị 3x3 trên trường độ lệch, rồi chạy Dense Linear Fitting (DLF, cửa sổ 5x5) dạng đóng
   để tìm vùng biến đổi affine mượt có Jacobian không suy biến và năng lượng Laplacian đủ cao.
4. Khớp ma trận affine 6 bậc tự do (6-DOF) cho từng vùng ứng viên và kiểm chứng bằng warped
   zero-mean NCC + RGB MAD để loại báo nhầm và tạo mặt nạ sắc nét.
"""

from math import factorial

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from .common import (
    Evidence,
    box_mean,
    gaussian_blur,
    laplacian_energy,
    squash,
    to_ycbcr,
    verify_affine_pair_ncc,
)

PATCH_SIZE = 13
ZERNIKE_ORDERS = ((0, 0), (1, 1), (2, 0), (2, 2), (3, 1), (3, 3), (4, 0), (4, 2), (4, 4))


def zernike_basis(patch_size: int = PATCH_SIZE) -> tuple[np.ndarray, np.ndarray]:
    """Tính trước các hàm cơ sở phức Zernike V_{n,m}(rho, theta) trên đĩa đơn vị và mặt nạ hình tròn."""
    coords = np.linspace(-1.0, 1.0, patch_size)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    rho = np.hypot(xx, yy)
    theta = np.arctan2(yy, xx)
    disk = rho <= 1.0 + 1e-9

    basis_cols: list[np.ndarray] = []
    for n, m in ZERNIKE_ORDERS:
        radial = np.zeros_like(rho)
        for s in range((n - m) // 2 + 1):
            num = ((-1) ** s) * factorial(n - s)
            den = factorial(s) * factorial((n + m) // 2 - s) * factorial((n - m) // 2 - s)
            radial += (num / den) * (rho ** (n - 2 * s))
        v = np.where(disk, radial * np.exp(1j * m * theta), 0.0)
        norm = np.linalg.norm(v)
        if norm > 0:
            v /= norm
        basis_cols.append(v.ravel())

    return np.column_stack(basis_cols), disk


_ZERNIKE_BASIS, _DISK_MASK = zernike_basis(PATCH_SIZE)
_DISK_FLAT = _DISK_MASK.ravel()


def extract_zernike_grid(
    rgb: np.ndarray,
    stride: int = 3,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Trích lưới đặc trưng Zernike bất biến xoay + màu (Cb, Cr), phương sai, RGB trung bình, độ sáng và Laplacian."""
    y, cb, cr = to_ycbcr(rgb)
    y_smooth = gaussian_blur(y, sigma=0.8)
    y_win = sliding_window_view(y_smooth, (PATCH_SIZE, PATCH_SIZE))[::stride, ::stride]
    gh, gw = y_win.shape[:2]

    flat_y = y_win.reshape(-1, PATCH_SIZE * PATCH_SIZE)
    disk_y = flat_y[:, _DISK_FLAT]
    var_grid = disk_y.var(axis=1).reshape(gh, gw)

    moments = np.abs(flat_y @ _ZERNIKE_BASIS)
    moments[:, 0] *= 0.4

    half = PATCH_SIZE // 2
    ys_c = slice(half, half + gh * stride, stride)
    xs_c = slice(half, half + gw * stride, stride)
    cb_mean = box_mean(cb, half)[ys_c, xs_c].reshape(-1, 1)
    cr_mean = box_mean(cr, half)[ys_c, xs_c].reshape(-1, 1)
    chroma = np.hstack((cb_mean, cr_mean)) * 1.5

    rgb_f = rgb.astype(np.float64, copy=False)
    mr = box_mean(rgb_f[..., 0], half)[ys_c, xs_c]
    mg = box_mean(rgb_f[..., 1], half)[ys_c, xs_c]
    mb = box_mean(rgb_f[..., 2], half)[ys_c, xs_c]
    disk_rgb = np.stack((mr, mg, mb), axis=-1).astype(np.float32)

    lap_e = laplacian_energy(y, radius=3)
    lap_grid = lap_e[ys_c, xs_c]

    feats = np.hstack((moments, chroma)).reshape(gh, gw, -1).astype(np.float32)
    return feats, var_grid, disk_rgb, y, lap_e, lap_grid


def _update_candidates(
    nnf_y: np.ndarray,
    nnf_x: np.ndarray,
    best_dist: np.ndarray,
    cand_y: np.ndarray,
    cand_x: np.ndarray,
    feats: np.ndarray,
    yy: np.ndarray,
    xx: np.ndarray,
    min_dist_sq: float,
) -> None:
    """Đánh giá và cập nhật trực tiếp ứng viên láng giềng gần nhất (NNF) tốt hơn cho 1 lát cắt hoặc cả lưới."""
    gh, gw = feats.shape[:2]
    cy = np.clip(cand_y, 0, gh - 1)
    cx = np.clip(cand_x, 0, gw - 1)
    dy = cy - yy
    dx = cx - xx
    far = (dy * dy + dx * dx) >= min_dist_sq
    if not np.any(far):
        return
    diff = feats[yy, xx] - feats[cy, cx]
    dist = np.einsum("...i,...i->...", diff, diff)
    better = far & (dist < best_dist)
    if np.any(better):
        nnf_y[better] = cy[better]
        nnf_x[better] = cx[better]
        best_dist[better] = dist[better]


def run_patchmatch(
    feats: np.ndarray,
    *,
    min_dist_grid: float,
    iterations: int = 6,
    seed: int = 0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Chạy thuật toán PatchMatch xấp xỉ trường láng giềng gần nhất tự thân (nnf_y, nnf_x, best_dist)."""
    gh, gw = feats.shape[:2]
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:gh, 0:gw]
    min_dist_sq = min_dist_grid * min_dist_grid

    nnf_y = rng.integers(0, gh, size=(gh, gw), dtype=np.int32)
    nnf_x = rng.integers(0, gw, size=(gh, gw), dtype=np.int32)
    for _ in range(5):
        too_close = ((nnf_y - yy) ** 2 + (nnf_x - xx) ** 2) < min_dist_sq
        if not np.any(too_close):
            break
        n_bad = int(too_close.sum())
        nnf_y[too_close] = rng.integers(0, gh, size=n_bad, dtype=np.int32)
        nnf_x[too_close] = rng.integers(0, gw, size=n_bad, dtype=np.int32)

    diff0 = feats - feats[nnf_y, nnf_x]
    best_dist = np.einsum("ijk,ijk->ij", diff0, diff0)
    still_close = ((nnf_y - yy) ** 2 + (nnf_x - xx) ** 2) < min_dist_sq
    best_dist[still_close] = np.inf

    cols = np.arange(gw, dtype=np.int32)
    rows = np.arange(gh, dtype=np.int32)
    cardinals = ((1, 0), (-1, 0), (0, 1), (0, -1))

    for it in range(iterations):
        forward = (it % 2) == 0
        if forward:
            for y in range(1, gh):
                y_arr = np.full(gw, y, dtype=np.int32)
                for dy_step, dx_step in cardinals:
                    _update_candidates(
                        nnf_y[y], nnf_x[y], best_dist[y],
                        nnf_y[y - 1] + dy_step, nnf_x[y - 1] + dx_step,
                        feats, y_arr, cols, min_dist_sq,
                    )
                if y >= 2:
                    _update_candidates(
                        nnf_y[y], nnf_x[y], best_dist[y],
                        2 * nnf_y[y - 1] - nnf_y[y - 2],
                        2 * nnf_x[y - 1] - nnf_x[y - 2],
                        feats, y_arr, cols, min_dist_sq,
                    )
            for x in range(1, gw):
                x_arr = np.full(gh, x, dtype=np.int32)
                for dy_step, dx_step in cardinals:
                    _update_candidates(
                        nnf_y[:, x], nnf_x[:, x], best_dist[:, x],
                        nnf_y[:, x - 1] + dy_step, nnf_x[:, x - 1] + dx_step,
                        feats, rows, x_arr, min_dist_sq,
                    )
                if x >= 2:
                    _update_candidates(
                        nnf_y[:, x], nnf_x[:, x], best_dist[:, x],
                        2 * nnf_y[:, x - 1] - nnf_y[:, x - 2],
                        2 * nnf_x[:, x - 1] - nnf_x[:, x - 2],
                        feats, rows, x_arr, min_dist_sq,
                    )
        else:
            for y in range(gh - 2, -1, -1):
                y_arr = np.full(gw, y, dtype=np.int32)
                for dy_step, dx_step in cardinals:
                    _update_candidates(
                        nnf_y[y], nnf_x[y], best_dist[y],
                        nnf_y[y + 1] + dy_step, nnf_x[y + 1] + dx_step,
                        feats, y_arr, cols, min_dist_sq,
                    )
                if y <= gh - 3:
                    _update_candidates(
                        nnf_y[y], nnf_x[y], best_dist[y],
                        2 * nnf_y[y + 1] - nnf_y[y + 2],
                        2 * nnf_x[y + 1] - nnf_x[y + 2],
                        feats, y_arr, cols, min_dist_sq,
                    )
            for x in range(gw - 2, -1, -1):
                x_arr = np.full(gh, x, dtype=np.int32)
                for dy_step, dx_step in cardinals:
                    _update_candidates(
                        nnf_y[:, x], nnf_x[:, x], best_dist[:, x],
                        nnf_y[:, x + 1] + dy_step, nnf_x[:, x + 1] + dx_step,
                        feats, rows, x_arr, min_dist_sq,
                    )
                if x <= gw - 3:
                    _update_candidates(
                        nnf_y[:, x], nnf_x[:, x], best_dist[:, x],
                        2 * nnf_y[:, x + 1] - nnf_y[:, x + 2],
                        2 * nnf_x[:, x + 1] - nnf_x[:, x + 2],
                        feats, rows, x_arr, min_dist_sq,
                    )

        radius = max(gh, gw) // 2
        while radius >= 1:
            ry = rng.integers(-radius, radius + 1, size=(gh, gw), dtype=np.int32)
            rx = rng.integers(-radius, radius + 1, size=(gh, gw), dtype=np.int32)
            _update_candidates(
                nnf_y, nnf_x, best_dist,
                nnf_y + ry, nnf_x + rx,
                feats, yy, xx, min_dist_sq,
            )
            radius //= 2

    return nnf_y, nnf_x, best_dist


def _median_filter_offset(nnf_y: np.ndarray, nnf_x: np.ndarray, radius: int = 1) -> tuple[np.ndarray, np.ndarray]:
    """Lọc trung vị 3x3 trên trường vector dịch chuyển (ty - y, tx - x) để khử nhiễu nhảy cóc trước khi chạy DLF."""
    gh, gw = nnf_y.shape
    yy, xx = np.mgrid[0:gh, 0:gw]
    side = 2 * radius + 1
    off_y = (nnf_y - yy).astype(np.float64)
    off_x = (nnf_x - xx).astype(np.float64)
    med_oy = np.median(sliding_window_view(np.pad(off_y, radius, mode="edge"), (side, side)), axis=(2, 3))
    med_ox = np.median(sliding_window_view(np.pad(off_x, radius, mode="edge"), (side, side)), axis=(2, 3))
    return yy + med_oy, xx + med_ox


def dense_linear_fitting(
    nnf_y: np.ndarray,
    nnf_x: np.ndarray,
    radius: int = 2,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Khớp tuyến tính dày đặc (DLF) nghiệm đóng trên cửa sổ (2r+1)x(2r+1) sau khi lọc trung vị NNF.

    Trả về (sai_số_bình_phương_trung_bình, định_thức_Jacobian, smooth_nnf_y, smooth_nnf_x).
    """
    smooth_y, smooth_x = _median_filter_offset(nnf_y, nnf_x, radius=1)
    side = 2 * radius + 1
    axis = np.arange(-radius, radius + 1, dtype=np.float64)
    dy_grid, dx_grid = np.meshgrid(axis, axis, indexing="ij")
    denom = float((dx_grid ** 2).sum())

    def _fit_one(field: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Khớp mặt phẳng tuyến tính cục bộ cho một thành phần tọa độ (y hoặc x) và trả về (MSE, đạo_hàm_y, đạo_hàm_x)."""
        padded = np.pad(field.astype(np.float64), radius, mode="edge")
        win = sliding_window_view(padded, (side, side))
        a0 = win.mean(axis=(2, 3))
        ay = np.einsum("ijab,ab->ij", win, dy_grid) / denom
        ax = np.einsum("ijab,ab->ij", win, dx_grid) / denom
        pred = a0[:, :, None, None] + ay[:, :, None, None] * dy_grid + ax[:, :, None, None] * dx_grid
        mse = ((win - pred) ** 2).mean(axis=(2, 3))
        return mse, ay, ax

    mse_y, ay, ax = _fit_one(smooth_y)
    mse_x, by, bx = _fit_one(smooth_x)
    det_j = ay * bx - ax * by
    return mse_y + mse_x, det_j, smooth_y, smooth_x


def _extract_components(mask: np.ndarray, min_area: int) -> list[list[tuple[int, int]]]:
    """Tách các thành phần liên thông 8 hướng có diện tích >= min_area, sắp xếp giảm dần theo kích thước."""
    if not mask.any():
        return []
    h, w = mask.shape
    visited = np.zeros((h, w), dtype=bool)
    comps: list[list[tuple[int, int]]] = []
    ys, xs = np.nonzero(mask)
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if visited[sy, sx]:
            continue
        stack = [(sy, sx)]
        visited[sy, sx] = True
        comp: list[tuple[int, int]] = []
        while stack:
            cy, cx = stack.pop()
            comp.append((cy, cx))
            for ny in range(max(0, cy - 1), min(h, cy + 2)):
                for nx in range(max(0, cx - 1), min(w, cx + 2)):
                    if mask[ny, nx] and not visited[ny, nx]:
                        visited[ny, nx] = True
                        stack.append((ny, nx))
        if len(comp) >= min_area:
            comps.append(comp)
    comps.sort(key=len, reverse=True)
    return comps


def _refine_affine_translation(T: np.ndarray, src_xy: np.ndarray, rgb_f64: np.ndarray) -> np.ndarray:
    """Tinh chỉnh thành phần tịnh tiến của ma trận affine về độ chính xác từng pixel bằng cực tiểu hóa RGB MAD trong [-2..2]^2."""
    h, w = rgb_f64.shape[:2]
    sx = np.clip(np.rint(src_xy[:, 0]), 0, w - 1).astype(np.intp)
    sy = np.clip(np.rint(src_xy[:, 1]), 0, h - 1).astype(np.intp)
    src_vals = rgb_f64[sy, sx]
    base_x = src_xy[:, 0] * T[0, 0] + src_xy[:, 1] * T[0, 1] + T[0, 2]
    base_y = src_xy[:, 0] * T[1, 0] + src_xy[:, 1] * T[1, 1] + T[1, 2]

    best_mad = float("inf")
    best_shift = (0.0, 0.0)
    for dy in (-2.0, -1.0, 0.0, 1.0, 2.0):
        ty = np.clip(np.rint(base_y + dy), 0, h - 1).astype(np.intp)
        for dx in (-2.0, -1.0, 0.0, 1.0, 2.0):
            tx = np.clip(np.rint(base_x + dx), 0, w - 1).astype(np.intp)
            mad = float(np.abs(src_vals - rgb_f64[ty, tx]).mean())
            if mad < best_mad:
                best_mad = mad
                best_shift = (dx, dy)
    out = T.copy()
    out[0, 2] += best_shift[0]
    out[1, 2] += best_shift[1]
    return out


def _fit_component_affine(src_xy: np.ndarray, dst_xy: np.ndarray) -> np.ndarray | None:
    """Ước lượng bình phương tối thiểu (OLS) ma trận affine 6 bậc tự do ánh xạ src_xy -> dst_xy cho một vùng DLF."""
    if src_xy.shape[0] < 4:
        return None
    design = np.column_stack((src_xy, np.ones(src_xy.shape[0], dtype=np.float64)))
    params, _, rank, _ = np.linalg.lstsq(design, dst_xy, rcond=None)
    if rank < 3:
        return None
    T = params.T
    det = abs(float(np.linalg.det(T[:, :2])))
    if not (0.25 <= det <= 4.0):
        return None
    return T


def patchmatch_detect(
    rgb: np.ndarray,
    *,
    stride: int = 3,
    iterations: int = 6,
    min_spatial_px: float = 20.0,
    min_variance: float = 35.0,
    min_lap: float = 2.0,
    dlf_radius: int = 2,
    max_dlf_err: float = 1.8,
    max_rel_feat_err: float = 0.14,
    max_rgb_diff: float = 9.0,
    min_area_cells: int = 9,
    seed: int = 0,
) -> Evidence:
    """Phát hiện vùng copy-move tịnh tiến hoặc xoay bằng Zernike PatchMatch + DLF + Warped NCC."""
    h, w = rgb.shape[:2]
    if min(h, w) < PATCH_SIZE * 4:
        return Evidence(score=None, heatmap=None, status="too_small")

    feats, var_grid, disk_rgb, luma, lap_e, lap_grid = extract_zernike_grid(rgb, stride=stride)
    gh, gw = feats.shape[:2]
    if min(gh, gw) < 2 * dlf_radius + 3:
        return Evidence(score=None, heatmap=None, status="too_small")

    min_dist_grid = min_spatial_px / stride
    nnf_y, nnf_x, best_dist = run_patchmatch(
        feats, min_dist_grid=min_dist_grid, iterations=iterations, seed=seed,
    )
    dlf_err, det_j, smooth_y, smooth_x = dense_linear_fitting(nnf_y, nnf_x, radius=dlf_radius)

    feat_norm = np.linalg.norm(feats, axis=2)
    rel_err = np.sqrt(np.maximum(best_dist, 0.0)) / (feat_norm + 20.0)
    rgb_diff = np.abs(disk_rgb - disk_rgb[nnf_y, nnf_x]).max(axis=2)
    std_grid = np.sqrt(np.maximum(var_grid, 0.0))
    std_diff = np.abs(std_grid - std_grid[nnf_y, nnf_x])

    # Lọc ứng viên: trường dịch chuyển mượt + Jacobian hợp lệ + có kết cấu Laplacian (loại bokeh) + khớp màu/Zernike.
    candidate = (
        (dlf_err <= max_dlf_err)
        & (np.abs(det_j) >= 0.35)
        & (np.abs(det_j) <= 3.0)
        & (var_grid >= min_variance)
        & (lap_grid >= min_lap)
        & (rel_err <= max_rel_feat_err)
        & (rgb_diff <= max_rgb_diff)
        & (std_diff <= 6.5)
        & np.isfinite(best_dist)
    )

    components = _extract_components(candidate, min_area=min_area_cells)
    if not components:
        return Evidence(
            score=0.0,
            heatmap=np.zeros((h, w), dtype=np.float32),
            matched_cells=0,
            kept_components=0,
            median_det_j=None,
            repetitive_pattern_suspected=False,
        )

    # Kiểm chứng từng vùng ứng viên DLF bằng cách khớp affine 6-DOF và chạy warped zero-mean NCC + RGB MAD
    # (loại bỏ báo nhầm ở nền bokeh/tán lá).
    rgb_f64 = rgb.astype(np.float64, copy=False)
    half_p = PATCH_SIZE / 2.0
    heatmap = np.zeros((h, w), dtype=np.float64)
    verified_comps = 0
    verified_cells = 0
    dets: list[float] = []

    for comp in components[:5]:
        pts = np.asarray(comp, dtype=np.intp)
        ys, xs = pts[:, 0], pts[:, 1]
        src_xy = np.column_stack((xs * stride + half_p, ys * stride + half_p)).astype(np.float64)
        dst_xy = np.column_stack(
            (smooth_x[ys, xs] * stride + half_p, smooth_y[ys, xs] * stride + half_p)
        ).astype(np.float64)
        if float(np.median(np.hypot(*(dst_xy - src_xy).T))) < min_spatial_px:
            continue
        T = _fit_component_affine(src_xy, dst_xy)
        if T is None:
            continue
        T = _refine_affine_translation(T, src_xy, rgb_f64)
        hmap_c, conf_px = verify_affine_pair_ncc(
            luma, rgb_f64, lap_e, T, src_xy, dst_xy,
            ncc_thresh=0.78, max_rgb_mad=12.0, min_var=25.0, min_lap=1.6,
            min_comp_area=48, seed_radius=12,
        )
        if conf_px >= 120:
            np.maximum(heatmap, hmap_c, out=heatmap)
            verified_comps += 1
            verified_cells += len(comp)
            dets.append(float(np.median(np.abs(det_j[ys, xs]))))

    if not verified_comps:
        return Evidence(
            score=0.0,
            heatmap=np.zeros((h, w), dtype=np.float32),
            matched_cells=0,
            kept_components=0,
            median_det_j=None,
            repetitive_pattern_suspected=False,
        )

    # Độ tin cậy NCC dương đúng tại vùng pixel đã kiểm chứng ở cả hai đầu nguồn/đích.
    # Đếm hợp (union) các pixel được chấp nhận trước khi làm mờ Gaussian lan rộng viền.
    confirmed_total = np.count_nonzero(heatmap)
    heatmap = gaussian_blur(heatmap, sigma=1.5)
    peak = float(heatmap.max())
    if peak > 0:
        heatmap = np.clip(heatmap / peak, 0.0, 1.0)

    coverage = float((heatmap > 0.15).mean())
    repetitive_suspected = coverage > 0.45

    raw_strength = float(confirmed_total) / 600.0
    score = float(squash(raw_strength, half=1.5))
    if repetitive_suspected:
        score *= 0.25
        heatmap *= 0.25

    return Evidence(
        score=score,
        heatmap=heatmap.astype(np.float32),
        matched_cells=int(verified_cells),
        kept_components=int(verified_comps),
        confirmed_pixels=int(confirmed_total),
        median_det_j=round(float(np.median(dets)), 3) if dets else None,
        coverage_fraction=round(coverage, 4),
        repetitive_pattern_suspected=repetitive_suspected,
    )
