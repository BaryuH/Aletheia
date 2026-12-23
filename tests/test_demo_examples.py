from io import BytesIO

import numpy as np
from PIL import Image

from app.examples import example_image


def _decode(edited):
    with Image.open(BytesIO(example_image(edited))) as image:
        assert image.format == 'JPEG' and image.mode == 'RGB'
        assert max(image.size) < 384
        return np.asarray(image)


def test_neighboring_asphalt_replaces_red_car_and_nothing_else():
    before, after = _decode(False), _decode(True)
    donor = np.s_[64:176, 104:168]
    car = np.s_[64:176, 184:248]
    np.testing.assert_array_equal(after[car], before[donor])
    changed = np.any(before != after, axis=2)
    changed[car] = False
    assert not changed.any()

    def red_pixels(patch):
        r, g, b = patch.astype(int).transpose(2, 0, 1)
        return np.count_nonzero((r > g + 40) & (r > b + 40))

    assert red_pixels(before[car]) > 500
    assert red_pixels(after[car]) == 0


def test_rerendering_has_no_random_drift():
    pair = tuple(example_image(edited) for edited in (False, True))
    example_image.cache_clear()
    assert tuple(example_image(edited) for edited in (True, False)) == pair[::-1]
