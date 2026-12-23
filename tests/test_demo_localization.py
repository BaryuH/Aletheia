from io import BytesIO

import numpy as np
from PIL import Image

from app.localization import marked_image, mask_png, pixel_mask


def test_locked_threshold_marks_only_matching_pixels_in_original_coordinates():
    heat = np.array([[0, .5, .1], [.51, .49, 0]], dtype=np.float32)
    rgb = np.full((2, 3, 3), 70, dtype=np.uint8)
    mask, count = pixel_mask(heat, .5)
    with Image.open(BytesIO(mask_png(mask))) as saved:
        assert saved.format == 'PNG' and saved.size == (3, 2)
        np.testing.assert_array_equal(np.asarray(saved.convert('L')), [[0, 255, 0], [255, 0, 0]])
    assert count == 2
    altered = (np.asarray(marked_image(rgb, mask)) != rgb).any(axis=2)
    np.testing.assert_array_equal(altered, [[False, True, False], [True, False, False]])


def test_weak_map_is_not_normalized_into_a_detection():
    rgb = np.full((4, 8, 3), 43, dtype=np.uint8)
    heat = np.linspace(.11, .49, 32).reshape(4, 8)
    mask, count = pixel_mask(heat, .5)
    assert count == 0
    np.testing.assert_array_equal(np.asarray(marked_image(rgb, mask)), rgb)
