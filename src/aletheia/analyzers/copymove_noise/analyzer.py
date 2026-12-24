"""Copy-move and sensor-noise analyzer (member 2 — Thành Huy).

Combines three copy-move detectors (Block-DCT, Zernike PatchMatch + DLF,
scratch SIFT + g2NN + Affine RANSAC) with two sensor-trace maps (DWT HH1
noise inconsistency and Bayer CFA demosaicing trace). Each method can also
be instantiated and benchmarked independently via `methods=(...)`.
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
            self.name = name  # e.g. "cm_block_dct", to benchmark one variant independently

    def _abstain(self, status: str, **details) -> ForensicResult:
        return ForensicResult(analyzer=self.name, score=None, details={"status": status, **details})

    def analyze(self, image: LoadedImage) -> ForensicResult:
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

        # Single-method mode returns that method's exact score and heatmap untouched.
        if len(self.methods) == 1:
            only_score = cm_scores[0] if cm_scores else noise_scores[0]
            only_map = cm_maps[0] if cm_maps else noise_maps[0]
            return ForensicResult(
                analyzer=self.name,
                score=float(np.clip(only_score, 0.0, 1.0)),
                heatmap=np.clip(only_map, 0.0, 1.0).astype(np.float32),
                details=details,
            )

        # Multi-method combination:
        # - Copy-move detectors target different transforms (translation vs rotation vs scale),
        #   so we take the strongest copy-move evidence (elementwise max) rather than diluting
        #   a rotated detection with Block-DCT's zero map.
        # - Noise/CFA maps are averaged as auxiliary local inconsistency evidence.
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
            # Anchor strongly on explicit copy-move pair detection so authentic texture noise
            # in DWT does not push clean zero-copymove images above the decision threshold.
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
