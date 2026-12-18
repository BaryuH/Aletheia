"""Minimal EXIF reader: the APP1 payload is "Exif\\0\\0" followed by a small TIFF file.

EXIF is easy to edit or strip, so these fields are context, never proof of tampering.
"""

HEADER = b"Exif\x00\x00"
EXIF_POINTER = 0x8769  # tag in the first directory holding the offset of a second one
TAGS = {
    0x010F: "Make", 0x0110: "Model", 0x0112: "Orientation", 0x0131: "Software",
    0x0132: "DateTime", 0x9003: "DateTimeOriginal", 0x9004: "DateTimeDigitized",
}
ASCII, SHORT, LONG = 2, 3, 4


def parse_exif(payload: bytes) -> dict[str, str | int]:
    """Return the known tags; a malformed block yields whatever could be read safely."""
    if not payload.startswith(HEADER):
        return {}
    tiff = payload[len(HEADER):]  # every offset below counts from here
    order = {b"II": "little", b"MM": "big"}.get(tiff[:2])
    if order is None or int.from_bytes(tiff[2:4], order) != 42:
        return {}
    first = _read_directory(tiff, int.from_bytes(tiff[4:8], order), order)
    pointer = first.pop(EXIF_POINTER, None)
    if isinstance(pointer, int):
        first |= _read_directory(tiff, pointer, order)
    return {TAGS[tag]: value for tag, value in first.items() if tag in TAGS}


def _read_directory(tiff: bytes, offset: int, order: str) -> dict[int, str | int]:
    """Directory = 2-byte count + 12-byte entries: tag(2) type(2) count(4) value-or-offset(4)."""
    found = {}
    for i in range(int.from_bytes(tiff[offset:offset + 2], order)):
        entry = tiff[offset + 2 + 12 * i:offset + 14 + 12 * i]
        if len(entry) < 12:
            break
        tag = int.from_bytes(entry[0:2], order)
        kind = int.from_bytes(entry[2:4], order)
        count = int.from_bytes(entry[4:8], order)
        if kind == ASCII:
            # Up to 4 bytes are stored in the entry itself, longer text elsewhere.
            start = int.from_bytes(entry[8:12], order)
            text = entry[8:8 + count] if count <= 4 else tiff[start:start + count]
            found[tag] = text.split(b"\x00")[0].decode("ascii", "replace").strip()
        elif kind == SHORT and count == 1:
            found[tag] = int.from_bytes(entry[8:10], order)
        elif kind == LONG and count == 1:
            found[tag] = int.from_bytes(entry[8:12], order)
    return found
