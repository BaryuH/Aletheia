"""Regression cases for bounded Block-DCT extraction and neighbor comparisons."""

import numpy as np
import pytest
from numpy.lib.stride_tricks import sliding_window_view

from aletheia.analyzers.copymove_noise import block_dct
from aletheia.analyzers.copymove_noise.common import box_mean, gaussian_blur, to_luma


@pytest.mark.parametrize("active_centers", [None, 1, 2], ids=["mixed", "singleton", "separate-strips"])
def test_features_match_full_grid(monkeypatch, active_centers):
    rng = np.random.default_rng(31)
    rgb = rng.integers(0, 256, (52, 61, 3), dtype=np.uint8)
    rgb[:15] = 42  # Some blocks fail variance even when their Laplacian center passes.
    luma = to_luma(rgb)
    stride = 3
    lap = rng.uniform(0, 4, luma.shape)
    if active_centers is not None:
        lap.fill(0)
        for y, x in [(8, 1), (14, 17)][:active_centers]:
            lap[4 + y * stride, 4 + x * stride] = 3

    # Small, independent full-grid reference: flatten once, then filter and transform.
    windows = sliding_window_view(gaussian_blur(luma, sigma=0.7), (8, 8))[::stride, ::stride]
    gh, gw = windows.shape[:2]
    blocks = windows.reshape(-1, 8, 8)
    centers = np.s_[4:4 + gh * stride:stride, 4:4 + gw * stride:stride]
    active = np.flatnonzero((blocks.var(axis=(1, 2)) >= 35) & (lap[centers].ravel() >= 2))
    if active.size == 1:  # The detector needs at least one pair globally, not per strip.
        active = active[:0]
    expected_coords = np.column_stack(np.unravel_index(active, (gh, gw)))
    c = block_dct.dct_matrix()
    dct = (c @ (blocks[active] - 128)) @ c.T
    zr, zc = block_dct.zigzag_indices()
    expected_features = dct[:, zr, zc]
    expected_means = np.column_stack([box_mean(rgb[..., ch], 4)[centers].ravel()[active] for ch in range(3)])

    monkeypatch.setattr(block_dct, "_BLOCKS_PER_BATCH", 2 * gw)  # includes a partial last strip
    features, quantized, means, coords, grid = block_dct.extract_dct_features(luma, rgb, lap, stride=stride)
    assert grid == (gh, gw)
    np.testing.assert_array_equal(coords, expected_coords)
    np.testing.assert_allclose(features, expected_features, rtol=0, atol=1e-12)
    np.testing.assert_array_equal(quantized, np.rint(expected_features / block_dct._Q_STEPS))
    np.testing.assert_array_equal(means, expected_means)


def test_translated_copy_crossing_strips_matches_original_prediction(monkeypatch):
    rgb = np.random.default_rng(27).integers(0, 256, (417, 229, 3), dtype=np.uint8)
    rgb[219:415, 1:197] = rgb[5:201, 15:211]
    # 111 blocks per row: both regions cross strips, and the winning bin is large
    # enough to exercise the original every-second-pair sampling across sort batches.
    monkeypatch.setattr(block_dct, "_BLOCKS_PER_BATCH", 559)
    result = block_dct.block_dct_detect(rgb)

    # Recorded with the original full-grid implementation on the same image.
    assert result.details["dominant_shift"] == (214, -14)
    assert result.details["candidate_pairs"] == 8814
    assert result.details["dominant_pairs"] == 4407
    assert result.details["confirmed_pixels"] == 71216
    assert result.score == pytest.approx(0.9875201064950913)
    assert result.heatmap[20, 90] > 0.99 and result.heatmap[234, 76] > 0.99
    assert result.heatmap[209, 115] == 0
