"""Use a calibrated RGB/SRM segmentation checkpoint as forensic evidence."""

from pathlib import Path
from pickle import UnpicklingError
from typing import TYPE_CHECKING

from aletheia.core.base import BaseForensicAnalyzer
from aletheia.core.io import LoadedImage
from aletheia.core.schema import ForensicResult

if TYPE_CHECKING:
    from .model import SegmentationModel


class AIDeepAnalyzer(BaseForensicAnalyzer):
    name = "ai_deep"

    def __init__(self) -> None:
        self._model: SegmentationModel | None = None

    @classmethod
    def from_checkpoint(cls, path: Path, *, device: str = "auto") -> "AIDeepAnalyzer":
        """Load an explicit, validation-calibrated checkpoint; never infer with random weights."""
        try:
            import torch

            from .model import CHECKPOINT_FORMAT, SegmentationModel, resolve_device
        except ModuleNotFoundError as exc:
            if exc.name != "torch":
                raise
            raise ValueError('PyTorch is required for AI-deep inference; install ".[deep]"') from exc

        target = resolve_device(device)
        try:
            checkpoint = torch.load(path, map_location="cpu", weights_only=True)
        except (EOFError, RuntimeError, UnpicklingError) as exc:
            raise ValueError(f"cannot read AI-deep checkpoint: {exc}") from exc
        if not isinstance(checkpoint, dict) or checkpoint.get("format") != CHECKPOINT_FORMAT:
            raise ValueError(f"expected an {CHECKPOINT_FORMAT} checkpoint")
        variant = checkpoint.get("variant")
        if not isinstance(variant, str):
            raise ValueError("checkpoint must include a model variant")
        image_size = checkpoint.get("image_size")
        if type(image_size) is not int or image_size < 16 or image_size % 4:
            raise ValueError("checkpoint image_size must be divisible by 4 and at least 16")
        image_threshold = checkpoint.get("image_threshold")
        pixel_threshold = checkpoint.get("pixel_threshold")
        for name, value in (("image_threshold", image_threshold), ("pixel_threshold", pixel_threshold)):
            if type(value) not in (int, float) or not 0 <= value <= 1:
                raise ValueError(f"checkpoint {name} must be a number in [0, 1]")
        state = checkpoint.get("model_state_dict")
        if not isinstance(state, dict):
            raise ValueError("checkpoint must include model_state_dict")
        model = SegmentationModel(variant)
        try:
            model.load_state_dict(state)
        except RuntimeError as exc:
            raise ValueError(f"checkpoint weights do not match {variant}: {exc}") from exc

        analyzer = cls()
        analyzer._model = model.to(target).eval()
        analyzer._device = target
        analyzer._image_size = image_size
        analyzer.variant = variant
        analyzer.image_threshold = float(image_threshold)
        analyzer.pixel_threshold = float(pixel_threshold)
        return analyzer

    def analyze(self, image: LoadedImage) -> ForensicResult:
        if self._model is None:
            return ForensicResult(analyzer=self.name, score=None, details={"status": "checkpoint_required"})

        import torch
        from torch.nn import functional as F

        from .model import image_scores, normalize_rgb, prepare_rgb

        with torch.inference_mode():
            rgb = prepare_rgb(image.rgb, self._image_size).unsqueeze(0)
            probabilities = self._model(normalize_rgb(rgb, self._device)).sigmoid()
            score = image_scores(probabilities).item()
            heatmap = F.interpolate(probabilities, size=image.rgb.shape[:2], mode="bilinear", align_corners=False)
            heatmap = heatmap[0, 0].clamp_(0, 1).cpu().numpy()
        return ForensicResult(analyzer=self.name, score=score, heatmap=heatmap,
                              details={"variant": self.variant})
