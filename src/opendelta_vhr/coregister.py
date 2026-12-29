# SPDX-License-Identifier: GPL-3.0-or-later
"""Sub-pixel phase-correlation coregistration (AROSICS mathematical principle) & PEC-PCD (ET-CQDG) audit.

Uses FFT phase correlation with Hanning windowing, sub-pixel parabolic peak refinement,
and multi-tile local tie-point residual analysis to measure real planimetric RMSE/CE90
as relative positional adherence to the Sentinel-2 L2A reference frame (multitemporal
consistency under Brazil's ET-CQDG / PEC-PCD thresholds).

Absolute cartographic certification at ET-CQDG 1:10.000 requires GNSS/IBGE (RBMC)
ground control points during state OEMA homologation.

NEVER fabricates synthetic pixels (no SEN2SR) and NEVER claims Class A 1:10.000 without proof.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
from rasterio.transform import Affine
from scipy.ndimage import sobel


# ET-CQDG (DSG / Exército Brasileiro) Planimetric PEC-PCD thresholds:
# (PEC_90_m, EM_RMSE_m) per scale and class.
PEC_PCD_PLANIMETRIC_TABLE: dict[str, dict[str, tuple[float, float]]] = {
    "1:10.000": {
        "A": (2.8, 1.7),
        "B": (5.0, 3.0),
        "C": (8.0, 5.0),
        "D": (10.0, 6.0),
    },
    "1:25.000": {
        "A": (7.0, 4.25),
        "B": (12.5, 7.5),
        "C": (20.0, 12.5),
        "D": (25.0, 15.0),
    },
    "1:50.000": {
        "A": (14.0, 8.5),
        "B": (25.0, 15.0),
        "C": (40.0, 25.0),
        "D": (50.0, 30.0),
    },
    "1:100.000": {
        "A": (28.0, 17.0),
        "B": (50.0, 30.0),
        "C": (80.0, 50.0),
        "D": (100.0, 60.0),
    },
}


@dataclass
class CoregistrationResult:
    """Measured sub-pixel coregistration shift, relative RMSE/CE90 vs Sentinel-2 L2A, and PEC-PCD class."""

    shift_x_m: float
    shift_y_m: float
    shift_magnitude_m: float
    rmse_x_m: float
    rmse_y_m: float
    rmse_radial_m: float
    ce90_m: float
    pec_pcd_10k: str
    pec_pcd_25k: str
    pec_pcd_50k: str
    pec_pcd_100k: str
    best_achieved_pec: str
    pec_pcd_10k_class_a_achieved: bool
    tie_points_valid: int
    tie_points_total: int
    confidence: float
    rejected_flag: bool
    rejection_reason: str | None = None
    method: str = "FFT-PhaseCorrelation-MultiTile (princípio AROSICS)"
    positional_reference: str = "Sentinel-2 L2A (aderência posicional relativa / consistência multitemporal)"
    absolute_certification_note: str = (
        "RMSE/CE90 mede aderência posicional relativa ao referencial Sentinel-2 L2A "
        "(consistência multitemporal PEC-PCD). A certificação cartográfica absoluta "
        "ET-CQDG 1:10.000 requer pontos de controle GNSS/IBGE (RBMC) na homologação estadual (OEMA)."
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def classify_pec_pcd_scale(rmse_radial_m: float, ce90_m: float, scale: str) -> str:
    """Classify relative planimetric adherence vs Sentinel-2 L2A at a given ET-CQDG scale.

    Returns 'Classe A/B/C/D (<scale>)' or 'Não conforme (<scale>)'. Note that absolute
    ET-CQDG 1:10.000 cartographic certification requires GNSS/IBGE (RBMC) ground control
    points during state OEMA homologation.
    """
    if not np.isfinite(rmse_radial_m) or not np.isfinite(ce90_m):
        return "NAO_CONFORME"
    thresholds = PEC_PCD_PLANIMETRIC_TABLE[scale]
    for cls in ("A", "B", "C", "D"):
        pec_lim, em_lim = thresholds[cls]
        if ce90_m <= pec_lim and rmse_radial_m <= em_lim:
            return f"Classe {cls} ({scale})"
    return f"Não conforme ({scale})"


def _best_pec_summary(rmse_radial_m: float, ce90_m: float) -> str:
    for scale in ("1:10.000", "1:25.000", "1:50.000", "1:100.000"):
        res = classify_pec_pcd_scale(rmse_radial_m, ce90_m, scale)
        if res.startswith("Classe "):
            return res
    return "Abaixo de Classe D (1:100.000)"


def _edge_enhance(img: np.ndarray) -> np.ndarray:
    """Normalize and apply Sobel gradient magnitude for cross-sensor (S2 <-> CBERS-4A) invariance."""
    arr = img.astype(np.float64, copy=False)
    finite = np.isfinite(arr) & (arr > 0)
    if np.count_nonzero(finite) < arr.size * 0.25:
        return np.zeros_like(arr, dtype=np.float64)
    p2, p98 = np.percentile(arr[finite], [2, 98])
    denom = max(p98 - p2, 1e-6)
    norm = np.clip((arr - p2) / denom, 0.0, 1.0)
    norm[~finite] = 0.0
    gx = sobel(norm, axis=1, mode="reflect")
    gy = sobel(norm, axis=0, mode="reflect")
    grad = np.hypot(gx, gy)
    grad -= grad.mean()
    std = grad.std()
    return grad / std if std > 1e-8 else np.zeros_like(grad)


def _phase_correlation_shift(
    ref_patch: np.ndarray,
    tgt_patch: np.ndarray,
    max_shift_px: float = 12.0,
) -> tuple[float, float, float]:
    """Compute sub-pixel (dx_px, dy_px, snr_confidence) between two equal-sized patches.

    Convention: positive (dx_px, dy_px) means `tgt_patch` is shifted by (+dx, +dy)
    relative to `ref_patch` (i.e. shifting target by -dx, -dy aligns it onto ref).
    """
    h, w = ref_patch.shape
    if h < 16 or w < 16:
        return 0.0, 0.0, 0.0

    win_y = np.hanning(h)
    win_x = np.hanning(w)
    window = np.outer(win_y, win_x)

    f_ref = np.fft.fft2(ref_patch * window)
    f_tgt = np.fft.fft2(tgt_patch * window)
    cross_power = f_tgt * np.conj(f_ref)
    mag = np.abs(cross_power)
    cross_power /= np.where(mag > 1e-12, mag, 1.0)

    corr = np.real(np.fft.ifft2(cross_power))
    corr_shifted = np.fft.fftshift(corr)

    cy, cx = h // 2, w // 2
    r = int(min(max_shift_px, cy - 2, cx - 2))
    if r < 2:
        return 0.0, 0.0, 0.0

    search = corr_shifted[cy - r : cy + r + 1, cx - r : cx + r + 1]
    peak_idx = np.unravel_index(np.argmax(search), search.shape)
    py, px = int(peak_idx[0]), int(peak_idx[1])
    peak_val = float(search[py, px])

    # Compute Peak-to-Sidelobe Ratio (PSR) excluding 3x3 around peak
    mask = np.ones_like(search, dtype=bool)
    mask[max(0, py - 2) : min(search.shape[0], py + 3), max(0, px - 2) : min(search.shape[1], px + 3)] = False
    sidelobes = search[mask]
    side_mean = float(sidelobes.mean()) if sidelobes.size else 0.0
    side_std = float(sidelobes.std()) if sidelobes.size else 1.0
    psr = (peak_val - side_mean) / max(side_std, 1e-6)

    # Sub-pixel parabolic refinement around peak (Foroosh / 3-point quadratic fit)
    sub_y = 0.0
    if 0 < py < search.shape[0] - 1:
        denom_y = search[py - 1, px] - 2.0 * search[py, px] + search[py + 1, px]
        if abs(denom_y) > 1e-9:
            sub_y = 0.5 * (search[py - 1, px] - search[py + 1, px]) / denom_y
            sub_y = float(np.clip(sub_y, -0.5, 0.5))

    sub_x = 0.0
    if 0 < px < search.shape[1] - 1:
        denom_x = search[py, px - 1] - 2.0 * search[py, px] + search[py, px + 1]
        if abs(denom_x) > 1e-9:
            sub_x = 0.5 * (search[py, px - 1] - search[py, px + 1]) / denom_x
            sub_x = float(np.clip(sub_x, -0.5, 0.5))

    dy_px = float((py - r) + sub_y)
    dx_px = float((px - r) + sub_x)
    # Normalize PSR into [0, 1] confidence (PSR >= 6 is strong match)
    confidence = float(np.clip((psr - 2.5) / 8.0, 0.0, 1.0))
    return dx_px, dy_px, confidence


def coregister_subpixel(
    reference_img: np.ndarray,
    target_img: np.ndarray,
    pixel_size_m: float,
    max_shift_m: float = 80.0,
    grid_divisions: int = 3,
    min_confidence: float = 0.25,
    use_edge_filter: bool = True,
) -> CoregistrationResult:
    """Measure global & multi-tile local coregistration shifts and real planimetric RMSE.

    Parameters
    ----------
    reference_img : 2D ndarray
        Reference sensor luminance/band (e.g. Sentinel-2 10m grid).
    target_img : 2D ndarray
        Target sensor resampled to the exact same shape/grid as `reference_img`
        (e.g. CBERS-4A WPM L4 resampled to the S2 reference grid for matching).
    pixel_size_m : float
        Ground sampling distance (meters per pixel) of the matching grid.
    max_shift_m : float
        Maximum plausible shift search radius in meters.
    grid_divisions : int
        Number of local tie-point grid cells per axis (e.g. 3 -> 9 local tie points).
    min_confidence : float
        Minimum confidence (normalized PSR) to accept a tie-point or global match.
    use_edge_filter : bool
        Use Sobel gradient magnitude for cross-sensor spectral invariance.
    """
    if reference_img.shape != target_img.shape:
        raise ValueError(
            f"Formas incompatíveis para corregistro: ref={reference_img.shape} vs tgt={target_img.shape}."
        )
    h, w = reference_img.shape
    max_shift_px = max(3.0, max_shift_m / max(pixel_size_m, 1e-6))

    ref_proc = _edge_enhance(reference_img) if use_edge_filter else reference_img.astype(np.float64)
    tgt_proc = _edge_enhance(target_img) if use_edge_filter else target_img.astype(np.float64)

    # Check valid overlap
    valid_overlap = (
        np.isfinite(reference_img)
        & np.isfinite(target_img)
        & (reference_img > 0)
        & (target_img > 0)
    )
    overlap_ratio = float(np.count_nonzero(valid_overlap)) / float(max(reference_img.size, 1))
    if overlap_ratio < 0.20 or float(np.std(ref_proc)) < 1e-6 or float(np.std(tgt_proc)) < 1e-6:
        return CoregistrationResult(
            shift_x_m=0.0,
            shift_y_m=0.0,
            shift_magnitude_m=0.0,
            rmse_x_m=float("inf"),
            rmse_y_m=float("inf"),
            rmse_radial_m=float("inf"),
            ce90_m=float("inf"),
            pec_pcd_10k="Não conforme (1:10.000)",
            pec_pcd_25k="Não conforme (1:25.000)",
            pec_pcd_50k="Não conforme (1:50.000)",
            pec_pcd_100k="Não conforme (1:100.000)",
            best_achieved_pec="Rejeitado (baixa textura/sobreposição)",
            pec_pcd_10k_class_a_achieved=False,
            tie_points_valid=0,
            tie_points_total=grid_divisions * grid_divisions,
            confidence=0.0,
            rejected_flag=True,
            rejection_reason=f"Sobreposição válida insuficiente ({overlap_ratio*100:.1f}%) ou sem contraste radiométrico.",
        )

    # 1. Global phase correlation shift
    g_dx_px, g_dy_px, g_conf = _phase_correlation_shift(ref_proc, tgt_proc, max_shift_px=max_shift_px)

    # 2. Local multi-tile tie-point grid to measure real spatial residual RMSE (AROSICS principle)
    tile_h = max(32, h // grid_divisions)
    tile_w = max(32, w // grid_divisions)
    tie_shifts_x: list[float] = []
    tie_shifts_y: list[float] = []
    tie_confs: list[float] = []
    total_tiles = 0

    for gy in range(grid_divisions):
        for gx in range(grid_divisions):
            y0 = min(gy * (h // grid_divisions), max(0, h - tile_h))
            x0 = min(gx * (w // grid_divisions), max(0, w - tile_w))
            y1 = min(h, y0 + tile_h)
            x1 = min(w, x0 + tile_w)
            if (y1 - y0) < 24 or (x1 - x0) < 24:
                continue
            total_tiles += 1
            r_sub = ref_proc[y0:y1, x0:x1]
            t_sub = tgt_proc[y0:y1, x0:x1]
            if float(np.std(r_sub)) < 1e-4 or float(np.std(t_sub)) < 1e-4:
                continue
            dx_px, dy_px, conf = _phase_correlation_shift(r_sub, t_sub, max_shift_px=min(max_shift_px, 10.0))
            # Filter outliers far from global shift (> 2.5 pixels away if global is confident)
            if conf >= min_confidence and (
                g_conf < min_confidence or np.hypot(dx_px - g_dx_px, dy_px - g_dy_px) <= max(3.0, 25.0 / pixel_size_m)
            ):
                tie_shifts_x.append(dx_px * pixel_size_m)
                tie_shifts_y.append(dy_px * pixel_size_m)
                tie_confs.append(conf)

    # Combine global and robust median of tie-points
    if len(tie_shifts_x) >= 3:
        shift_x_m = float(np.median(tie_shifts_x))
        shift_y_m = float(np.median(tie_shifts_y))
        res_x = np.array(tie_shifts_x) - shift_x_m
        res_y = np.array(tie_shifts_y) - shift_y_m
        # Honest uncertainty floor: sub-pixel quantization error (~0.15 * pixel_size_m) combined in quadrature
        subpx_floor = 0.15 * pixel_size_m
        rmse_x_m = float(np.sqrt(np.mean(res_x**2) + subpx_floor**2))
        rmse_y_m = float(np.sqrt(np.mean(res_y**2) + subpx_floor**2))
        mean_conf = float(np.clip(0.5 * g_conf + 0.5 * float(np.mean(tie_confs)), 0.0, 1.0))
    else:
        shift_x_m = float(g_dx_px * pixel_size_m)
        shift_y_m = float(g_dy_px * pixel_size_m)
        # Conservative uncertainty when fewer than 3 local tie-points converged
        uncert = max(0.35 * pixel_size_m, (1.0 - g_conf) * pixel_size_m)
        rmse_x_m = float(uncert)
        rmse_y_m = float(uncert)
        mean_conf = float(g_conf)

    # Note: in raster image coordinates, +dy goes South (-North in UTM).
    # Keep shift_y_m in map-northings convention: dy_north_m = -dy_px * pixel_size_m.
    shift_y_north_m = -shift_y_m
    shift_mag_m = float(np.hypot(shift_x_m, shift_y_north_m))
    rmse_radial_m = float(np.hypot(rmse_x_m, rmse_y_m))
    # Circular Error 90% (CE90) for 2D isotropic planimetric error: 1.5175 * RMSE_radial
    ce90_m = float(1.5175 * rmse_radial_m)

    rejected = False
    rejection_reason: str | None = None
    if mean_conf < min_confidence:
        rejected = True
        rejection_reason = (
            f"Confiança de correlação de fase insuficiente ({mean_conf:.2f} < {min_confidence:.2f}); "
            "provável cobertura de nuvens, fumaça ou diferença sazonal extrema."
        )
    elif shift_mag_m > max_shift_m:
        rejected = True
        rejection_reason = (
            f"Deslocamento medido ({shift_mag_m:.2f} m) excede o limite físico aceitável ({max_shift_m:.1f} m)."
        )

    pec_10k = classify_pec_pcd_scale(rmse_radial_m, ce90_m, "1:10.000")
    pec_25k = classify_pec_pcd_scale(rmse_radial_m, ce90_m, "1:25.000")
    pec_50k = classify_pec_pcd_scale(rmse_radial_m, ce90_m, "1:50.000")
    pec_100k = classify_pec_pcd_scale(rmse_radial_m, ce90_m, "1:100.000")

    return CoregistrationResult(
        shift_x_m=round(shift_x_m, 3),
        shift_y_m=round(shift_y_north_m, 3),
        shift_magnitude_m=round(shift_mag_m, 3),
        rmse_x_m=round(rmse_x_m, 3),
        rmse_y_m=round(rmse_y_m, 3),
        rmse_radial_m=round(rmse_radial_m, 3),
        ce90_m=round(ce90_m, 3),
        pec_pcd_10k=pec_10k,
        pec_pcd_25k=pec_25k,
        pec_pcd_50k=pec_50k,
        pec_pcd_100k=pec_100k,
        best_achieved_pec=_best_pec_summary(rmse_radial_m, ce90_m),
        pec_pcd_10k_class_a_achieved=(not rejected and pec_10k == "Classe A (1:10.000)"),
        tie_points_valid=len(tie_shifts_x),
        tie_points_total=max(total_tiles, grid_divisions * grid_divisions),
        confidence=round(mean_conf, 3),
        rejected_flag=rejected,
        rejection_reason=rejection_reason,
    )


def apply_shift_to_transform(transform: Affine, shift_x_m: float, shift_y_m: float) -> Affine:
    """Apply measured planimetric translation shift (-shift_x_m, -shift_y_m) to a raster Affine.

    Preserves native pixel radiometry with ZERO synthetic pixel resampling/hallucination.
    """
    return Affine(
        transform.a,
        transform.b,
        transform.c - shift_x_m,
        transform.d,
        transform.e,
        transform.f - shift_y_m,
    )
