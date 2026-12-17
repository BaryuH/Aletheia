"""Perturbation interface (member 4). Only the unmodified baseline is operational."""

from collections.abc import Callable

from aletheia.core.io import LoadedImage


def jpeg_recompress(image: LoadedImage) -> LoadedImage:
    raise NotImplementedError("jpeg_recompress is not implemented")


def social_resize(image: LoadedImage) -> LoadedImage:
    raise NotImplementedError("social_resize is not implemented")


def screen_recapture(image: LoadedImage) -> LoadedImage:
    raise NotImplementedError("screen_recapture is not implemented")


def gaussian_noise(image: LoadedImage) -> LoadedImage:
    raise NotImplementedError("gaussian_noise is not implemented")


def blur(image: LoadedImage) -> LoadedImage:
    raise NotImplementedError("blur is not implemented")


def color_jitter(image: LoadedImage) -> LoadedImage:
    raise NotImplementedError("color_jitter is not implemented")


_TRANSFORMS: dict[str, Callable[[LoadedImage], LoadedImage]] = {
    "jpeg_recompress": jpeg_recompress,
    "social_resize": social_resize,
    "screen_recapture": screen_recapture,
    "gaussian_noise": gaussian_noise,
    "blur": blur,
    "color_jitter": color_jitter,
}


def list_profiles() -> tuple[str, ...]:
    """List the baseline and reserved perturbation names."""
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
