"""Pillow is the independent reference for the hand-written JPEG and EXIF readers."""

from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from aletheia.analyzers.jpeg_struct.bitstream import (
    APP1, DQT, SOF, estimate_quality, is_jpeg, parse_dqt, parse_sof, read_segments, zigzag_order,
)
from aletheia.analyzers.jpeg_struct.exif import parse_exif


def encode(**options) -> bytes:
    pixels = np.random.default_rng(0).integers(0, 256, (40, 56, 3), dtype=np.uint8)
    stream = BytesIO()
    Image.fromarray(pixels).save(stream, **{"format": "JPEG", **options})
    return stream.getvalue()


def tables_of(raw: bytes) -> dict[int, np.ndarray]:
    tables = {}
    for segment in read_segments(raw):
        if segment.marker == DQT:
            tables |= parse_dqt(segment.payload)
    return tables


def test_zigzag_starts_at_dc_and_visits_every_cell():
    assert zigzag_order()[:6] == [(0, 0), (0, 1), (1, 0), (2, 0), (1, 1), (0, 2)]
    assert len(set(zigzag_order())) == 64


@pytest.mark.parametrize("options", [{}, {"progressive": True}, {"restart_marker_blocks": 2}])
def test_tables_and_frame_match_pillow(options):
    raw = encode(quality=83, subsampling=2, **options)
    with Image.open(BytesIO(raw)) as reference:
        expected = reference.quantization
    tables = tables_of(raw)
    assert tables.keys() == expected.keys()
    for key, values in expected.items():
        assert tables[key].ravel().tolist() == list(values)
    segments = read_segments(raw)
    frame = parse_sof(next(s for s in segments if s.marker in SOF))
    assert (frame.height, frame.width) == (40, 56)
    assert frame.progressive == bool(options.get("progressive"))
    assert [(c.h, c.v) for c in frame.components] == [(2, 2), (1, 1), (1, 1)]
    assert segments[-1].name == "EOI"


def test_sixteen_bit_table():
    values = list(range(300, 364))
    payload = bytes([0x12]) + b"".join(v.to_bytes(2, "big") for v in values)
    table = parse_dqt(payload)[2]
    assert [table[cell] for cell in zigzag_order()] == values


@pytest.mark.parametrize("quality", range(1, 101))
def test_standard_quality_is_recovered_exactly(quality):
    assert estimate_quality(tables_of(encode(quality=quality))[0]) == (quality, 0.0)


def test_exif_fields():
    exif = Image.Exif()
    exif[0x0131] = "Adobe Photoshop"
    exif[0x0112] = 6
    exif.get_ifd(0x8769)[0x9003] = "2024:01:02 03:04:05"
    raw = encode(exif=exif)
    payload = next(s.payload for s in read_segments(raw) if s.marker == APP1)
    assert parse_exif(payload) == {
        "Software": "Adobe Photoshop", "Orientation": 6, "DateTimeOriginal": "2024:01:02 03:04:05",
    }
    assert parse_exif(b"http://ns.adobe.com/xap/1.0/\x00") == {}


def test_non_jpeg_and_truncated_files_are_rejected():
    png = encode(format="PNG")
    assert not is_jpeg(png)
    with pytest.raises(ValueError, match="not a JPEG"):
        read_segments(png)
    with pytest.raises(ValueError):
        read_segments(encode()[:-2])
