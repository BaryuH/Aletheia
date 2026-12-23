"""Original, locally rendered illustrations for the forensic workbench."""

from functools import lru_cache
from io import BytesIO

import numpy as np
from PIL import Image, ImageDraw


_SIZE = (352, 256)


def _parking_lot() -> Image.Image:
    rng = np.random.default_rng(731)
    width, height = _SIZE
    grain = rng.normal(0, 6, (height, width)).astype(np.int16)
    patches = Image.fromarray(rng.integers(0, 19, (12, 18), dtype=np.uint8))
    grain += np.asarray(patches.resize(_SIZE, Image.Resampling.BICUBIC)).astype(np.int16) - 9
    pavement = np.clip(grain[..., None] + [56, 65, 71], 0, 255).astype(np.uint8)
    scene = Image.fromarray(pavement)
    d = ImageDraw.Draw(scene)

    # A planted median, edged with jointed concrete and a narrow cast shadow.
    d.rectangle((0, 0, width, 36), fill='#334043')
    d.rectangle((0, 0, width, 33), fill='#aaa48c')
    d.line((0, 32, width, 32), fill='#d3c9aa')
    d.rectangle((0, 0, width, 22), fill='#45594c')
    for x in range(19, width, 60):
        d.line((x, 24, x - 1, 31), fill='#767c6f')
    for x, y in ((5, 3), (31, -4), (78, 5), (163, -5), (200, 5), (296, 2), (329, -2)):
        for dx, dy, r, color in ((3, 4, 12, '#364c44'), (-4, 0, 11, '#638367'),
                                (4, -1, 10, '#769175'), (-3, -4, 8, '#92a781')):
            d.ellipse((x + dx - r, y + dy - r, x + dx + r, y + dy + r), fill=color)

    # Four stalls open onto a one-way lane. Wheel stops repeat; asphalt does not.
    for x in range(16, width, 80):
        d.line((x, 40, x, 182), fill='#d4cdb8', width=3)
        for y in rng.integers(43, 181, 9):
            d.point((x + 1, int(y)), fill='#717573')
    for x in range(56, width, 80):
        d.rounded_rectangle((x - 18, 48, x + 19, 55), 2, fill='#313b3f')
        d.rounded_rectangle((x - 19, 46, x + 18, 52), 2, fill='#d7b874')
        d.line((x - 16, 47, x + 15, 47), fill='#e9cf94')
    d.line([(116, 108), (122, 112), (124, 117), (134, 120), (140, 126)], fill='#283337')
    d.line([(124, 117), (122, 121), (114, 125)], fill='#2c3539')
    d.line([(260, 201), (273, 208), (286, 207), (299, 213), (305, 212)], fill='#2a3437')
    for x in range(-12, width, 49):
        d.rectangle((x, 242, x + 23, 244), fill='#bc9c62')
    d.polygon([(78, 208), (105, 208), (105, 203), (119, 212), (105, 221),
               (105, 216), (78, 216)], fill='#d0c9b1')
    return scene


def _park_car(scene: Image.Image) -> None:
    d = ImageDraw.Draw(scene)
    d.rounded_rectangle((196, 75, 241, 163), 13, fill='#293338')  # shadow falls southeast
    for x in (194, 233):
        for y in (85, 137):
            d.rounded_rectangle((x, y, x + 5, y + 14), 2, fill='#222b2f')
    d.rounded_rectangle((196, 69, 236, 159), 12, fill='#942e34', outline='#682d33')
    d.rounded_rectangle((198, 70, 233, 155), 10, fill='#d9564a')
    d.line((201, 87, 201, 79, 204, 76), fill='#ed8270', width=2)
    d.line((231, 78, 231, 89), fill='#b2403d')
    d.polygon([(200, 91), (232, 91), (229, 108), (203, 108)], fill='#334853')
    d.polygon([(202, 93), (221, 93), (208, 104), (204, 104)], fill='#73949b')
    d.rounded_rectangle((190, 99, 198, 103), 2, fill='#bb453e')
    d.rounded_rectangle((234, 99, 241, 103), 2, fill='#bb453e')
    d.rounded_rectangle((201, 107, 231, 134), 4, fill='#e06855')
    d.line((203, 112, 203, 129), fill='#f38973')
    d.polygon([(204, 135), (228, 135), (232, 145), (200, 145)], fill='#40555d')
    d.line((203, 143, 228, 143), fill='#6e8487')
    for x in (200, 226):
        d.line((x, 75, x + 5, 74), fill='#f5e4b3', width=2)
        d.line((x, 152, x + 5, 153), fill='#9c3030', width=2)
    d.line((211, 155, 220, 155), fill='#e3c9a8', width=2)


@lru_cache(maxsize=2)
def example_image(edited: bool) -> bytes:
    """Return a JPEG of the illustrated lot, optionally with the red car cloned out."""
    scene = _parking_lot()
    _park_car(scene)
    if edited:
        # Adjacent bay, same depth; aligned to JPEG blocks so the rest decodes identically.
        scene.paste(scene.crop((104, 64, 168, 176)), (184, 64))
    buffer = BytesIO()
    scene.save(buffer, format='JPEG', quality=92, subsampling=0)
    return buffer.getvalue()
