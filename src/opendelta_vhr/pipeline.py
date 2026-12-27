# SPDX-License-Identifier: GPL-3.0-or-later
"""End-to-end OpenDelta-VHR Change-First + VHR 2m Coregistration + ISO 19157 + Dossier pipeline."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.warp import Resampling
from shapely.ops import transform as shapely_transform
from shapely.validation import make_valid

from opendelta_vhr.config import OpenDeltaConfig, RegulatoryContext
from opendelta_vhr.coregister import (
    CoregistrationResult,
    apply_shift_to_transform,
    coregister_subpixel,
)
from opendelta_vhr.delta_engine import (
    DeltaPackArtifacts,
    SpectralDeltaSummary,
    build_frozen_v0_baseline,
    compute_nbr,
    compute_ndvi,
    compute_scl_cloud_mask,
    export_deltapack,
    extract_spectral_delta_polygons,
    perform_topological_surgery,
)
from opendelta_vhr.dossier import (
    DossierImagePanel,
    DossierOutput,
    generate_visual_dossier_html,
    save_dndvi_map_png,
    save_gray_or_sar_png,
    save_rgb_cutout_png,
)
from opendelta_vhr.iso19157 import ISO19157Report, validate_deltapack_iso19157
from opendelta_vhr.stac import (
    CascadeSelection,
    OpenSTACClient,
    RasterWindow,
    STACScene,
    read_cog_window,
    reproject_to_match,
)

logger = logging.getLogger(__name__)


@dataclass
class PropertyRunResult:
    """Complete artifacts and metrics from running OpenDelta-VHR on one CAR property."""

    cod_imovel: str
    property_meta: dict[str, Any]
    cascade: CascadeSelection
    coreg: CoregistrationResult | None
    deltapack: DeltaPackArtifacts
    iso_report: ISO19157Report
    dossier: DossierOutput
    png_paths: dict[str, Path]
    coreg_vhr_tif_path: Path | None


def _buffer_bbox_wgs84(geom_wgs84: Any, buffer_m: float) -> tuple[float, float, float, float]:
    minx, miny, maxx, maxy = geom_wgs84.bounds
    deg_buf = buffer_m / 111_000.0
    return (minx - deg_buf, miny - deg_buf, maxx + deg_buf, maxy + deg_buf)


def _save_geotiff(path: Path, data: np.ndarray, transform: Any, crs: Any, nodata: float | int | None = 0) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = data[np.newaxis, ...] if data.ndim == 2 else data
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=arr.shape[1],
        width=arr.shape[2],
        count=arr.shape[0],
        dtype=arr.dtype,
        crs=crs,
        transform=transform,
        nodata=nodata,
        tiled=True,
        blockxsize=256,
        blockysize=256,
        compress="DEFLATE",
    ) as dst:
        dst.write(arr)
    return path


def _pick_best_cbers_fused(
    client: OpenSTACClient,
    bbox: tuple[float, float, float, float],
    recent_end: str,
) -> tuple[STACScene | None, RasterWindow | None, int]:
    """Search INPE CB4A-WPM-PCA-FUSED-1 (L4 2m COG) and pick the clearest non-empty cutout."""
    scenes, rejected = client.search_cbers4a_l4(
        bbox, "2024-01-01", recent_end, collection=client.config.cbers4a_l4_fused_collection, limit=8
    )
    best_scene: STACScene | None = None
    best_win: RasterWindow | None = None
    best_score = -1.0

    for sc in scenes[:5]:
        href = sc.assets.get("tci")
        if not href:
            continue
        try:
            win = read_cog_window(href, bbox, scene_id=sc.scene_id, band_indexes=[1, 2, 3])
        except Exception as exc:
            logger.warning("Falha ao ler recorte CBERS-4A %s: %s", sc.scene_id, exc)
            continue
        if win.coverage_ratio < 0.95:
            continue
        rgb = win.data
        valid = np.any(rgb > 0, axis=0)
        valid_ratio = float(np.count_nonzero(valid)) / float(max(valid.size, 1))
        if valid_ratio < 0.85:
            continue
        # Rough cloud heuristic on 8-bit RGB (saturated white clouds: R,G,B > 215)
        bright_cloud = (rgb[0] > 215) & (rgb[1] > 215) & (rgb[2] > 215)
        cloud_ratio = float(np.count_nonzero(bright_cloud & valid)) / float(max(np.count_nonzero(valid), 1))
        score = valid_ratio - 1.5 * cloud_ratio
        if score > best_score:
            best_score = score
            best_scene = sc
            best_win = win
        if valid_ratio > 0.95 and cloud_ratio < 0.05:
            break

    return best_scene, best_win, rejected


def _pick_best_s2_scene(
    scenes: list[STACScene],
    bbox: tuple[float, float, float, float],
) -> tuple[STACScene | None, dict[str, RasterWindow], float]:
    """Select the S2 L2A scene with lowest local SCL cloud cover inside the actual property bbox."""
    best_scene: STACScene | None = None
    best_bands: dict[str, RasterWindow] = {}
    best_cloud = 101.0

    for sc in scenes[:8]:
        try:
            red_w = read_cog_window(sc.assets["red"], bbox, scene_id=sc.scene_id, band_indexes=[1])
            if red_w.coverage_ratio < 0.95:
                continue
            scl_cloud = sc.cloud_cover if sc.cloud_cover is not None else 50.0
            scl_w = None
            if "scl" in sc.assets:
                scl_w = read_cog_window(sc.assets["scl"], bbox, scene_id=sc.scene_id, band_indexes=[1])
                _, scl_cloud = compute_scl_cloud_mask(scl_w.data[0])
            valid_ratio = float(np.count_nonzero(red_w.data[0] > 0)) / float(max(red_w.data[0].size, 1))
            if valid_ratio < 0.85:
                continue
            if scl_cloud < best_cloud:
                green_w = read_cog_window(sc.assets["green"], bbox, scene_id=sc.scene_id, band_indexes=[1])
                blue_w = read_cog_window(sc.assets["blue"], bbox, scene_id=sc.scene_id, band_indexes=[1])
                nir_w = read_cog_window(sc.assets["nir"], bbox, scene_id=sc.scene_id, band_indexes=[1])
                swir_w = (
                    read_cog_window(sc.assets["swir22"], bbox, scene_id=sc.scene_id, band_indexes=[1])
                    if "swir22" in sc.assets
                    else None
                )
                best_cloud = scl_cloud
                best_scene = sc
                best_bands = {
                    "red": red_w,
                    "green": green_w,
                    "blue": blue_w,
                    "nir": nir_w,
                }
                if swir_w is not None:
                    best_bands["swir22"] = swir_w
                if scl_w is not None:
                    best_bands["scl"] = scl_w
                if scl_cloud < 5.0:
                    break
        except Exception as exc:
            logger.warning("Erro lendo S2 %s: %s", sc.scene_id, exc)
            continue

    return best_scene, best_bands, best_cloud


def run_property_pipeline(
    cod_imovel: str,
    property_geom_wgs84: Any,
    property_meta: dict[str, Any],
    output_dir: Path,
    prodes_gdf: gpd.GeoDataFrame | None = None,
    config: OpenDeltaConfig | None = None,
    force_sar_fallback: bool = False,
    recent_start: str = "2026-06-01",
    recent_end: str = "2026-10-31",
) -> PropertyRunResult:
    """Execute the full real-satellite OpenDelta-VHR pipeline for a single CAR property."""
    cfg = config or OpenDeltaConfig()
    output_dir.mkdir(parents=True, exist_ok=True)
    geom = make_valid(property_geom_wgs84)
    bbox = _buffer_bbox_wgs84(geom, cfg.bbox_buffer_m)

    # 1. Freeze immutable v0 baseline (2008 reference envelope — never mutated)
    v0_gdf, ref_base_version_id, v0_sha256 = build_frozen_v0_baseline(
        cod_imovel=cod_imovel,
        property_geom_wgs84=geom,
        baseline_date=cfg.baseline_v0_date,
    )

    # 2. Query open STAC catalogs (Element84 S2 + INPE BDC CBERS-4A L4 + INPE S1 RTC)
    with OpenSTACClient(cfg) as stac:
        cutoff = cfg.cutoff_date
        from datetime import date, timedelta

        cutoff_dt = date.fromisoformat(cutoff)
        anchor_start = (cutoff_dt - timedelta(days=120)).isoformat()

        s2_anchor_cands = stac.search_sentinel2(bbox, anchor_start, cutoff, max_cloud_cover=35.0)
        if not s2_anchor_cands:
            s2_anchor_cands = stac.search_sentinel2(bbox, anchor_start, cutoff, max_cloud_cover=75.0)

        s2_recent_cands = stac.search_sentinel2(bbox, recent_start, recent_end, max_cloud_cover=35.0)
        if not s2_recent_cands:
            s2_recent_cands = stac.search_sentinel2(bbox, recent_start, recent_end, max_cloud_cover=75.0)

        s2_anchor, anchor_bands, cloud_anchor_pct = _pick_best_s2_scene(s2_anchor_cands, bbox)
        s2_recent, recent_bands, cloud_recent_pct = _pick_best_s2_scene(s2_recent_cands, bbox)

        if s2_anchor is None or s2_recent is None:
            raise RuntimeError(f"Não foi possível obter par Sentinel-2 L2A válido para {cod_imovel}.")

        # Cross-verify official CB4A-WPM-L4-DN-1 provenance AND read tiled 2m CB4A-WPM-PCA-FUSED-1 COG
        cbers_dn_list, rej_dn = stac.search_cbers4a_l4(
            bbox, "2024-01-01", recent_end, collection=cfg.cbers4a_l4_dn_collection, limit=5
        )
        cbers_dn = cbers_dn_list[0] if cbers_dn_list else None
        cbers_fused, cbers_win, rej_fused = _pick_best_cbers_fused(stac, bbox, recent_end)

        # Layer 3: Sentinel-1 RTC SAR fallback (always triggered for persistent cloud or Amazonia biome)
        sar_triggered = force_sar_fallback or (cloud_recent_pct >= cfg.local_cloud_fallback_threshold_pct) or (cbers_win is None)
        sar_reason = None
        if force_sar_fallback:
            sar_reason = "Bioma Amazônia Legal — verificação ativa Sentinel-1 RTC SAR contra nuvens persistentes."
        elif cloud_recent_pct >= cfg.local_cloud_fallback_threshold_pct:
            sar_reason = f"Nuvens locais S2 ({cloud_recent_pct:.1f}%) acima do limiar ({cfg.local_cloud_fallback_threshold_pct}%)."
        elif cbers_win is None:
            sar_reason = "Sem janela óptica CBERS-4A WPM L4 livre de nuvens."

        s1_scene: STACScene | None = None
        s1_vv_win: RasterWindow | None = None
        s1_vh_win: RasterWindow | None = None
        if sar_triggered:
            s1_list = stac.search_sentinel1_sar(bbox, "2025-01-01", recent_end, limit=5)
            for cand in s1_list[:3]:
                try:
                    vv_href = cand.assets.get("Gamma0_VV")
                    vh_href = cand.assets.get("Gamma0_VH")
                    if vv_href:
                        s1_vv_win = read_cog_window(vv_href, bbox, scene_id=cand.scene_id, band_indexes=[1])
                        if vh_href:
                            s1_vh_win = read_cog_window(vh_href, bbox, scene_id=cand.scene_id, band_indexes=[1])
                        s1_scene = cand
                        break
                except Exception as exc:
                    logger.warning("Erro lendo S1 RTC %s: %s", cand.scene_id, exc)

    cascade = CascadeSelection(
        s2_anchor=s2_anchor,
        s2_recent=s2_recent,
        cbers4a_l4_dn=cbers_dn,
        cbers4a_l4_fused=cbers_fused,
        sentinel1_sar=s1_scene,
        rejected_non_l4_count=rej_dn + rej_fused,
        sar_fallback_triggered=sar_triggered,
        sar_fallback_reason=sar_reason,
        optical_status="optico_vhr_disponivel" if cbers_win is not None else "pendente_janela_optica_vhr",
    )

    # 3. Align Sentinel-2 recent bands onto the Sentinel-2 anchor 10m reference grid
    ref_red = anchor_bands["red"]
    ref_shape = (ref_red.data.shape[1], ref_red.data.shape[2])
    ref_transform = ref_red.transform
    ref_crs = ref_red.crs

    def _align_s2(win: RasterWindow, resampling: Resampling = Resampling.bilinear) -> np.ndarray:
        if (
            win.data.shape[1:] == ref_shape
            and win.transform == ref_transform
            and win.crs == ref_crs
        ):
            return win.data[0]
        return reproject_to_match(
            win.data[0],
            win.transform,
            win.crs,
            ref_shape,
            ref_transform,
            ref_crs,
            resampling=resampling,
        )

    a_red = ref_red.data[0]
    a_green = _align_s2(anchor_bands["green"])
    a_blue = _align_s2(anchor_bands["blue"])
    a_nir = _align_s2(anchor_bands["nir"])
    a_swir = _align_s2(anchor_bands["swir22"]) if "swir22" in anchor_bands else None
    a_scl = _align_s2(anchor_bands["scl"], Resampling.nearest) if "scl" in anchor_bands else None

    r_red = _align_s2(recent_bands["red"])
    r_green = _align_s2(recent_bands["green"])
    r_blue = _align_s2(recent_bands["blue"])
    r_nir = _align_s2(recent_bands["nir"])
    r_swir = _align_s2(recent_bands["swir22"]) if "swir22" in recent_bands else None
    r_scl = _align_s2(recent_bands["scl"], Resampling.nearest) if "scl" in recent_bands else None

    valid_a, _ = compute_scl_cloud_mask(a_scl)
    valid_r, _ = compute_scl_cloud_mask(r_scl)
    valid_combined = np.ones(ref_shape, dtype=bool)
    if valid_a is not None:
        valid_combined &= valid_a
    if valid_r is not None:
        valid_combined &= valid_r

    ndvi_anchor = compute_ndvi(a_nir, a_red)
    ndvi_recent = compute_ndvi(r_nir, r_red)
    dnbr = (
        compute_nbr(r_nir, r_swir) - compute_nbr(a_nir, a_swir)
        if (a_swir is not None and r_swir is not None)
        else None
    )

    # 4. Change-First spectral delta extraction
    delta_records, dndvi, spectral_summary = extract_spectral_delta_polygons(
        ndvi_anchor=ndvi_anchor,
        ndvi_recent=ndvi_recent,
        transform=ref_transform,
        crs=ref_crs,
        property_geom_wgs84=geom,
        dnbr=dnbr,
        valid_mask=valid_combined,
        config=cfg,
        local_cloud_anchor_pct=cloud_anchor_pct,
        local_cloud_recent_pct=cloud_recent_pct,
    )

    # Attach SAR backscatter stats if Sentinel-1 RTC was fetched
    if s1_vv_win is not None:
        vv = s1_vv_win.data[0].astype(np.float32)
        vv_pos = vv[np.isfinite(vv) & (vv > 0)]
        if vv_pos.size > 0:
            spectral_summary.sar_mean_vv_db = round(float(10.0 * np.log10(np.mean(vv_pos))), 2)
    if s1_vh_win is not None:
        vh = s1_vh_win.data[0].astype(np.float32)
        vh_pos = vh[np.isfinite(vh) & (vh > 0)]
        if vh_pos.size > 0:
            spectral_summary.sar_mean_vh_db = round(float(10.0 * np.log10(np.mean(vh_pos))), 2)
            if spectral_summary.sar_mean_vv_db is not None:
                spectral_summary.sar_vh_vv_ratio_db = round(
                    spectral_summary.sar_mean_vh_db - spectral_summary.sar_mean_vv_db, 2
                )

    # 5. Sub-pixel physical coregistration of real CBERS-4A WPM L4 (2m) onto S2 recent reference
    coreg_result: CoregistrationResult | None = None
    coreg_vhr_tif_path: Path | None = None
    cbers_shifted_transform = cbers_win.transform if cbers_win is not None else None

    if cbers_win is not None and cbers_fused is not None:
        # Compute grayscale luminance of both S2 recent (10m) and CBERS-4A 2m resampled to S2 10m grid
        s2_lum = 0.299 * r_red.astype(np.float32) + 0.587 * r_green.astype(np.float32) + 0.114 * r_blue.astype(np.float32)
        cbers_lum_native = (
            0.299 * cbers_win.data[0].astype(np.float32)
            + 0.587 * cbers_win.data[1].astype(np.float32)
            + 0.114 * cbers_win.data[2].astype(np.float32)
        )
        cbers_lum_on_s2 = reproject_to_match(
            cbers_lum_native,
            cbers_win.transform,
            cbers_win.crs,
            ref_shape,
            ref_transform,
            ref_crs,
            resampling=Resampling.bilinear,
            src_nodata=0,
            dst_nodata=0,
        )
        pixel_size_m = float(abs(ref_transform.a))
        coreg_result = coregister_subpixel(
            reference_img=s2_lum,
            target_img=cbers_lum_on_s2,
            pixel_size_m=pixel_size_m,
            max_shift_m=80.0,
            grid_divisions=3,
        )
        if not coreg_result.rejected_flag:
            cbers_shifted_transform = apply_shift_to_transform(
                cbers_win.transform,
                coreg_result.shift_x_m,
                coreg_result.shift_y_m,
            )
        coreg_vhr_tif_path = _save_geotiff(
            output_dir / f"cbers4a_2m_coreg_{cod_imovel}.tif",
            cbers_win.data,
            cbers_shifted_transform,
            cbers_win.crs,
            nodata=0,
        )

    # 6. Versioned topological surgery (v0 immutable -> v1_candidate) & DeltaPack export
    delta_gdf, v1_candidate_gdf = perform_topological_surgery(
        v0_gdf=v0_gdf,
        delta_records=delta_records,
        cod_imovel=cod_imovel,
        ref_base_version_id=ref_base_version_id,
        v0_sha256=v0_sha256,
        cutoff_date=cfg.cutoff_date,
        coreg_result=coreg_result,
        optical_status=spectral_summary.optical_status,
    )

    deltapack = export_deltapack(
        output_dir=output_dir,
        cod_imovel=cod_imovel,
        v0_gdf=v0_gdf,
        delta_gdf=delta_gdf,
        v1_candidate_gdf=v1_candidate_gdf,
        ref_base_version_id=ref_base_version_id,
        v0_sha256=v0_sha256,
        cutoff_date=cfg.cutoff_date,
        spectral_summary=spectral_summary,
        prodes_gdf=prodes_gdf,
    )

    # 7. ISO 19157:2013 + PEC-PCD Quality Audit
    iso_report = validate_deltapack_iso19157(
        cod_imovel=cod_imovel,
        ref_base_version_id=ref_base_version_id,
        v0_gdf=v0_gdf,
        delta_gdf=delta_gdf,
        v1_candidate_gdf=v1_candidate_gdf,
        coreg_result=coreg_result,
        spectral_summary=spectral_summary,
        sar_fallback_used=sar_triggered and s1_scene is not None,
    )
    iso_report.write_json(output_dir / f"iso19157_report_{cod_imovel}.json")

    # 8. Render real PNG satellite cutouts with vector overlays (CAR cyan, PRODES yellow, Delta red)
    prodes_union = prodes_gdf.geometry.union_all() if (prodes_gdf is not None and len(prodes_gdf) > 0) else None
    delta_union = delta_gdf.geometry.union_all() if len(delta_gdf) > 0 else None

    overlays_s2 = [
        (geom, (0, 229, 255, 235), 2),
        (prodes_union, (250, 204, 21, 225), 2),
        (delta_union, (255, 59, 48, 240), 2),
    ]
    overlays_vhr = [
        (geom, (0, 229, 255, 240), 6),
        (prodes_union, (250, 204, 21, 230), 5),
        (delta_union, (255, 59, 48, 245), 6),
    ]

    png_paths: dict[str, Path] = {}
    panels: list[DossierImagePanel] = []

    p_anchor = save_rgb_cutout_png(
        a_red, a_green, a_blue, ref_transform, ref_crs,
        output_dir / f"{cod_imovel}_01_s2_anchor_2019.png",
        overlays=[(geom, (0, 229, 255, 235), 2)],
    )
    png_paths["s2_anchor"] = p_anchor
    panels.append(
        DossierImagePanel(
            title="Âncora Pré-Corte (CMN 5.303 · 31/07/2019)",
            subtitle=f"Cena {s2_anchor.scene_id} · Nuvem local: {cloud_anchor_pct:.1f}%",
            sensor_badge="Sentinel-2 L2A · 10m",
            acquisition_date=s2_anchor.acquisition_date,
            png_path=p_anchor,
            alt_text=f"Imagem de satélite Sentinel-2 L2A de {s2_anchor.acquisition_date} sobre o imóvel {cod_imovel}",
        )
    )

    p_recent = save_rgb_cutout_png(
        r_red, r_green, r_blue, ref_transform, ref_crs,
        output_dir / f"{cod_imovel}_02_s2_recent.png",
        overlays=overlays_s2,
    )
    png_paths["s2_recent"] = p_recent
    panels.append(
        DossierImagePanel(
            title="Triagem Recente (Mudança Pós-Corte)",
            subtitle=f"Cena {s2_recent.scene_id} · Nuvem local: {cloud_recent_pct:.1f}%",
            sensor_badge="Sentinel-2 L2A · 10m",
            acquisition_date=s2_recent.acquisition_date,
            png_path=p_recent,
            alt_text=f"Imagem Sentinel-2 L2A recente de {s2_recent.acquisition_date} sobre {cod_imovel}",
        )
    )

    p_dndvi = save_dndvi_map_png(
        dndvi, ref_transform, ref_crs,
        output_dir / f"{cod_imovel}_03_dndvi_change_first.png",
        overlays=overlays_s2,
    )
    png_paths["dndvi"] = p_dndvi
    panels.append(
        DossierImagePanel(
            title="Mapa Espectral Change-First (ΔNDVI)",
            subtitle=f"Vermelho = perda de dossel (ΔNDVI médio {spectral_summary.mean_dndvi:+.3f} · {spectral_summary.changed_area_ha:.1f} ha)",
            sensor_badge="ΔNDVI S2 · 10m",
            acquisition_date=f"{s2_anchor.acquisition_date} → {s2_recent.acquisition_date}",
            png_path=p_dndvi,
            alt_text=f"Mapa espectral de variação de NDVI entre 2019 e {s2_recent.acquisition_date}",
        )
    )

    if cbers_win is not None and cbers_fused is not None and cbers_shifted_transform is not None:
        p_cbers = save_rgb_cutout_png(
            cbers_win.data[0], cbers_win.data[1], cbers_win.data[2],
            cbers_shifted_transform, cbers_win.crs,
            output_dir / f"{cod_imovel}_04_cbers4a_2m_coreg.png",
            overlays=overlays_vhr,
            target_width=900,
        )
        png_paths["cbers4a_2m"] = p_cbers
        rmse_txt = f"RMSE {coreg_result.rmse_radial_m:.2f} m · {coreg_result.best_achieved_pec}" if coreg_result else ""
        panels.append(
            DossierImagePanel(
                title="Refinamento VHR Real CBERS-4A WPM L4 (2m) Corregistrado",
                subtitle=f"{cbers_fused.scene_id} (INPE CC-BY) · {rmse_txt}",
                sensor_badge="CBERS-4A WPM L4 · 2m",
                acquisition_date=cbers_fused.acquisition_date,
                png_path=p_cbers,
                alt_text=f"Recorte real CBERS-4A WPM L4 de 2 metros corregistrado sobre {cod_imovel}",
            )
        )

    if s1_vv_win is not None and s1_scene is not None:
        p_sar = save_gray_or_sar_png(
            s1_vv_win.data[0],
            s1_vv_win.transform,
            s1_vv_win.crs,
            output_dir / f"{cod_imovel}_05_sentinel1_sar_vv.png",
            overlays=[(geom, (0, 229, 255, 240), 2), (delta_union, (255, 59, 48, 240), 2)],
            log_db=True,
        )
        png_paths["sentinel1_sar"] = p_sar
        panels.append(
            DossierImagePanel(
                title="Fallback Radar Sentinel-1 RTC SAR (Independente de Nuvens)",
                subtitle=f"{s1_scene.scene_id} · Gamma0 VV ({spectral_summary.sar_mean_vv_db} dB) / VH ({spectral_summary.sar_mean_vh_db} dB)",
                sensor_badge="Sentinel-1 RTC · Banda C",
                acquisition_date=s1_scene.acquisition_date,
                png_path=p_sar,
                alt_text=f"Imagem de radar Sentinel-1 RTC Gamma0 VV de {s1_scene.acquisition_date} sobre {cod_imovel}",
            )
        )

    # 9. Generate self-contained Visual 2m Dossier HTML
    dossier = generate_visual_dossier_html(
        output_path=output_dir / f"dossier_{cod_imovel}.html",
        property_meta=property_meta,
        cascade=cascade,
        coreg=coreg_result,
        deltapack=deltapack,
        iso_report=iso_report,
        panels=panels,
        reg_context=RegulatoryContext(),
        embed_images=True,
    )

    return PropertyRunResult(
        cod_imovel=cod_imovel,
        property_meta=property_meta,
        cascade=cascade,
        coreg=coreg_result,
        deltapack=deltapack,
        iso_report=iso_report,
        dossier=dossier,
        png_paths=png_paths,
        coreg_vhr_tif_path=coreg_vhr_tif_path,
    )
