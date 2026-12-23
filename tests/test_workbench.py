import hashlib
import json
from io import BytesIO

import pytest
from PIL import Image

from app import workbench as wb
from aletheia.core.schema import ForensicResult


def encoded(fmt="PNG", size=(4, 3), **kwargs):
    with BytesIO() as buffer:
        Image.new("RGB", size).save(buffer, format=fmt, **kwargs)
        return buffer.getvalue()


def test_absent_default_is_optional_but_explicit_missing_checkpoint_is_an_error(tmp_path, monkeypatch):
    monkeypatch.setattr(wb, "ROOT", tmp_path)
    monkeypatch.delenv("ALETHEIA_AI_CHECKPOINT", raising=False)
    assert wb.load_ai() is None
    monkeypatch.setenv("ALETHEIA_AI_CHECKPOINT", str(tmp_path / "absent.pt"))
    with pytest.raises(ValueError, match="checkpoint"):
        wb.load_ai()


def test_wrong_sha_rejected_before_model_loading(tmp_path, monkeypatch):
    checkpoint = tmp_path / "untrusted.pt"
    checkpoint.write_bytes(b"not the frozen weights")
    monkeypatch.setenv("ALETHEIA_AI_CHECKPOINT", str(checkpoint))
    monkeypatch.setattr(wb.AIDeepAnalyzer, "from_checkpoint", lambda *a, **kw: pytest.fail("unverified load"))
    with pytest.raises(ValueError, match="SHA-256"):
        wb.load_ai()


def test_trusted_checkpoint_dependency_failure_does_not_disable_ai_silently(tmp_path, monkeypatch):
    checkpoint = tmp_path / "weights.pt"
    checkpoint.write_bytes(b"locally trusted test content")
    ref = tmp_path / "docs/fusion-e009/provenance.json"
    ref.parent.mkdir(parents=True)
    ref.write_text(json.dumps({"checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest()}))
    monkeypatch.setattr(wb, "ROOT", tmp_path)
    monkeypatch.setenv("ALETHEIA_AI_CHECKPOINT", str(checkpoint))

    def unavailable(path, *, device):
        assert path == checkpoint and device == "cpu"
        raise ImportError("torch")

    monkeypatch.setattr(wb.AIDeepAnalyzer, "from_checkpoint", unavailable)
    with pytest.raises(ValueError, match="torch"):
        wb.load_ai()


def test_exact_limits_admitted_without_resizing_and_no_evidence_is_not_zero(monkeypatch):
    raw = encoded(size=(8, 4))
    monkeypatch.setattr(wb, "MAX_UPLOAD_BYTES", len(raw))
    monkeypatch.setattr(wb, "MAX_DEMO_SIDE", 8)
    monkeypatch.setattr(wb, "MAX_DEMO_PIXELS", 32)
    image, results, fused, cut = wb.inspect_image(raw, None)
    assert image.raw_bytes == raw and image.rgb.shape == (4, 8, 3)
    assert {k: r.details['status'] for k, r in results.items()} == {
        "jpeg_struct": "no_jpeg_bitstream", "copymove_noise": "too_small", "ai_deep": "checkpoint_required",
    }
    assert fused.score is None and fused.details["contributors"] == 0
    assert cut == 0.24556186055968415  # Frozen AutoSplice without_ai.


def test_zero_score_contributes_to_mean_with_loaded_ai():
    steps = []

    class PositiveAI:
        name = "ai_deep"

        def analyze(self, image):
            assert steps[-1] == self.name
            return ForensicResult(analyzer=self.name, score=1.0)

    _, results, fused, cut = wb.inspect_image(encoded("JPEG", (32, 32)), PositiveAI(), steps.append)
    assert steps == ["jpeg_struct", "copymove_noise", "ai_deep"]
    assert results["jpeg_struct"].score == 0.0
    assert results["copymove_noise"].score is None
    assert fused.score == 0.5 and fused.details["contributors"] == 2
    assert cut == 0.48843583965189064  # Frozen AutoSplice with_ai.


@pytest.mark.parametrize(("limit", "maximum"), [("MAX_UPLOAD_BYTES", None), ("MAX_DEMO_SIDE", 7), ("MAX_DEMO_PIXELS", 31)])
def test_limits_checked_before_rgb_decode(limit, maximum, monkeypatch):
    raw = encoded(size=(8, 4))
    monkeypatch.setattr(wb, limit, len(raw) - 1 if maximum is None else maximum)
    monkeypatch.setattr(Image.Image, "convert", lambda *a, **kw: pytest.fail("decoded oversized input"))
    with pytest.raises(ValueError, match="giới hạn"):
        wb.inspect_image(raw, None)


def test_rejects_animated_png():
    raw = encoded(save_all=True, append_images=[Image.new("RGB", (4, 3), "red")])
    with pytest.raises(ValueError, match="một khung hình"):
        wb.inspect_image(raw, None)


@pytest.mark.parametrize("raw", [encoded("BMP"), b"\xff\xd8bad", encoded("PNG")[:-1], encoded("JPEG")[:-3]],
                         ids=["renamed-bmp", "bad-soi", "truncated-png", "truncated-jpeg"])
def test_rejects_other_formats_and_corrupt_input(raw):
    with pytest.raises(ValueError, match="JPEG|PNG"):
        wb.inspect_image(raw, None)
