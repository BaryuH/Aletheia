"""Phân tích dấu vết nội suy màu Bayer CFA viết từ đầu (Ferrara et al., 2012).

Cơ sở vật lý:
Cảm biến máy ảnh dùng lưới lọc màu Bayer chỉ thu trực tiếp một nửa số pixel kênh Xanh lá (Green)
theo lưới bàn cờ (tập chẵn/lẻ A) và nội suy nửa còn lại (tập B) từ các điểm lân cận. Do đó phần dư
dự đoán song tuyến:
    e(y, x) = G(y, x) - 0.25 * (G(y-1, x) + G(y+1, x) + G(y, x-1) + G(y, x+1))
có phương sai nhỏ hơn rõ rệt trên các pixel nội suy so với pixel thu trực tiếp, tạo ra tỉ lệ
log-phương sai ổn định khác 0 trên toàn ảnh gốc:
    F(b) = log((var_A(b) + eps) / (var_B(b) + eps))

Các thao tác chỉnh sửa (co giãn, xoay, làm mờ, ghép ảnh, hoặc copy-move dịch lẻ pixel) sẽ làm
mất tính bất đối xứng (F -> 0) hoặc đảo pha (F -> -F).
Cơ chế từ chối chấm trung thực (abstain): nếu ảnh KHÔNG có tín hiệu CFA toàn cục (ảnh đã resize,
ảnh CGI, nén JPEG nặng), hàm trả về score=None thay vì suy đoán sai từ nhiễu ngẫu nhiên.
"""

import numpy as np

from .common import Evidence, gaussian_blur, squash, upsample_bilinear


def green_prediction_residual(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Tính phần dư dự đoán song tuyến 4 láng giềng e và trọng số giảm ảnh hưởng cạnh w trên kênh Green."""
    g = rgb[..., 1].astype(np.float64)
    # Chỉ xét pixel bên trong (bỏ viền 1 pixel vì không đủ 4 điểm láng giềng).
    pred = 0.25 * (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:])
    residual = g[1:-1, 1:-1] - pred
    # Giảm trọng số tại các cạnh mạnh để phương sai phản ánh vết nội suy CFA chứ không phải biên vật thể.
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
    """Phát hiện vùng bị phá vỡ hoặc đảo pha dấu vết Bayer CFA trên kênh Green; tự từ chối chấm khi không có tín hiệu CFA."""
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

    # Tách hai tập bàn cờ chẵn/lẻ: (y + x) % 2 == 0 và 1 trên vùng ảnh bên trong.
    yy, xx = np.mgrid[0:res_c.shape[0], 0:res_c.shape[1]]
    coset0 = ((yy + xx) & 1) == 0
    coset1 = ~coset0

    def _block_wvar(mask: np.ndarray) -> np.ndarray:
        """Tính phương sai có trọng số của phần dư e trên từng khối block_size x block_size thuộc một tập bàn cờ."""
        wm = np.where(mask, w_c, 0.0).reshape(bh, block_size, bw, block_size).swapaxes(1, 2)
        we2 = np.where(mask, w_c * res_c * res_c, 0.0).reshape(bh, block_size, bw, block_size).swapaxes(1, 2)
        return we2.sum(axis=(2, 3)) / np.maximum(wm.sum(axis=(2, 3)), 1e-6)

    var0 = _block_wvar(coset0)
    var1 = _block_wvar(coset1)

    # Bỏ qua các khối phẳng hoặc bão hòa hoàn toàn nơi cả hai tập bàn cờ gần như không có phần dư.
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

    # Mức bất thường: độ lệch tuyệt đối của mỗi khối hoạt động so với tỉ lệ log-CFA trung vị toàn cục.
    dev = np.where(active, np.abs(feat - global_med), 0.0)
    mad_scale = 1.4826 * float(np.median(dev[active]))
    # Chặn dưới hệ số tỉ lệ ở 25% cường độ CFA toàn cục để ảnh sạch có MAD rất nhỏ không bị báo quá mức.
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
