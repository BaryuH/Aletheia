"""Public boundaries shared by the analyzer, fusion, benchmark and reporting owners."""

from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from aletheia.analyzers import create_analyzer, list_analyzers
from aletheia.attacks import apply_profile, list_profiles
from aletheia.core.base import BaseForensicAnalyzer
from aletheia.core.io import LoadedImage, decode_image
from aletheia.core.schema import ForensicResult, ImageSample
from aletheia.fusion import fuse
from aletheia.reporting import generate_pdf_report


@pytest.fixture
def image() -> LoadedImage:
    with BytesIO() as stream:
        Image.new("RGB", (3, 2), (35, 17, 8)).save(stream, format="JPEG")
        return decode_image(stream.getvalue())


def test_builtin_views_are_discoverable() -> None:
    assert {"jpeg_struct", "copymove_noise", "ai_deep"}.issubset(list_analyzers())


IMPLEMENTED = {"jpeg_struct", "copymove_noise"}  # remove a name from the stub check once its module works


@pytest.mark.parametrize("name", [n for n in list_analyzers() if n not in IMPLEMENTED])
def test_unconfigured_analyzer_returns_explicit_abstention(name: str, image: LoadedImage) -> None:
    analyzer = create_analyzer(name)
    assert isinstance(analyzer, BaseForensicAnalyzer)
    result = analyzer.analyze(image)
    assert isinstance(result, ForensicResult)
    assert result.analyzer == name
    assert result.score is None  # Zero would be evidence of authenticity.
    assert result.heatmap is None
    expected = "checkpoint_required" if name == "ai_deep" else "not_implemented"
    assert result.details["status"] == expected


@pytest.mark.parametrize("name", sorted(IMPLEMENTED))
def test_implemented_analyzer_honours_the_contract(name: str, image: LoadedImage) -> None:
    result = create_analyzer(name).analyze(image)
    assert isinstance(result, ForensicResult) and result.analyzer == name
    assert result.details["status"] != "not_implemented"
    if result.heatmap is not None:
        assert result.heatmap.shape == image.rgb.shape[:2]


def test_unknown_analyzer_never_falls_back() -> None:
    with pytest.raises(ValueError, match="no_such_analyzer"):
        create_analyzer("no_such_analyzer")


def test_baseline_preserves_encoded_and_decoded_input(image: LoadedImage) -> None:
    assert apply_profile("none", image) is image


PROFILES = (
    "jpeg_recompress", "social_resize", "screen_recapture", "gaussian_noise", "blur", "color_jitter"
)


@pytest.fixture
def patterned() -> Image.Image:
    y, x = np.indices((31, 53))
    pixels = np.stack((17 * x + 11 * y, 128 * ((x + y) % 2), 3 * x * y), axis=-1)
    return Image.fromarray(pixels.astype(np.uint8))


def _encoded(raster: Image.Image, fmt: str, **options) -> LoadedImage:
    with BytesIO() as stream:
        raster.save(stream, format=fmt, **options)
        return decode_image(stream.getvalue())


@pytest.mark.parametrize("profile", PROFILES)
@pytest.mark.parametrize("fmt", ("JPEG", "PNG", "TIFF"))
def test_profiles_return_deterministic_geometry_preserving_evidence(profile, fmt, patterned) -> None:
    assert profile in list_profiles()
    source = _encoded(patterned, fmt)
    result = apply_profile(profile, source)
    assert result.raw_bytes != source.raw_bytes
    assert result.raw_bytes == apply_profile(profile, source).raw_bytes
    with Image.open(BytesIO(result.raw_bytes)) as decoded:
        assert decoded.format == ("JPEG" if profile == "jpeg_recompress" or fmt == "JPEG" else "PNG")
        assert decoded.mode == "RGB" and decoded.size == patterned.size
        np.testing.assert_array_equal(result.rgb, np.asarray(decoded))
    assert np.any(result.rgb != source.rgb)


def test_noise_seed_depends_on_source_file_not_just_pixels(patterned) -> None:
    a = _encoded(patterned, "PNG", compress_level=0)
    b = _encoded(patterned, "PNG", compress_level=9)
    np.testing.assert_array_equal(a.rgb, b.rgb)
    assert np.any(apply_profile("gaussian_noise", a).rgb != apply_profile("gaussian_noise", b).rgb)


def test_unknown_profile_never_falls_back(image: LoadedImage) -> None:
    with pytest.raises(ValueError, match="no_such_profile"):
        apply_profile("no_such_profile", image)


@pytest.mark.parametrize(("scores", "expected", "count"), [
    ([], None, 0), ([None, None], None, 0), ([None, 0.0], 0.0, 1),
    ([0.8, None, 0.4], 0.6, 2), ([0.0, 0.5, 1.0], 0.5, 3),
])
def test_fusion_averages_only_available_scores(scores, expected, count) -> None:
    results = {str(i): ForensicResult(analyzer=str(i), score=s) for i, s in enumerate(scores)}
    result = fuse(results)
    assert result.analyzer == "fusion" and result.heatmap is None
    assert result.score == (None if expected is None else pytest.approx(expected))
    assert result.details["contributors"] == count


def test_report_stub_does_not_clobber_existing_output(tmp_path: Path) -> None:
    sample = ImageSample(sample_id="example", path=tmp_path / "example.jpg")
    output = tmp_path / "report.pdf"
    output.write_bytes(b"previous report")
    with pytest.raises(NotImplementedError):
        generate_pdf_report(sample, {}, output)
    assert output.read_bytes() == b"previous report"
