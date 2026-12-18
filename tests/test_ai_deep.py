import pytest


def test_srm_only_ignores_a_uniform_brightness_offset():
    torch = pytest.importorskip("torch")
    from aletheia.analyzers.ai_deep.model import SegmentationModel

    torch.manual_seed(42)
    model = SegmentationModel("srm").eval()
    rgb = torch.rand(1, 3, 16, 16) * 0.5 + 0.1
    with torch.inference_mode():
        torch.testing.assert_close(model(rgb), model(rgb + 0.25), atol=1e-4, rtol=1e-3)
