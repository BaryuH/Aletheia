"""Unit and synthetic forensic tests for copymove_noise (Block-DCT, PatchMatch, SIFT+RANSAC, DWT, CFA)."""

from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from aletheia.analyzers.copymove_noise import patchmatch
from aletheia.analyzers.copymove_noise.analyzer import CopyMoveNoiseAnalyzer
from aletheia.analyzers.copymove_noise.block_dct import dct_matrix
from aletheia.analyzers.copymove_noise.common import box_mean, gaussian_blur
from aletheia.analyzers.copymove_noise.dwt_noise import DB4_HIGH
from aletheia.analyzers.copymove_noise.patchmatch import zernike_basis
from aletheia.core.io import LoadedImage, decode_image

SIZE = 320


def to_loaded_png(rgb: np.ndarray) -> LoadedImage:
    buf = BytesIO()
    Image.fromarray(rgb.astype(np.uint8), mode="RGB").save(buf, format="PNG")
    return decode_image(buf.getvalue())


def rich_scene(seed: int = 7, size: int = SIZE) -> np.ndarray:
    """Non-periodic, multi-scale textured RGB scene with corners, blobs, and color variation."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    # Smooth color backdrop so every location has distinct luminance + chroma context.
    r = 115 + 30 * np.sin(xx / 43.0 + 0.3) + 25 * np.cos(yy / 51.0)
    g = 120 + 25 * np.cos((xx + yy) / 67.0) + 20 * np.sin(yy / 39.0)
    b = 110 + 30 * np.sin((xx - yy) / 59.0) + 20 * np.cos(xx / 47.0)
    # Multi-scale band-pass texture gives rich DCT, Zernike, and DoG keypoints without repetition.
    tex_coarse = gaussian_blur(rng.normal(0, 1, (size, size)), 3.2)
    tex_fine = gaussian_blur(rng.normal(0, 1, (size, size)), 1.3)
    tex = 38.0 * (tex_coarse / (tex_coarse.std() + 1e-6)) + 22.0 * (tex_fine / (tex_fine.std() + 1e-6))
    # Scatter distinct local blobs so SIFT detects strong, uniquely identifiable corners everywhere.
    for _ in range(90):
        cy = int(rng.integers(12, size - 12))
        cx = int(rng.integers(12, size - 12))
        rad = float(rng.uniform(3.0, 9.0))
        amp = float(rng.choice([-55.0, 55.0]))
        y0, y1 = max(0, cy - 18), min(size, cy + 19)
        x0, x1 = max(0, cx - 18), min(size, cx + 19)
        dy = yy[y0:y1, x0:x1] - cy
        dx = xx[y0:y1, x0:x1] - cx
        blob = amp * np.exp(-(dx * dx + dy * dy) / (2.0 * rad * rad))
        tex[y0:y1, x0:x1] += blob
    rgb = np.stack([r + tex, g + 0.9 * tex, b + 0.8 * tex], axis=-1)
    return np.clip(np.rint(rgb), 0, 255).astype(np.uint8)


def paste_transformed(
    scene: np.ndarray,
    src_box: tuple[int, int, int, int],
    dst_center: tuple[int, int],
    *,
    angle_deg: float = 0.0,
    scale: float = 1.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Copy a circular patch from src_box, rotate/scale via Pillow, and paste at dst_center.

    Returns (forged_rgb, pair_mask) where pair_mask marks BOTH source and target (like CoMoFoD _B).
    """
    y0, x0, y1, x1 = src_box
    ph, pw = y1 - y0, x1 - x0
    patch = scene[y0:y1, x0:x1]
    yy, xx = np.mgrid[0:ph, 0:pw]
    cy, cx = (ph - 1) / 2.0, (pw - 1) / 2.0
    rad = min(ph, pw) / 2.0 - 2.0
    circle = ((yy - cy) ** 2 + (xx - cx) ** 2) <= (rad * rad)

    # Rotate + scale patch and its binary alpha mask together.
    new_w, new_h = max(8, int(round(pw * scale))), max(8, int(round(ph * scale)))
    pil_patch = Image.fromarray(patch).resize((new_w, new_h), Image.Resampling.BICUBIC)
    pil_alpha = Image.fromarray((circle * 255).astype(np.uint8), mode="L").resize(
        (new_w, new_h), Image.Resampling.NEAREST,
    )
    if angle_deg != 0.0:
        # PIL rotates counter-clockwise for positive angle_deg.
        pil_patch = pil_patch.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
        pil_alpha = pil_alpha.rotate(angle_deg, resample=Image.Resampling.NEAREST, expand=True)

    rot_patch = np.asarray(pil_patch)
    rot_mask = np.asarray(pil_alpha) > 127
    rh, rw = rot_patch.shape[:2]

    forged = scene.copy()
    pair_mask = np.zeros(scene.shape[:2], dtype=bool)
    pair_mask[y0:y1, x0:x1] |= circle

    dy0 = dst_center[0] - rh // 2
    dx0 = dst_center[1] - rw // 2
    region = forged[dy0:dy0 + rh, dx0:dx0 + rw]
    region[rot_mask] = rot_patch[rot_mask]
    pair_mask[dy0:dy0 + rh, dx0:dx0 + rw] |= rot_mask
    return forged, pair_mask


