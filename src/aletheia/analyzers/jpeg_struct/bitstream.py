"""JPEG file structure read directly from the original bytes, without an image library.

A JPEG file is a list of segments: FF <marker> [2-byte length] [payload].
Only SOS is followed by extra data (the compressed pixels), which has no length field.
"""

from dataclasses import dataclass

import numpy as np

SOI, EOI, SOS, DQT, APP1 = 0xD8, 0xD9, 0xDA, 0xDB, 0xE1
RESTART = range(0xD0, 0xD8)
# C4 (Huffman tables), C8 (reserved) and CC (arithmetic coding) are not frame headers.
SOF = set(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}
NAMES = {SOI: "SOI", EOI: "EOI", SOS: "SOS", DQT: "DQT", 0xC4: "DHT", 0xDD: "DRI", 0xFE: "COM"}

# Annex K.1 of the JPEG standard: luminance table at quality 50, in natural (row, column) order.
STANDARD_LUMA = np.array([
    [16, 11, 10, 16, 24, 40, 51, 61],
    [12, 12, 14, 19, 26, 58, 60, 55],
    [14, 13, 16, 24, 40, 57, 69, 56],
    [14, 17, 22, 29, 51, 87, 80, 62],
    [18, 22, 37, 56, 68, 109, 103, 77],
    [24, 35, 55, 64, 81, 104, 113, 92],
    [49, 64, 78, 87, 103, 121, 120, 101],
    [72, 92, 95, 98, 112, 100, 103, 99],
])


@dataclass(frozen=True)
class Segment:
    marker: int
    offset: int  # position of the marker's FF byte in the file
    payload: bytes

    @property
    def name(self) -> str:
        if 0xE0 <= self.marker <= 0xEF:
            return f"APP{self.marker - 0xE0}"
        if self.marker in SOF:
            return f"SOF{self.marker - 0xC0}"
        return NAMES.get(self.marker, f"0x{self.marker:02X}")


@dataclass(frozen=True)
class Component:
    id: int
    h: int  # horizontal sampling factor
    v: int  # vertical sampling factor
    table_id: int  # which DQT table quantized this component


@dataclass(frozen=True)
class Frame:
    progressive: bool
    precision: int
    height: int
    width: int
    components: tuple[Component, ...]


def is_jpeg(raw: bytes) -> bool:
    """Decide from content, not from the file extension."""
    return raw[:3] == b"\xff\xd8\xff"


def read_segments(raw: bytes) -> list[Segment]:
    """Walk the file from SOI to EOI."""
    if not is_jpeg(raw):
        raise ValueError("not a JPEG bitstream")
    segments = [Segment(SOI, 0, b"")]
    pos = 2
    while pos < len(raw):
        if raw[pos] != 0xFF:
            raise ValueError(f"expected a marker at byte {pos}")
        start = pos
        while pos < len(raw) and raw[pos] == 0xFF:  # FF may be repeated as padding
            pos += 1
        if pos == len(raw):
            break
        marker = raw[pos]
        pos += 1
        if marker == EOI:
            segments.append(Segment(EOI, start, b""))
            return segments
        # The 2-byte big-endian length counts itself but not the marker.
        length = int.from_bytes(raw[pos:pos + 2], "big")
        if length < 2 or pos + length > len(raw):
            raise ValueError(f"truncated segment at byte {start}")
        segments.append(Segment(marker, start, raw[pos + 2:pos + length]))
        pos += length
        if marker == SOS:
            pos = _skip_scan(raw, pos)
    raise ValueError("JPEG ends without EOI")


def _skip_scan(raw: bytes, pos: int) -> int:
    """Return the position of the first real marker after the compressed pixels.

    Inside a scan a data byte FF is written FF 00, and FF D0..D7 are restart markers.
    """
    while True:
        pos = raw.find(b"\xff", pos)
        if pos < 0 or pos + 1 >= len(raw):
            return len(raw)
        if raw[pos + 1] != 0 and raw[pos + 1] not in RESTART:
            return pos
        pos += 2


def zigzag_order() -> list[tuple[int, int]]:
    """(row, column) of the 64 coefficients, from low to high frequency."""
    cells = [(r, c) for r in range(8) for c in range(8)]
    # r + c is the anti-diagonal; odd diagonals run downwards, even ones upwards.
    return sorted(cells, key=lambda rc: (rc[0] + rc[1], rc[0] if (rc[0] + rc[1]) % 2 else rc[1]))


def parse_dqt(payload: bytes) -> dict[int, np.ndarray]:
    """One DQT segment may hold several tables: [precision:4 bits | id:4 bits] + 64 values."""
    tables = {}
    pos = 0
    while pos < len(payload):
        precision, table_id = payload[pos] >> 4, payload[pos] & 0x0F
        if precision > 1:
            raise ValueError("invalid DQT precision")
        size = 2 if precision else 1
        values = payload[pos + 1:pos + 1 + 64 * size]
        if len(values) != 64 * size:
            raise ValueError("truncated DQT table")
        table = np.zeros((8, 8), dtype=np.int32)
        for i, (row, col) in enumerate(zigzag_order()):
            table[row, col] = int.from_bytes(values[i * size:(i + 1) * size], "big")
        tables[table_id] = table
        pos += 1 + 64 * size
    return tables


def parse_sof(segment: Segment) -> Frame:
    p = segment.payload
    if len(p) < 6 or len(p) < 6 + 3 * p[5]:
        raise ValueError("truncated frame header")
    components = tuple(
        Component(id=p[i], h=p[i + 1] >> 4, v=p[i + 1] & 0x0F, table_id=p[i + 2])
        for i in range(6, 6 + 3 * p[5], 3)
    )
    return Frame(progressive=segment.marker in (0xC2, 0xC6, 0xCA, 0xCE), precision=p[0],
                 height=int.from_bytes(p[1:3], "big"), width=int.from_bytes(p[3:5], "big"),
                 components=components)


def standard_table(quality: int) -> np.ndarray:
    """The libjpeg rule that turns a quality 1..100 into a luminance table."""
    scale = 5000 // quality if quality < 50 else 200 - 2 * quality
    return np.clip((STANDARD_LUMA * scale + 50) // 100, 1, 255)


def estimate_quality(table: np.ndarray) -> tuple[int, float]:
    """Closest libjpeg quality and its mean absolute error.

    Error 0 means a standard table. A larger error means a custom table (common in
    cameras and Photoshop), so the quality is only an approximation.
    """
    errors = [float(np.abs(standard_table(q) - table).mean()) for q in range(1, 101)]
    best = int(np.argmin(errors))
    return best + 1, errors[best]
