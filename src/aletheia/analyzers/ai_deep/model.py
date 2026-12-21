"""RGB and spatial SRM segmentation models and shared train/inference transforms."""

import numpy as np
import torch
from PIL import Image
from torch import nn
from torch.nn import functional as F

VARIANTS = ("rgb", "srm", "rgb-srm")
CHECKPOINT_FORMAT = "aletheia.ai_deep.v1"


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        name = "cuda" if torch.cuda.is_available() else "cpu"
    if name == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA unavailable in this PyTorch environment; use cpu")
    return torch.device(name)


def prepare_rgb(rgb: np.ndarray, image_size: int) -> torch.Tensor:
    """Resize in stored orientation and return CHW uint8 without changing source pixels."""
    image = Image.fromarray(rgb).resize((image_size, image_size), Image.Resampling.BILINEAR)
    return torch.from_numpy(np.array(image)).permute(2, 0, 1)


def normalize_rgb(rgb: torch.Tensor, device: torch.device) -> torch.Tensor:
    return rgb.to(device=device, dtype=torch.float32, non_blocking=True).div_(255)


def image_scores(probabilities: torch.Tensor) -> torch.Tensor:
    """Pool the top 1% of input-grid pixel probabilities (at least one pixel)."""
    flat = probabilities.flatten(1)
    count = (flat.shape[1] + 99) // 100
    return flat.topk(count, dim=1, sorted=False).values.mean(1)


def _block(in_channels: int, out_channels: int) -> nn.Sequential:
    return nn.Sequential(
        nn.Conv2d(in_channels, out_channels, 3, padding=1, bias=False),
        nn.GroupNorm(4, out_channels),
        nn.ReLU(inplace=True),
        nn.Conv2d(out_channels, out_channels, 3, padding=1, bias=False),
        nn.GroupNorm(4, out_channels),
        nn.ReLU(inplace=True),
    )


def _srm_kernels() -> torch.Tensor:
    """Fixed zero-sum linear, square, and edge residual filters from the SRM family."""
    kernels = torch.tensor([
        [[0, 0, 0, 0, 0], [0, 0, 0, 0, 0], [0, 1, -2, 1, 0], [0, 0, 0, 0, 0], [0, 0, 0, 0, 0]],
        [[0, 0, 0, 0, 0], [0, -1, 2, -1, 0], [0, 2, -4, 2, 0], [0, -1, 2, -1, 0], [0, 0, 0, 0, 0]],
        [[-1, 2, -2, 2, -1], [2, -6, 8, -6, 2], [-2, 8, -12, 8, -2], [2, -6, 8, -6, 2], [-1, 2, -2, 2, -1]],
    ], dtype=torch.float32)
    return (kernels / torch.tensor([2, 4, 12])[:, None, None]).unsqueeze(1)


class _Encoder(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.first = _block(3, 12)
        self.second = _block(12, 24)

    def forward(self, rgb: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        first = self.first(rgb)
        return first, self.second(F.max_pool2d(first, 2))


class SegmentationModel(nn.Module):
    """One encoder for a single view, two encoders and shared decoder for RGB+SRM."""

    def __init__(self, variant: str) -> None:
        super().__init__()
        if variant not in VARIANTS:
            raise ValueError(f"unknown AI-deep variant {variant!r}; choose from {', '.join(VARIANTS)}")
        self.rgb_encoder = _Encoder() if variant != "srm" else None
        self.srm_encoder = _Encoder() if variant != "rgb" else None
        if self.srm_encoder is not None:
            self.register_buffer("srm_kernels", _srm_kernels(), persistent=False)
        skip_channels = 2 if variant == "rgb-srm" else 1
        self.bridge = _block(24 * skip_channels, 48)
        self.up2 = nn.ConvTranspose2d(48, 24, 2, stride=2)
        self.dec2 = _block(24 * (1 + skip_channels), 24)
        self.up1 = nn.ConvTranspose2d(24, 12, 2, stride=2)
        self.dec1 = _block(12 * (1 + skip_channels), 12)
        self.head = nn.Conv2d(12, 1, 1)

    def _residuals(self, rgb: torch.Tensor) -> torch.Tensor:
        gray = rgb.mean(1, keepdim=True)
        return F.conv2d(F.pad(gray, (2, 2, 2, 2), mode="replicate"), self.srm_kernels)

    def forward(self, rgb: torch.Tensor) -> torch.Tensor:
        if self.rgb_encoder is None:
            first, second = self.srm_encoder(self._residuals(rgb))
        else:
            first, second = self.rgb_encoder(rgb)
            if self.srm_encoder is not None:
                srm_first, srm_second = self.srm_encoder(self._residuals(rgb))
                first = torch.cat((first, srm_first), dim=1)
                second = torch.cat((second, srm_second), dim=1)
        bridge = self.bridge(F.max_pool2d(second, 2))
        upper = self.dec2(torch.cat((self.up2(bridge), second), dim=1))
        return self.head(self.dec1(torch.cat((self.up1(upper), first), dim=1)))
