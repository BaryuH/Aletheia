"""Bộ phân tích copy-move và nhiễu cảm biến (Thành viên 2 — Thành Huy).

Kết hợp ba bộ phát hiện copy-move (Block-DCT, Zernike PatchMatch + DLF,
SIFT tự cài + g2NN + Affine RANSAC) với hai bản đồ dấu vết cảm biến (bất đồng nhất
nhiễu DWT HH1 và dấu vết nội suy Bayer CFA). Mỗi phương pháp cũng có thể được
khởi tạo và đánh giá độc lập thông qua tham số `methods=(...)`.
"""

from collections.abc import Callable

import numpy as np

from aletheia.core.base import BaseForensicAnalyzer
from aletheia.core.io import LoadedImage
from aletheia.core.schema import ForensicResult

from .block_dct import block_dct_detect
from .cfa import cfa_detect
from .common import Evidence
from .dwt_noise import dwt_noise_detect
from .keypoint_ransac import keypoint_ransac_detect
from .patchmatch import patchmatch_detect

COPYMOVE_METHODS = ("block_dct", "patchmatch", "keypoint_ransac")
NOISE_METHODS = ("dwt_noise", "cfa")
METHODS = (*COPYMOVE_METHODS, *NOISE_METHODS)

MIN_DIM = 64


class CopyMoveNoiseAnalyzer(BaseForensicAnalyzer):
    """Bộ phân tích tổng hợp copy-move và nhiễu cảm biến kế thừa giao diện chuẩn BaseForensicAnalyzer."""

    name = "copymove_noise"

    def __init__(
        self, methods: tuple[str, ...] = METHODS, name: str | None = None,
        *, on_method: Callable[[str], None] | None = None,
    ):
        """Khởi tạo bộ phân tích với tập phương pháp con được chọn và tên biến thể (tùy chọn).

        Nếu có, on_method nhận tên từng phương pháp ngay trước khi chạy.
        """
        unknown = set(methods) - set(METHODS)
        if not methods or unknown:
            raise ValueError(f"choose methods from {METHODS}")
        self.methods = tuple(methods)
        self.on_method = on_method
        if name:
            self.name = name  # Ví dụ "cm_block_dct" để benchmark từng biến thể độc lập.

    def _abstain(self, status: str, **details) -> ForensicResult:
        """Trả về kết quả từ chối chấm điểm (score=None) kèm lý do khi ảnh quá nhỏ hoặc không có bằng chứng."""
        return ForensicResult(analyzer=self.name, score=None, details={"status": status, **details})

    def analyze(self, image: LoadedImage) -> ForensicResult:
        """Chạy các phương pháp đã cấu hình trên ảnh đầu vào và hợp nhất thành một ForensicResult."""
        shape = image.rgb.shape[:2]
        if min(shape) < MIN_DIM:
            return self._abstain("too_small", shape=list(shape))

        runners = {
            "block_dct": lambda: block_dct_detect(image.rgb),
            "patchmatch": lambda: patchmatch_detect(image.rgb),
            "keypoint_ransac": lambda: keypoint_ransac_detect(image.rgb),
            "dwt_noise": lambda: dwt_noise_detect(image.rgb),
            "cfa": lambda: cfa_detect(image.rgb),
        }

        details: dict = {"status": "ok", "methods": list(self.methods)}
        cm_scores: list[float] = []
        cm_maps: list[np.ndarray] = []
        noise_scores: list[float] = []
        noise_maps: list[np.ndarray] = []

        for method in self.methods:
            if self.on_method is not None:
                self.on_method(method)
            ev: Evidence = runners[method]()
            details[method] = {"score": ev.score, **ev.details}
            if ev.score is None or ev.heatmap is None:
                continue
            if method in COPYMOVE_METHODS:
                cm_scores.append(ev.score)
                cm_maps.append(ev.heatmap)
            else:
                noise_scores.append(ev.score)
                noise_maps.append(ev.heatmap)

        if not cm_scores and not noise_scores:
            return self._abstain("no_evidence", **{k: v for k, v in details.items() if k != "status"})

        # Chế độ đơn phương pháp: giữ nguyên điểm số và heatmap của phương pháp đó.
        if len(self.methods) == 1:
            only_score = cm_scores[0] if cm_scores else noise_scores[0]
            only_map = cm_maps[0] if cm_maps else noise_maps[0]
            return ForensicResult(
                analyzer=self.name,
                score=float(np.clip(only_score, 0.0, 1.0)),
                heatmap=np.clip(only_map, 0.0, 1.0).astype(np.float32),
                details=details,
            )

        # Kết hợp đa phương pháp:
        # - Ba bộ copy-move chuyên trị phép biến đổi khác nhau (tịnh tiến vs xoay vs co giãn),
        #   nên lấy cực đại theo từng pixel (max) để không làm loãng phát hiện xoay bằng bản đồ 0 của Block-DCT.
        # - Bản đồ nhiễu DWT/CFA được lấy trung bình làm bằng chứng bất đồng nhất cục bộ bổ trợ.
        cm_score = float(max(cm_scores)) if cm_scores else None
        cm_map = np.maximum.reduce(cm_maps) if cm_maps else None
        noise_score = float(np.mean(noise_scores)) if noise_scores else None
        noise_map = np.mean(noise_maps, axis=0) if noise_maps else None

        details["copymove_score"] = cm_score
        details["noise_score"] = noise_score
        details["repetitive_pattern_suspected"] = any(
            details.get(m, {}).get("repetitive_pattern_suspected", False)
            for m in COPYMOVE_METHODS
            if m in details
        )

        if cm_score is not None and noise_score is not None:
            # Neo trọng số lớn (0.95) vào bằng chứng cặp copy-move tường minh để biến thiên nhiễu tự nhiên
            # của DWT không đẩy ảnh sạch (copy-move = 0) vượt ngưỡng báo giả.
            score = 0.95 * cm_score + 0.05 * noise_score
            heatmap = 0.95 * cm_map + 0.05 * noise_map
        elif cm_score is not None:
            score, heatmap = cm_score, cm_map
        else:
            score, heatmap = noise_score, noise_map

        return ForensicResult(
            analyzer=self.name,
            score=float(np.clip(score, 0.0, 1.0)),
            heatmap=np.clip(heatmap, 0.0, 1.0).astype(np.float32),
            details=details,
        )