def repetitive_lattice_scene(size: int = SIZE, period: int = 40) -> np.ndarray:
    """Authentic control image: a regular periodic tile/brick grid (NO forgery)."""
    rng = np.random.default_rng(123)
    tile = rng.normal(0, 1, (period, period))
    tile = gaussian_blur(tile, 1.5)
    tile = 128 + 45 * tile / (tile.std() + 1e-6)
    # Add crisp grout lines around each tile like bricks or floor tiles.
    tile[:3, :] = 45.0
    tile[:, :3] = 45.0
    tiled = np.tile(tile, (size // period + 1, size // period + 1))[:size, :size]
    rgb = np.stack([tiled, tiled * 0.92 + 8, tiled * 0.85 + 15], axis=-1)
    return np.clip(np.rint(rgb), 0, 255).astype(np.uint8)


def bayer_demosaic_rggb(rgb: np.ndarray) -> np.ndarray:
    """Simulate a real camera Bayer RGGB Green-channel bilinear demosaicing trace."""
    out = rgb.astype(np.float64).copy()
    g = out[..., 1]
    # In RGGB, Green is directly acquired where (y + x) is odd, and interpolated where (y + x) is even.
    yy, xx = np.mgrid[0:g.shape[0], 0:g.shape[1]]
    interp_mask = ((yy + xx) & 1) == 0
    g_interp = g.copy()
    g_interp[1:-1, 1:-1] = 0.25 * (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:])
    out[..., 1] = np.where(interp_mask, g_interp, g)
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


# --- 1. Mathematical & scratch primitive verification ---


def test_dct_matrix_is_orthonormal():
    c = dct_matrix(8)
    assert np.allclose(c @ c.T, np.eye(8), atol=1e-12)


def test_zernike_magnitudes_are_rotation_invariant():
    basis, _ = zernike_basis(9)
    rng = np.random.default_rng(42)
    patch = rng.uniform(0, 255, (9, 9))
    m0 = np.abs(patch.ravel() @ basis)
    for k in (1, 2, 3):
        mk = np.abs(np.rot90(patch, k).ravel() @ basis)
        assert np.allclose(m0, mk, atol=1e-10)


def test_db4_highpass_is_unit_norm_with_four_vanishing_moments():
    assert np.linalg.norm(DB4_HIGH) == pytest.approx(1.0, abs=1e-10)
    k = np.arange(8, dtype=np.float64)
    for power in range(4):
        assert float(np.sum(DB4_HIGH * (k ** power))) == pytest.approx(0.0, abs=1e-10)


def test_box_mean_matches_direct_window_average():
    rng = np.random.default_rng(5)
    img = rng.uniform(0, 100, (30, 35))
    fast = box_mean(img, radius=2)
    assert fast[10, 12] == pytest.approx(img[8:13, 10:15].mean(), abs=1e-10)


# --- 2. Copy-move detection: translation, rotation, scaling, repetitive control ---


def test_authentic_scene_scores_low_across_copymove_methods():
    img = to_loaded_png(rich_scene(11))
    for method in ("block_dct", "patchmatch", "keypoint_ransac"):
        res = CopyMoveNoiseAnalyzer(methods=(method,)).analyze(img)
        assert res.heatmap.shape == (SIZE, SIZE)
        assert res.score < 0.25, f"{method} false-fired on authentic scene: {res.score}"


def test_translated_copymove_detected_and_localized_by_all_three():
    scene = rich_scene(21)
    forged, pair_mask = paste_transformed(scene, (36, 36, 120, 120), (226, 226))
    img = to_loaded_png(forged)
    for method in ("block_dct", "patchmatch", "keypoint_ransac"):
        res = CopyMoveNoiseAnalyzer(methods=(method,)).analyze(img)
        assert res.score > 0.5, f"{method} missed translated copy-move: {res.score}"
        assert res.heatmap[pair_mask].mean() > 3.0 * res.heatmap[~pair_mask].mean() + 0.05
    # Verify Block-DCT recovered the true displacement (~148 px, ~148 px).
    bd = CopyMoveNoiseAnalyzer(methods=("block_dct",)).analyze(img).details["block_dct"]
    dy, dx = bd["dominant_shift"]
    assert abs(dy - 148.0) <= 12.0 and abs(dx - 148.0) <= 12.0


@pytest.mark.parametrize(
    ("pairs", "endpoints"),
    [
        ([(0, 1)], {0, 1}),
        ([(0, 1), (1, 0)], {0, 1}),
        ([(0, 1), (1, 2)], {0, 1, 2}),
        ([(0, 1), (2, 3)], {0, 1, 2, 3}),
    ],
    ids=["one-pair", "reversed-pair", "shared-endpoint", "disjoint-pairs"],
)
def test_patchmatch_scores_unique_confirmed_support(monkeypatch, pairs, endpoints):
    tile = np.random.default_rng(123).integers(0, 256, size=(48, 48, 3), dtype=np.uint8)
    rgb = np.tile(tile, (2, 2, 1))
    origins = [(2, 2), (2, 18), (18, 18), (18, 2)]  # patch-grid coordinates

    def nearest_neighbors(feats, **kwargs):
        yy, xx = np.indices(feats.shape[:2])
        dist = np.full(feats.shape[:2], np.inf)
        for src, dst in pairs:
            y, x = origins[src]
            dy, dx = origins[dst]
            region = np.s_[y:y + 9, x:x + 9]
            yy[region] += dy - y
            xx[region] += dx - x
            dist[region] = 0
        return yy, xx, dist

    # Prescribe the exact pre-blur NCC support: 80 pixels at each verified endpoint.
    centers = [(24, 24), (24, 72), (72, 72), (72, 24)]

    def verify(luma, rgb_f, lap_e, T, src_xy, dst_xy, **kwargs):
        heatmap = np.zeros_like(luma)
        for points in (src_xy, dst_xy):
            x, y = points.mean(axis=0)
            cy, cx = min(centers, key=lambda c: (c[0] - y)**2 + (c[1] - x)**2)
            heatmap[cy - 4:cy + 4, cx - 5:cx + 5] = 0.6
        return heatmap, 160

    monkeypatch.setattr(patchmatch, "run_patchmatch", nearest_neighbors)
    monkeypatch.setattr(patchmatch, "verify_affine_pair_ncc", verify)
    result = patchmatch.patchmatch_detect(rgb)

    pixels = 80 * len(endpoints)
    assert result.details["kept_components"] == len(pairs)
    assert result.details["confirmed_pixels"] == pixels
    assert result.score == pytest.approx(pixels / (pixels + 900))
    for i, center in enumerate(centers):
        assert (result.heatmap[center] > 0.5) == (i in endpoints)


def test_rotated_copymove_breaks_block_dct_but_caught_by_patchmatch_and_sift():
    scene = rich_scene(31)
    forged, pair_mask = paste_transformed(scene, (36, 36, 126, 126), (225, 225), angle_deg=90.0)
    img = to_loaded_png(forged)

    res_dct = CopyMoveNoiseAnalyzer(methods=("block_dct",)).analyze(img)
    res_pm = CopyMoveNoiseAnalyzer(methods=("patchmatch",)).analyze(img)
    res_kp = CopyMoveNoiseAnalyzer(methods=("keypoint_ransac",)).analyze(img)

    # Known limitation of pure translation Block-DCT under 90-degree rotation.
    assert res_dct.score < 0.35
    # Rotation-invariant Zernike PatchMatch (with 1st-order affine propagation) catches it.
    assert res_pm.score > 0.5
    assert res_pm.heatmap[pair_mask].mean() > 2.5 * res_pm.heatmap[~pair_mask].mean()
    # Scratch SIFT + Similarity/Affine RANSAC catches it and recovers ~90 deg rotation.
    assert res_kp.score > 0.5
    assert res_kp.heatmap[pair_mask].mean() > 3.0 * res_kp.heatmap[~pair_mask].mean()
    est_angle = abs(res_kp.details["keypoint_ransac"]["transforms"][0]["angle_deg"])
    assert abs(est_angle - 90.0) < 10.0


def test_scaled_and_rotated_copymove_caught_by_sift_ransac():
    scene = rich_scene(41)
    forged, pair_mask = paste_transformed(scene, (30, 30, 124, 124), (220, 220), angle_deg=35.0, scale=1.25)
    img = to_loaded_png(forged)

    res_kp = CopyMoveNoiseAnalyzer(methods=("keypoint_ransac",)).analyze(img)
    assert res_kp.score > 0.5
    assert res_kp.heatmap[pair_mask].mean() > 2.5 * res_kp.heatmap[~pair_mask].mean()
    tf = res_kp.details["keypoint_ransac"]["transforms"][0]
    # Scale may be reported as s or 1/s depending on src->dst direction chosen by RANSAC.
    scale_err = min(abs(tf["scale"] - 1.25), abs(tf["scale"] - 0.80))
    assert scale_err < 0.12


def test_natural_repetitive_pattern_control_case():
    lattice = repetitive_lattice_scene()
    img = to_loaded_png(lattice)

    res_dct = CopyMoveNoiseAnalyzer(methods=("block_dct",)).analyze(img)
    res_kp = CopyMoveNoiseAnalyzer(methods=("keypoint_ransac",)).analyze(img)

    # Block-DCT detects multiple lattice shifts and flags repetitive_pattern_suspected.
    assert res_dct.details["block_dct"]["repetitive_pattern_suspected"] is True
    assert res_dct.score < 0.65
    # g2NN rejects ambiguous periodic keypoint matches cleanly.
    assert res_kp.score < 0.35


# --- 3. Sensor noise (DWT) and CFA demosaicing ---


def test_dwt_noise_localizes_noisy_or_blurred_splice():
    rng = np.random.default_rng(99)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float64)
    base = 128 + 30 * np.sin(xx / 40.0) + 25 * np.cos(yy / 35.0)
    # Authentic image has spatially uniform sensor noise (sigma = 2.5).
    auth_rgb = np.clip(np.stack([base] * 3, axis=-1) + rng.normal(0, 2.5, (SIZE, SIZE, 3)), 0, 255).astype(np.uint8)
    # Tampered image has a spliced region with much stronger noise (sigma = 14.0).
    tampered = auth_rgb.copy()
    mask = np.zeros((SIZE, SIZE), dtype=bool)
    mask[96:192, 112:208] = True
    noisy_patch = np.clip(
        np.stack([base] * 3, axis=-1) + rng.normal(0, 14.0, (SIZE, SIZE, 3)), 0, 255,
    ).astype(np.uint8)
    tampered[mask] = noisy_patch[mask]

    dwt = CopyMoveNoiseAnalyzer(methods=("dwt_noise",))
    res_auth = dwt.analyze(to_loaded_png(auth_rgb))
    res_tamp = dwt.analyze(to_loaded_png(tampered))
    assert res_tamp.score > res_auth.score + 0.2
    assert res_tamp.heatmap[mask].mean() > 3.0 * res_tamp.heatmap[~mask].mean()


