"""Display the AI model's spatial prediction, not an image-level fusion score."""
from io import BytesIO

import numpy as np
from PIL import Image


def pixel_mask(heatmap, threshold):
    """Threshold the original-size map, without rescaling, smoothing or filtering."""
    selected = heatmap >= threshold
    return Image.fromarray(selected), int(np.count_nonzero(selected))


def marked_image(rgb, mask):
    original = Image.fromarray(rgb)
    tint = Image.blend(original, Image.new('RGB', original.size, '#ff365d'), 0.55)
    return Image.composite(tint, original, mask)


def mask_png(mask):
    with BytesIO() as stream:
        mask.save(stream, format='PNG')
        return stream.getvalue()
