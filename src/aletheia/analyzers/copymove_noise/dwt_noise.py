"""Phát hiện bất đồng nhất nhiễu cảm biến tần số cao bằng DWT viết từ đầu (Mahdian & Saic, 2009).

Quy trình:
1. Chuyển ảnh RGB sang kênh độ sáng Y chuẩn BT.601.
2. Áp dụng bộ lọc thông cao wavelet Daubechies-4 (db4, 8 hệ số, 4 mô-men triệt tiêu) tách 1D
   theo hàng và cột rồi giảm mẫu hệ số 2 để thu băng con chéo HH1.
   Vì sao dùng db4? Bốn mô-men triệt tiêu khử được vùng mượt bậc 0..3 (hằng, tuyến tính, bậc 2, bậc 3),
   tách nhiễu cảm biến sạch hơn hẳn wavelet Haar 2 hệ số.
3. Chia HH1 thành các khối và ước lượng độ lệch chuẩn nhiễu bằng bộ ước lượng MAD của Donoho:
   sigma_b = median(|HH1_b|) / 0.6745 (bền trước cạnh vật thể sắc nét).
4. Tính z-score bền vững hai phía trên log(sigma_b + eps) để phát hiện cả vùng ghép nhiễu hơn
   LẪN vùng bị làm mờ/nội suy/inpainting mịn hơn nền ảnh.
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

# Bộ lọc tỉ lệ trực chuẩn Daubechies-4 (db4) h0 và bộ lọc thông cao QMF tương ứng h1.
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

# Với Z ~ N(0, 1), P(|Z| <= 0.67448975) = 0.5 -> hằng số chuẩn hóa MAD của Donoho.
MAD_GAUSS_NORM = 0.67448975


def extract_hh1(luma: np.ndarray) -> np.ndarray:
    """Tính băng con chi tiết chéo HH1 của biến đổi wavelet 2D db4 mức 1."""
    high_rows = convolve1d_reflect(luma, DB4_HIGH, axis=0)[::2, :]
    hh1 = convolve1d_reflect(high_rows, DB4_HIGH, axis=1)[:, ::2]
    return hh1


def dwt_noise_detect(
    rgb: np.ndarray,
    *,
    block_size: int = 16,
    z_half: float = 3.0,
) -> Evidence:
    """Ước lượng độ lệch chuẩn nhiễu cục bộ từ HH1 và đánh dấu các khối có mức nhiễu bất thường."""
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

    # Làm việc trong không gian log-sigma để tỉ lệ nhiễu (nhiễu gấp 2x vs mịn gấp 2x) đối xứng nhau.
    log_sigma = np.log(sigma_map + 0.25)
    z_two_sided = np.abs(robust_z(log_sigma))
    # Làm mờ nhẹ mức khối để tránh một khối đơn lẻ có kết cấu mạnh gây báo nhầm.
    z_smooth = gaussian_blur(z_two_sided, sigma=0.75)

    # Cắt ngưỡng phần dư dưới 1.5 độ lệch chuẩn bền để biến thiên kết cấu tự nhiên có giá trị thấp.
    excess_z = np.maximum(z_smooth - 1.5, 0.0)
    block_heat = squash(excess_z, half=z_half)
    heatmap = upsample_bilinear(block_heat, (h, w))

    # Điểm mức ảnh dùng phân vị 98 của z-score dư đã làm mượt (vùng sửa thường chỉ chiếm phần nhỏ ảnh).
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