def test_cfa_abstains_without_bayer_trace_and_localizes_cfa_disruption():
    rng = np.random.default_rng(77)
    base = np.clip(128 + rng.normal(0, 22.0, (SIZE, SIZE, 3)), 0, 255).astype(np.uint8)
    cfa = CopyMoveNoiseAnalyzer(methods=("cfa",))

    # Pure random noise has no Bayer checkerboard asymmetry -> honest abstention.
    res_no_cfa = cfa.analyze(to_loaded_png(base))
    assert res_no_cfa.score is None and res_no_cfa.heatmap is None
    assert res_no_cfa.details["cfa"]["cfa_present"] is False

    # Bayer-demosaiced image carries strong global CFA trace.
    camera_img = bayer_demosaic_rggb(base)
    res_auth = cfa.analyze(to_loaded_png(camera_img))
    assert res_auth.details["cfa"]["cfa_present"] is True
    assert res_auth.score is not None and res_auth.score < 0.3

    # Pasting a non-demosaiced (or phase-shifted) patch disrupts the local CFA log-ratio.
    tampered = camera_img.copy()
    mask = np.zeros((SIZE, SIZE), dtype=bool)
    mask[96:192, 96:192] = True
    tampered[mask] = base[mask]
    res_tamp = cfa.analyze(to_loaded_png(tampered))
    assert res_tamp.score > res_auth.score + 0.2
    assert res_tamp.heatmap[mask].mean() > 2.5 * res_tamp.heatmap[~mask].mean()


# --- 4. Analyzer contract & edge cases ---


def test_default_analyzer_returns_complete_result_and_abstains_on_tiny_image():
    analyzer = CopyMoveNoiseAnalyzer()
    tiny = to_loaded_png(np.full((24, 24, 3), 120, dtype=np.uint8))
    res_tiny = analyzer.analyze(tiny)
    assert res_tiny.score is None and res_tiny.heatmap is None
    assert res_tiny.details["status"] == "too_small"

    forged, pair_mask = paste_transformed(rich_scene(5), (36, 36, 120, 120), (220, 220))
    res = analyzer.analyze(to_loaded_png(forged))
    assert res.analyzer == "copymove_noise"
    assert res.details["status"] == "ok"
    assert 0.5 < res.score <= 1.0
    assert res.heatmap.shape == (SIZE, SIZE)
    assert res.heatmap[pair_mask].mean() > 2.0 * res.heatmap[~pair_mask].mean()
    for method in ("block_dct", "patchmatch", "keypoint_ransac", "dwt_noise", "cfa"):
        assert method in res.details


def test_rejects_unknown_method():
    with pytest.raises(ValueError):
        CopyMoveNoiseAnalyzer(methods=("unknown_algo",))
