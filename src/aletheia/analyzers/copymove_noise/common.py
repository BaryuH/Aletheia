"""Các hàm xử lý ảnh thuần NumPy dùng chung cho phát hiện copy-move và nhiễu cảm biến.

Mọi hàm ở đây đều tự cài đặt từ đầu (scratch) bằng NumPy để từng bước
(lọc Gaussian, trung bình hộp, biến đổi hình học, thành phần liên thông) minh bạch
và dễ tái lập mà không phụ thuộc thư viện thị giác máy tính ngoài.
"""

from math import ceil

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


class Evidence:
    """Kết quả đầu ra của một phương pháp con: điểm ảnh, bản đồ nhiệt HxW trong [0, 1] và thông tin phụ."""

    def __init__(self, score: float | None = None, heatmap: np.ndarray | None = None, **details):
        """Khởi tạo đối tượng Evidence lưu điểm nghi ngờ, heatmap và các thông số chẩn đoán."""
        self.score = score
        self.heatmap = heatmap
        self.details = details

# Đổi hệ màu BT.601
def to_luma(rgb: np.ndarray) -> np.ndarray:
    """Chuyển ảnh RGB sang kênh độ sáng Y theo chuẩn BT.601 trong [0, 255] kiểu float64."""
    arr = rgb.astype(np.float64, copy=False)
    return 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]

