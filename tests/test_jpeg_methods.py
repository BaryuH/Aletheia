"""Steps 2-6 of jpeg_struct, checked on synthetic forgeries whose history we control."""

from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from aletheia.analyzers.jpeg_struct.analyzer import JpegStructAnalyzer
from aletheia.analyzers.jpeg_struct.bitstream import standard_table
from aletheia.analyzers.jpeg_struct.dct import C, dct2, from_blocks, idct2, recompress, to_blocks
from aletheia.analyzers.jpeg_struct.double_quant import find_period
from aletheia.core.io import decode_image

SIZE = 384
MASK = np.zeros((SIZE, SIZE), bool)
MASK[128:256, 136:264] = True  # aligned with the 8x8 grid


def texture(seed: int) -> np.ndarray:
    """Smooth noise plus slow waves: DCT statistics close enough to a photograph."""
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, 1, (SIZE + 8, SIZE + 8))
    kernel = np.ones(5) / 5
    for axis in (0, 1):
        noise = np.apply_along_axis(lambda v: np.convolve(v, kernel, "same"), axis, noise)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    gray = 128 + 45 * noise[4:-4, 4:-4] / noise.std() + 30 * np.sin(xx / 37) + 20 * np.cos(yy / 23)
    return np.clip(np.stack([gray, gray * 0.9 + 10, gray * 0.8 + 20], -1), 0, 255).astype(np.uint8)


def jpeg(pixels: np.ndarray, quality: int) -> bytes:
    stream = BytesIO()
    Image.fromarray(pixels).save(stream, format="JPEG", quality=quality)
    return stream.getvalue()


def decoded(pixels: np.ndarray, quality: int) -> np.ndarray:
    return np.asarray(Image.open(BytesIO(jpeg(pixels, quality))).convert("RGB"))


def forge(host: np.ndarray, patch: np.ndarray, final_quality: int = 90):
    composite = host.copy()
    composite[MASK] = patch[MASK]
    return JpegStructAnalyzer().analyze(decode_image(jpeg(composite, final_quality)))


# Step 2: DCT and quantization

def test_dct_is_orthonormal_and_invertible():
    assert np.allclose(C @ C.T, np.eye(8))
    blocks = np.random.default_rng(0).uniform(-128, 127, (3, 4, 8, 8))
    assert np.allclose(idct2(dct2(blocks)), blocks)
    assert np.array_equal(from_blocks(to_blocks(np.arange(256.0).reshape(16, 16))),
                          np.arange(256.0).reshape(16, 16))


def test_dc_of_a_flat_block_is_eight_times_its_offset():
    assert dct2(np.full((8, 8), 10.0))[0, 0] == pytest.approx(80)


@pytest.mark.parametrize("quality", [50, 75, 90])
def test_simulated_recompression_matches_libjpeg(quality):
    gray = texture(3)[:, :, 0]
    stream = BytesIO()
    Image.fromarray(gray, "L").save(stream, format="JPEG", quality=quality)
    reference = np.asarray(Image.open(stream)).astype(float)
    assert np.abs(recompress(gray.astype(float), standard_table(quality)) - reference).mean() < 0.5


# Step 5 building block: the periodic histogram from the worked example

def test_period_of_double_quantization_is_found():
    x = np.random.default_rng(0).laplace(0, 25, 50_000)
    levels = np.abs(np.rint(np.rint(x / 5) * 5 / 2)).astype(int)  # q1 = 5, then q2 = 2
    hist = np.bincount(levels)[:40].astype(float)
    assert find_period(hist) == (5, pytest.approx(1.0))
    single = np.abs(np.rint(x / 2)).astype(int)
    assert find_period(np.bincount(single)[:40].astype(float))[1] < 0.6


# Steps 3-6 on forgeries

def test_single_compression_is_not_called_recompressed():
    result = forge(texture(1), texture(1))
    assert result.details["recompressed"] is False
    assert result.details["double_quant"]["score"] is None
    assert result.details["estimated_quality"] == 90 and result.details["standard_table"]


def test_double_quantization_localizes_a_patch_missing_the_first_compression():
    result = forge(decoded(texture(1), 60), texture(2))
    assert result.details["recompressed"] is True
    assert result.details["double_quant"]["periods"]["1,0"] == 5  # 10 / gcd(10, 2)
    assert result.heatmap.shape == (SIZE, SIZE)
    assert result.heatmap[MASK].mean() > 2 * result.heatmap[~MASK].mean()


def test_ghost_finds_the_quality_the_patch_was_saved_at():
    analyzer = JpegStructAnalyzer(methods=("ghost",), name="jpeg_ghost")
    composite = texture(1)
    composite[MASK] = decoded(texture(2), 60)[MASK]
    result = analyzer.analyze(decode_image(jpeg(composite, 90)))
    assert result.analyzer == "jpeg_ghost"
    assert result.details["ghost"]["ghost_quality"] == 60
    assert result.heatmap[MASK].mean() > 3 * result.heatmap[~MASK].mean()
    authentic = analyzer.analyze(decode_image(jpeg(texture(1), 90)))
    assert result.score > authentic.score


def test_ela_returns_a_map_of_the_right_size():
    result = JpegStructAnalyzer(methods=("ela",)).analyze(decode_image(jpeg(texture(1)[:100, :150], 80)))
    assert result.heatmap.shape == (100, 150)
    assert 0 <= result.score <= 1


def test_abstains_without_a_jpeg_bitstream():
    stream = BytesIO()
    Image.fromarray(texture(1)).save(stream, format="PNG")
    result = JpegStructAnalyzer().analyze(decode_image(stream.getvalue()))
    assert result.score is None and result.heatmap is None
    assert result.details["status"] == "no_jpeg_bitstream"


def test_rejects_unknown_methods():
    with pytest.raises(ValueError):
        JpegStructAnalyzer(methods=("magic",))
