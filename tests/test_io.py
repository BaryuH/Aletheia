from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from aletheia.core import io


def test_original_jpeg_bytes_and_stored_orientation(tmp_path):
    path = tmp_path / 'evidence.jpg'
    exif = Image.Exif()
    exif[274] = 6
    Image.new('RGB', (3, 2), 'red').save(path, exif=exif)
    evidence = io.load_image(path)
    assert evidence.raw_bytes == path.read_bytes()
    assert evidence.rgb.shape == (2, 3, 3)
    assert not evidence.rgb.flags.writeable
    assert evidence.rgb[0, 0, 0] > 250


def test_mask_preserves_small_foreground_values(tmp_path):
    path = tmp_path / 'mask.png'
    Image.fromarray(np.array([[0, 1, 255]], dtype=np.uint8)).save(path)
    np.testing.assert_array_equal(io.load_mask(path, (1, 3)), [[False, True, True]])
    with pytest.raises(ValueError, match='dimensions'):
        io.load_mask(path, (3, 1))


def test_uncompressed_netpbm_pair(tmp_path):
    image = tmp_path / 'source.ppm'
    mask = tmp_path / 'mask.pgm'
    image.write_bytes(b'P6\n2 1\n255\n\x01\x02\x03\x04\x05\x06')
    mask.write_bytes(b'P5\n2 1\n255\n\x00\xff')
    np.testing.assert_array_equal(io.load_image(image).rgb, [[[1, 2, 3], [4, 5, 6]]])
    np.testing.assert_array_equal(io.load_mask(mask, (1, 2)), [[False, True]])


def test_decode_limits_and_corrupt_input(monkeypatch):
    with pytest.raises(OSError):
        io.decode_image(b'not an image')
    buffer = BytesIO()
    Image.new('RGB', (2, 2)).save(buffer, format='PNG')
    monkeypatch.setattr(io, 'MAX_PIXELS', 3)
    with pytest.raises(ValueError, match='pixels'):
        io.decode_image(buffer.getvalue())
    monkeypatch.setattr(io, 'MAX_BYTES', 4)
    with pytest.raises(ValueError, match='bytes'):
        io.decode_image(buffer.getvalue())
