"""Fixed-severity robustness profiles; see docs/robustness-profiles.md."""

from collections.abc import Callable
from hashlib import sha256
from io import BytesIO

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

from aletheia.core.io import LoadedImage


def _encode(source: LoadedImage, raster: Image.Image, *, recompress: bool = False) -> LoadedImage:
    with BytesIO() as stream:
        if recompress or source.raw_bytes.startswith(b"\xff\xd8\xff"):
            raster.save(stream, format="JPEG", quality=75 if recompress else 95,
                        subsampling=2 if recompress else 0)
            # JPEG changes the pixels. Analyzers reading RGB must see the same
            # image as analyzers decoding the new bytes themselves.
            stream.seek(0)
            with Image.open(stream) as decoded:
                rgb = np.asarray(decoded)
        else:
            raster.save(stream, format="PNG")
            rgb = np.asarray(raster)  # RGB PNG preserves these pixels exactly.
        return LoadedImage(raw_bytes=stream.getvalue(), rgb=rgb)


def _resample(image: LoadedImage, numerator: int, denominator: int) -> Image.Image:
    raster = Image.fromarray(image.rgb)
    reduced = tuple(max(1, d * numerator // denominator) for d in raster.size)
    return raster.resize(reduced, Image.Resampling.LANCZOS).resize(raster.size, Image.Resampling.BICUBIC)


def jpeg_recompress(image: LoadedImage) -> LoadedImage:
    return _encode(image, Image.fromarray(image.rgb), recompress=True)


def social_resize(image: LoadedImage) -> LoadedImage:
    return _encode(image, _resample(image, 1, 2))


# Display transfer and faint horizontal raster lines in the simulated screen.
_SCREEN_GAMMA = np.array([round(255 * (v / 255) ** 0.95) for v in range(256)], dtype=np.uint8)
_SCREEN_DIM = np.array([round(0.96 * v) for v in range(256)], dtype=np.uint8)


def screen_recapture(image: LoadedImage) -> LoadedImage:
    """Simulated screen recapture, not a photograph of a display."""
    raster = _resample(image, 4, 5).filter(ImageFilter.GaussianBlur(radius=0.5))
    pixels = _SCREEN_GAMMA[np.asarray(raster)]
    pixels[::4] = _SCREEN_DIM[pixels[::4]]
    return _encode(image, Image.fromarray(pixels))


def gaussian_noise(image: LoadedImage) -> LoadedImage:
    seed = int.from_bytes(sha256(image.raw_bytes).digest()[:8], "big")
    rng = np.random.Generator(np.random.PCG64(seed))
    noisy = rng.standard_normal(image.rgb.shape, dtype=np.float32)
    noisy *= 4.0
    noisy += image.rgb
    np.rint(noisy, out=noisy)
    np.clip(noisy, 0, 255, out=noisy)
    return _encode(image, Image.fromarray(noisy.astype(np.uint8)))


def blur(image: LoadedImage) -> LoadedImage:
    raster = Image.fromarray(image.rgb).filter(ImageFilter.GaussianBlur(radius=1.0))
    return _encode(image, raster)


def color_jitter(image: LoadedImage) -> LoadedImage:
    raster = ImageEnhance.Brightness(Image.fromarray(image.rgb)).enhance(1.04)
    raster = ImageEnhance.Contrast(raster).enhance(1.06)
    return _encode(image, ImageEnhance.Color(raster).enhance(1.10))


_TRANSFORMS: dict[str, Callable[[LoadedImage], LoadedImage]] = {
    "jpeg_recompress": jpeg_recompress,
    "social_resize": social_resize,
    "screen_recapture": screen_recapture,
    "gaussian_noise": gaussian_noise,
    "blur": blur,
    "color_jitter": color_jitter,
}


def list_profiles() -> tuple[str, ...]:
    """List the baseline and fixed-severity perturbations."""
    return ("none", *_TRANSFORMS)


def apply_profile(name: str, image: LoadedImage) -> LoadedImage:
    """Return the unchanged input for 'none'; never silently substitute a baseline."""
    if name == "none":
        return image
    try:
        transform = _TRANSFORMS[name]
    except KeyError:
        raise ValueError(f"Unknown attack profile {name!r}; choose from {', '.join(list_profiles())}") from None
    return transform(image)