def to_ycbcr(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Chuyển ảnh RGB sang 3 kênh Y, Cb, Cr chuẩn BT.601 kiểu float64 (Cb/Cr có tâm quanh 0)."""
    arr = rgb.astype(np.float64, copy=False)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cb = -0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 0.5 * r - 0.418688 * g - 0.081312 * b
    return y, cb, cr

# Gaussian tách 1D
def gaussian_kernel1d(sigma: float) -> np.ndarray:
    """Tạo nhân lọc Gaussian 1D đã chuẩn hóa tổng bằng 1, cắt cụt tại bán kính 3*sigma."""
    if sigma <= 0:
        return np.array([1.0], dtype=np.float64)
    radius = max(1, int(ceil(3.0 * sigma)))
    x = np.arange(-radius, radius + 1, dtype=np.float64)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    return k / k.sum()


def convolve1d_reflect(arr: np.ndarray, kernel: np.ndarray, axis: int) -> np.ndarray:
    """Tích chập 1D dọc theo một trục với biên phản xạ (reflect), vector hóa bằng sliding_window_view."""
    k = np.asarray(kernel, dtype=np.float64)
    if k.size == 1:
        return arr * k[0]
    pad_left = k.size // 2
    pad_right = k.size - 1 - pad_left
    pad_width = [(0, 0)] * arr.ndim
    pad_width[axis] = (pad_left, pad_right)
    padded = np.pad(arr, pad_width, mode="reflect")
    windows = sliding_window_view(padded, k.size, axis=axis)
    # Đảo ngược nhân lọc để đúng phép tích chập toán học (nhân đối xứng cho kết quả giống nhau).
    return np.tensordot(windows, k[::-1], axes=([-1], [0]))


def gaussian_blur(img: np.ndarray, sigma: float) -> np.ndarray:
    """Làm mờ Gaussian 2D tách hai lượt 1D (theo hàng rồi theo cột) trên mảng float 2D."""
    if sigma <= 1e-6:
        return img.astype(np.float64, copy=True)
    k = gaussian_kernel1d(sigma)
    return convolve1d_reflect(convolve1d_reflect(img.astype(np.float64, copy=False), k, axis=0), k, axis=1)

# Box mean 𝑂(𝐻𝑊)
def box_mean(img: np.ndarray, radius: int) -> np.ndarray:
    """Tính trung bình hộp 2D cửa sổ (2*radius+1)^2 độ phức tạp O(H*W) bằng ảnh tích phân (SAT)."""
    arr = img.astype(np.float64, copy=False)
    if radius <= 0:
        return arr.copy()
    h, w = arr.shape
    padded = np.pad(arr, radius, mode="edge")
    # Thêm 1 hàng và 1 cột số 0 ở đầu để mọi tổng hình chữ nhật chỉ cần 4 phép tra cứu.
    sat = np.zeros((padded.shape[0] + 1, padded.shape[1] + 1), dtype=np.float64)
    np.cumsum(np.cumsum(padded, axis=0), axis=1, out=sat[1:, 1:])
    size = 2 * radius + 1
    total = sat[size:size + h, size:size + w] - sat[:h, size:size + w] - sat[size:size + h, :w] + sat[:h, :w]
    return total / (size * size)


def dilate_binary(mask: np.ndarray, radius: int) -> np.ndarray:
    """Giãn nở hình thái (dilation) hình vuông bán kính radius cho mặt nạ nhị phân 2D."""
    if radius <= 0 or not mask.any():
        return mask.astype(bool, copy=True)
    return box_mean(mask.astype(np.float64), radius) > 0.0

# Năng lượng Laplacian
def laplacian_energy(luma: np.ndarray, radius: int = 3) -> np.ndarray:
    """Tính trung bình cục bộ |Laplacian| của kênh sáng; triệt tiêu trên nền gradient tuyến tính (trời, bokeh)."""
    lap = np.zeros_like(luma, dtype=np.float64)
    lap[1:-1, 1:-1] = (
        luma[:-2, 1:-1] + luma[2:, 1:-1] + luma[1:-1, :-2] + luma[1:-1, 2:] - 4.0 * luma[1:-1, 1:-1]
    )
    return box_mean(np.abs(lap), radius)

# Kiểm chứng Warped RGB+NCC
def warp_bilinear(img: np.ndarray, T: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Biến hình (warp) ảnh 2D hoặc HxWxC bằng nội suy song tuyến tại T(x, y); trả về (ảnh_warp, mặt_nạ_hợp_lệ)."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    tx = T[0, 0] * xx + T[0, 1] * yy + T[0, 2]
    ty = T[1, 0] * xx + T[1, 1] * yy + T[1, 2]
    valid = (tx >= 0.0) & (tx < w - 1.0) & (ty >= 0.0) & (ty < h - 1.0)
    tx_c = np.clip(tx, 0.0, w - 1.001)
    ty_c = np.clip(ty, 0.0, h - 1.001)
    x0 = np.floor(tx_c).astype(np.intp)
    y0 = np.floor(ty_c).astype(np.intp)
    wx = tx_c - x0
    wy = ty_c - y0
    if img.ndim == 3:
        wx = wx[..., None]
        wy = wy[..., None]
    warped = (
        img[y0, x0] * (1.0 - wy) * (1.0 - wx)
        + img[y0, x0 + 1] * (1.0 - wy) * wx
        + img[y0 + 1, x0] * wy * (1.0 - wx)
        + img[y0 + 1, x0 + 1] * wy * wx
    )
    return warped, valid


def local_ncc(img_a: np.ndarray, img_b: np.ndarray, radius: int = 5) -> tuple[np.ndarray, np.ndarray]:
    """Tính tương quan chéo chuẩn hóa trừ trung bình (Zero-mean NCC) cục bộ O(H*W) và phương sai nhỏ nhất."""
    ma = box_mean(img_a, radius)
    mb = box_mean(img_b, radius)
    va = np.maximum(box_mean(img_a * img_a, radius) - ma * ma, 0.0)
    vb = np.maximum(box_mean(img_b * img_b, radius) - mb * mb, 0.0)
    cov = box_mean(img_a * img_b, radius) - ma * mb
    ncc = cov / (np.sqrt(va * vb) + 1e-6)
    return np.clip(ncc, -1.0, 1.0), np.minimum(va, vb)


def keep_seeded_components(mask: np.ndarray, seed_pts_xy: np.ndarray, seed_radius: int = 10) -> np.ndarray:
    """Chỉ giữ lại các thành phần liên thông 8 hướng trong mask có chạm ít nhất một điểm hạt giống (x, y)."""
    h, w = mask.shape
    seed_mask = np.zeros((h, w), dtype=bool)
    for x, y in seed_pts_xy:
        ix, iy = int(round(x)), int(round(y))
        if 0 <= iy < h and 0 <= ix < w:
            seed_mask[iy, ix] = True
    seed_mask = dilate_binary(seed_mask, seed_radius)
    starts = np.argwhere(mask & seed_mask)
    if not starts.size:
        return np.zeros((h, w), dtype=bool)

    kept = np.zeros((h, w), dtype=bool)
    stack = [(int(y), int(x)) for y, x in starts]
    for y, x in stack:
        kept[y, x] = True
    while stack:
        cy, cx = stack.pop()
        for ny in range(max(0, cy - 1), min(h, cy + 2)):
            for nx in range(max(0, cx - 1), min(w, cx + 2)):
                if mask[ny, nx] and not kept[ny, nx]:
                    kept[ny, nx] = True
                    stack.append((ny, nx))
    return kept


def invert_affine(T: np.ndarray) -> np.ndarray | None:
    """Nghịch đảo ma trận affine 2x3; trả về None nếu phần tuyến tính suy biến (det gần 0)."""
    A = T[:, :2]
    if abs(float(np.linalg.det(A))) < 1e-9:
        return None
    A_inv = np.linalg.inv(A)
    return np.column_stack((A_inv, -A_inv @ T[:, 2]))


def verify_affine_pair_ncc(
    luma: np.ndarray,
    rgb_f: np.ndarray,
    lap_e: np.ndarray,
    T: np.ndarray,
    src_xy: np.ndarray,
    dst_xy: np.ndarray,
    *,
    ncc_thresh: float = 0.80,
    max_rgb_mad: float = 12.0,
    min_var: float = 25.0,
    min_lap: float = 1.8,
    min_comp_area: int = 48,
    seed_radius: int = 12,
) -> tuple[np.ndarray, int]:
    """Kiểm chứng giả thuyết copy-move affine bằng warped zero-mean NCC + RGB MAD + cổng Laplacian hai chiều.

    Áp dụng cả chiều thuận T (từ hạt giống nguồn) và chiều nghịch T_inv (từ hạt giống đích) để đánh dấu
    cả vùng gốc lẫn vùng dán. Trả về (heatmap [H, W] float64 trong [0, 1], tổng số pixel được xác nhận).
    """
    h, w = luma.shape
    T_inv = invert_affine(T)
    if T_inv is None:
        return np.zeros((h, w), dtype=np.float64), 0

    heatmap = np.zeros((h, w), dtype=np.float64)
    confirmed = 0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)

    for mat, seeds in ((T, src_xy), (T_inv, dst_xy)):
        warped_l, valid = warp_bilinear(luma, mat)
        warped_rgb, _ = warp_bilinear(rgb_f, mat)
        warped_lap, _ = warp_bilinear(lap_e, mat)
        ncc, min_v = local_ncc(luma, warped_l, radius=5)
        rgb_mad = box_mean(np.abs(rgb_f - warped_rgb).mean(axis=2), radius=4)

        tx = mat[0, 0] * xx + mat[0, 1] * yy + mat[0, 2]
        ty = mat[1, 0] * xx + mat[1, 1] * yy + mat[1, 2]
        moved = np.hypot(tx - xx, ty - yy) >= 12.0
        textured = (min_v >= min_var) & (np.minimum(lap_e, warped_lap) >= min_lap)
        cand = valid & moved & textured & (ncc >= ncc_thresh) & (rgb_mad <= max_rgb_mad)

        seeded = keep_seeded_components(cand, seeds, seed_radius=seed_radius)
        seeded, _ = filter_small_components(seeded, min_area=min_comp_area)
        if seeded.any():
            confirmed += int(seeded.sum())
            conf = np.clip((ncc - 0.65) / 0.30, 0.30, 1.0)
            heatmap = np.maximum(heatmap, np.where(seeded, conf, 0.0))

    return heatmap, confirmed

# Chuẩn hóa bền (robust_z, squash)
def robust_z(values: np.ndarray) -> np.ndarray:
    """Tính z-score bền vững (x - median) / (1.4826 * MAD); không bị kéo lệch bởi vùng chỉnh sửa nhỏ."""
    med = float(np.median(values))
    scale = 1.4826 * float(np.median(np.abs(values - med)))
    if scale <= 1e-12:
        scale = float(np.std(values)) or 1.0
    return (values - med) / scale


def squash(value: np.ndarray | float, half: float = 3.0) -> np.ndarray | float:
    """Ánh xạ đơn điệu [0, +inf) -> [0, 1) với squash(half) = 0.5; giá trị âm bị kẹp về 0."""
    pos = np.maximum(value, 0.0)
    return pos / (pos + half)


def upsample_bilinear(grid: np.ndarray, out_shape: tuple[int, int]) -> np.ndarray:
    """Phóng to mảng 2D về đúng kích thước (H, W) kiểu float32 bằng nội suy song tuyến, kẹp trong [0, 1]."""
    gh, gw = grid.shape
    oh, ow = out_shape
    if (gh, gw) == (oh, ow):
        return np.clip(grid, 0.0, 1.0).astype(np.float32)
    ys = np.linspace(0.0, gh - 1, oh)
    xs = np.linspace(0.0, gw - 1, ow)
    y0 = np.floor(ys).astype(np.intp)
    x0 = np.floor(xs).astype(np.intp)
    y1 = np.minimum(y0 + 1, gh - 1)
    x1 = np.minimum(x0 + 1, gw - 1)
    wy = (ys - y0)[:, None]
    wx = (xs - x0)[None, :]
    top = grid[y0[:, None], x0[None, :]] * (1.0 - wx) + grid[y0[:, None], x1[None, :]] * wx
    bot = grid[y1[:, None], x0[None, :]] * (1.0 - wx) + grid[y1[:, None], x1[None, :]] * wx
    out = top * (1.0 - wy) + bot * wy
    return np.clip(out, 0.0, 1.0).astype(np.float32)


def filter_small_components(mask: np.ndarray, min_area: int) -> tuple[np.ndarray, int]:
    """Lọc bỏ các thành phần liên thông 8 hướng có diện tích nhỏ hơn min_area pixel.

    Trả về (mặt_nạ_sau_lọc, số_thành_phần_giữ_lại). Chỉ duyệt qua các tọa độ True để tối ưu tốc độ.
    """
    if min_area <= 1 or not mask.any():
        count = 1 if mask.any() else 0
        return mask.astype(bool, copy=True), count
    h, w = mask.shape
    visited = np.zeros((h, w), dtype=bool)
    kept = np.zeros((h, w), dtype=bool)
    ys, xs = np.nonzero(mask)
    num_kept = 0
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if visited[sy, sx]:
            continue
        stack = [(sy, sx)]
        visited[sy, sx] = True
        comp: list[tuple[int, int]] = []
        while stack:
            cy, cx = stack.pop()
            comp.append((cy, cx))
            y_lo, y_hi = max(0, cy - 1), min(h, cy + 2)
            x_lo, x_hi = max(0, cx - 1), min(w, cx + 2)
            for ny in range(y_lo, y_hi):
                for nx in range(x_lo, x_hi):
                    if mask[ny, nx] and not visited[ny, nx]:
                        visited[ny, nx] = True
                        stack.append((ny, nx))
        if len(comp) >= min_area:
            num_kept += 1
            for cy, cx in comp:
                kept[cy, cx] = True
    return kept, num_kept
