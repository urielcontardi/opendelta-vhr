# SPDX-License-Identifier: GPL-3.0-or-later
"""Change-First spectral delta engine & versioned topological surgery preserving immutable v0."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.features import geometry_mask, shapes
from rasterio.transform import Affine
from scipy.ndimage import binary_closing, binary_opening
import shapely
from shapely.geometry import Polygon, MultiPolygon, mapping, shape
from shapely.ops import unary_union
from shapely.validation import make_valid


def _reproject_geom(geom: Any, transformer: Transformer) -> Any:
    """Reproject a Shapely 2.x geometry without deprecated shapely.ops.transform."""
    def _fn(coords: np.ndarray) -> np.ndarray:
        xs, ys = transformer.transform(coords[:, 0], coords[:, 1])
        return np.column_stack([xs, ys])

    return shapely.transform(geom, _fn)

from opendelta_vhr.config import OpenDeltaConfig
from opendelta_vhr.coregister import CoregistrationResult

# WGS 84 / NSIDC EASE-Grid 2.0 Global (EPSG:6933) for true equal-area hectare measurement
# across Brazil and global UN DPGA replication
EQUAL_AREA_CRS = "EPSG:6933"


def _compute_sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def compute_v0_fingerprint(v0_gdf: gpd.GeoDataFrame, baseline_date: str) -> tuple[str, str]:
    """Compute deterministic SHA-256 fingerprint and immutable version ID for baseline v0."""
    canonical_rows = []
    gdf_wgs84 = v0_gdf.to_crs("EPSG:4326") if v0_gdf.crs and v0_gdf.crs.to_epsg() != 4326 else v0_gdf
    for idx, row in gdf_wgs84.iterrows():
        geom = row.geometry
        wkt = geom.wkt if geom is not None else ""
        cls = str(row.get("classe_sicar_ad", "UNKNOWN"))
        cod = str(row.get("cod_imovel", idx))
        canonical_rows.append(f"{cod}|{cls}|{wkt}")
    canonical_rows.sort()
    blob = f"baseline={baseline_date}\n" + "\n".join(canonical_rows)
    digest = _compute_sha256_bytes(blob.encode("utf-8"))
    version_id = f"v0-{baseline_date.replace('-', '')}-{digest[:12]}"
    return version_id, digest


def build_frozen_v0_baseline(
    cod_imovel: str,
    property_geom_wgs84: Any,
    baseline_date: str = "2008-07-22",
    initial_class: str = "VEGETACAO_NATIVA",
) -> tuple[gpd.GeoDataFrame, str, str]:
    """Create the immutable v0 baseline GeoDataFrame for a CAR property.

    NOTE: OpenDelta-VHR NEVER reconstructs 2008 synthetically from Landsat 30m.
    In production OEMA workflows, `v0` is loaded directly from the homologated 2008
    state reference base and frozen with SHA-256; for standalone property analysis,
    the property's pre-cutoff baseline envelope is frozen immutably as `v0`.
    """
    geom = make_valid(property_geom_wgs84)
    gdf = gpd.GeoDataFrame(
        [
            {
                "cod_imovel": cod_imovel,
                "version_tag": "v0_immutable",
                "baseline_date": baseline_date,
                "classe_sicar_ad": initial_class,
                "hitl_status": "homologado_v0_imutavel",
                "area_ha": round(geometry_area_ha(geom), 4),
            }
        ],
        geometry=[geom],
        crs="EPSG:4326",
    )
    version_id, digest = compute_v0_fingerprint(gdf, baseline_date)
    gdf["ref_base_version_id"] = version_id
    gdf["v0_sha256"] = digest
    return gdf, version_id, digest


def geometry_area_ha(geom_wgs84: Any) -> float:
    """Measure area in hectares using WGS 84 / NSIDC EASE-Grid 2.0 Global Equal Area (EPSG:6933)."""
    if geom_wgs84 is None or geom_wgs84.is_empty:
        return 0.0
    transformer = Transformer.from_crs("EPSG:4326", EQUAL_AREA_CRS, always_xy=True)
    projected = _reproject_geom(geom_wgs84, transformer)
    return float(projected.area) / 10_000.0


def compute_ndvi(nir: np.ndarray, red: np.ndarray) -> np.ndarray:
    n = nir.astype(np.float32)
    r = red.astype(np.float32)
    denom = n + r
    with np.errstate(divide="ignore", invalid="ignore"):
        ndvi = np.where(np.abs(denom) > 1e-6, (n - r) / denom, np.nan)
    return np.clip(ndvi, -1.0, 1.0)


def compute_nbr(nir: np.ndarray, swir22: np.ndarray) -> np.ndarray:
    n = nir.astype(np.float32)
    s = swir22.astype(np.float32)
    denom = n + s
    with np.errstate(divide="ignore", invalid="ignore"):
        nbr = np.where(np.abs(denom) > 1e-6, (n - s) / denom, np.nan)
    return np.clip(nbr, -1.0, 1.0)


def compute_scl_cloud_mask(scl: np.ndarray | None) -> tuple[np.ndarray | None, float]:
    """Return boolean valid-pixel mask (True = clear) and cloud/shadow percentage from S2 SCL.

    Sentinel-2 L2A Scene Classification Layer (SCL) classes excluded as invalid/cloudy:
    0 (No Data), 1 (Saturated/Defective), 3 (Cloud Shadows), 8 (Cloud Medium Prob),
    9 (Cloud High Prob), 10 (Thin Cirrus), 11 (Snow/Ice).
    """
    if scl is None:
        return None, 0.0
    bad_classes = np.isin(scl, [0, 1, 3, 8, 9, 10, 11])
    valid_mask = ~bad_classes
    cloud_pct = float(np.count_nonzero(bad_classes)) / float(max(scl.size, 1)) * 100.0
    return valid_mask, round(cloud_pct, 2)


@dataclass
class SpectralDeltaSummary:
    """Measured spectral change statistics inside the CAR property boundary."""

    mean_ndvi_anchor: float
    mean_ndvi_recent: float
    mean_dndvi: float
    min_dndvi: float
    mean_dnbr: float | None
    local_cloud_anchor_pct: float
    local_cloud_recent_pct: float
    valid_pixel_fraction: float
    changed_area_ha: float
    changed_polygon_count: int
    optical_status: str
    sar_mean_vv_db: float | None = None
    sar_mean_vh_db: float | None = None
    sar_vh_vv_ratio_db: float | None = None


@dataclass
class DeltaPackArtifacts:
    """Output paths and metadata for a versioned OpenDelta-VHR DeltaPack."""

    cod_imovel: str
    ref_base_version_id: str
    v0_sha256: str
    delta_version_id: str
    cutoff_date: str
    gpkg_path: Path
    geoparquet_path: Path
    gpkg_sha256: str
    v0_gdf: gpd.GeoDataFrame
    delta_gdf: gpd.GeoDataFrame
    v1_candidate_gdf: gpd.GeoDataFrame
    spectral_summary: SpectralDeltaSummary
    neutral_classification: str
    created_utc: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


def extract_spectral_delta_polygons(
    ndvi_anchor: np.ndarray,
    ndvi_recent: np.ndarray,
    transform: Affine,
    crs: Any,
    property_geom_wgs84: Any,
    dnbr: np.ndarray | None = None,
    valid_mask: np.ndarray | None = None,
    config: OpenDeltaConfig | None = None,
    local_cloud_anchor_pct: float = 0.0,
    local_cloud_recent_pct: float = 0.0,
) -> tuple[list[dict[str, Any]], np.ndarray, SpectralDeltaSummary]:
    """Detect Change-First vegetation loss polygons inside the CAR property boundary."""
    cfg = config or OpenDeltaConfig()
    h, w = ndvi_anchor.shape
    dndvi = ndvi_recent - ndvi_anchor

    # Transform property polygon to raster native CRS for exact masking
    to_native = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    to_wgs84 = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    prop_native = _reproject_geom(make_valid(property_geom_wgs84), to_native)

    inside_prop = ~geometry_mask([mapping(prop_native)], out_shape=(h, w), transform=transform, invert=False)
    finite_mask = np.isfinite(dndvi) & inside_prop
    if valid_mask is not None:
        finite_mask &= valid_mask

    prop_pixels = max(int(np.count_nonzero(inside_prop)), 1)
    valid_pixels = int(np.count_nonzero(finite_mask))
    valid_fraction = float(valid_pixels) / float(prop_pixels)

    # Check if persistent clouds block reliable optical vector extraction
    optical_status = "optico_vhr_disponivel"
    if valid_fraction < 0.50 or local_cloud_recent_pct >= cfg.local_cloud_fallback_threshold_pct:
        optical_status = "pendente_janela_optica_vhr"

    if valid_pixels == 0:
        summary = SpectralDeltaSummary(
            mean_ndvi_anchor=float("nan"),
            mean_ndvi_recent=float("nan"),
            mean_dndvi=float("nan"),
            min_dndvi=float("nan"),
            mean_dnbr=None,
            local_cloud_anchor_pct=local_cloud_anchor_pct,
            local_cloud_recent_pct=local_cloud_recent_pct,
            valid_pixel_fraction=0.0,
            changed_area_ha=0.0,
            changed_polygon_count=0,
            optical_status="pendente_janela_optica_vhr",
        )
        return [], dndvi, summary

    # Loss mask: meaningful NDVI drop (and NBR drop if available)
    loss_mask = finite_mask & (dndvi <= cfg.dndvi_loss_threshold)
    if dnbr is not None and np.isfinite(dnbr).any():
        loss_mask &= (dnbr <= cfg.dnbr_loss_threshold) | (dndvi <= cfg.dndvi_loss_threshold - 0.08)

    # Morphological clean-up to suppress isolated 1-pixel noise / border slivers
    if np.count_nonzero(loss_mask) > 0:
        cleaned = binary_opening(loss_mask, structure=np.ones((2, 2)))
        cleaned = binary_closing(cleaned, structure=np.ones((2, 2)))
        # Keep original mask if opening erased everything but there's a contiguous real patch
        if np.count_nonzero(cleaned) >= 4:
            loss_mask = cleaned & inside_prop

    # Vectorize contiguous loss patches
    delta_records: list[dict[str, Any]] = []
    if np.count_nonzero(loss_mask) > 0:
        mask_u8 = loss_mask.astype(np.uint8)
        for geom_dict, val in shapes(mask_u8, mask=loss_mask, transform=transform):
            if val != 1:
                continue
            poly_native = make_valid(shape(geom_dict))
            poly_native = poly_native.intersection(prop_native)
            if poly_native.is_empty:
                continue
            poly_wgs84 = make_valid(_reproject_geom(poly_native, to_wgs84))
            area_ha = geometry_area_ha(poly_wgs84)
            if area_ha < cfg.min_delta_polygon_ha:
                continue

            # Compute patch mean dNDVI / dNBR
            patch_mask = ~geometry_mask([mapping(poly_native)], out_shape=(h, w), transform=transform, invert=False)
            patch_valid = patch_mask & finite_mask
            patch_dndvi = float(np.nanmean(dndvi[patch_valid])) if np.any(patch_valid) else float(np.nanmean(dndvi[finite_mask]))
            patch_dnbr = (
                float(np.nanmean(dnbr[patch_valid]))
                if (dnbr is not None and np.any(patch_valid & np.isfinite(dnbr)))
                else None
            )
            delta_records.append(
                {
                    "geometry": poly_wgs84,
                    "area_ha": round(area_ha, 4),
                    "spectral_dndvi_mean": round(patch_dndvi, 4),
                    "spectral_dnbr_mean": round(patch_dnbr, 4) if patch_dnbr is not None else None,
                }
            )

    delta_records.sort(key=lambda r: r["area_ha"], reverse=True)
    total_changed_ha = round(sum(r["area_ha"] for r in delta_records), 4)

    summary = SpectralDeltaSummary(
        mean_ndvi_anchor=round(float(np.nanmean(ndvi_anchor[finite_mask])), 4),
        mean_ndvi_recent=round(float(np.nanmean(ndvi_recent[finite_mask])), 4),
        mean_dndvi=round(float(np.nanmean(dndvi[finite_mask])), 4),
        min_dndvi=round(float(np.nanmin(dndvi[finite_mask])), 4),
        mean_dnbr=round(float(np.nanmean(dnbr[finite_mask & np.isfinite(dnbr)])), 4)
        if (dnbr is not None and np.any(finite_mask & np.isfinite(dnbr)))
        else None,
        local_cloud_anchor_pct=round(local_cloud_anchor_pct, 2),
        local_cloud_recent_pct=round(local_cloud_recent_pct, 2),
        valid_pixel_fraction=round(valid_fraction, 4),
        changed_area_ha=total_changed_ha,
        changed_polygon_count=len(delta_records),
        optical_status=optical_status,
    )
    return delta_records, dndvi, summary


def perform_topological_surgery(
    v0_gdf: gpd.GeoDataFrame,
    delta_records: list[dict[str, Any]],
    cod_imovel: str,
    ref_base_version_id: str,
    v0_sha256: str,
    cutoff_date: str,
    coreg_result: CoregistrationResult | None,
    optical_status: str,
    delta_version_id: str = "v1",
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Perform versioned topological surgery (v0 -> v1_candidate) WITHOUT mutating v0.

    - `v0_gdf` is kept strictly immutable (deep-copied, never modified in-place).
    - `delta_gdf` stores ONLY the changed polygons tagged with `ref_base_version_id`.
    - `v1_candidate_gdf` is `(v0 \\ delta_union) U delta_reclassified` with zero overlaps,
      zero self-intersections, and explicit HITL pending status.
    """
    v0_copy = v0_gdf.copy(deep=True)
    if v0_copy.crs is None or v0_copy.crs.to_epsg() != 4326:
        v0_copy = v0_copy.to_crs("EPSG:4326")

    rmse_m = coreg_result.rmse_radial_m if coreg_result and np.isfinite(coreg_result.rmse_radial_m) else None
    pec_cls = coreg_result.best_achieved_pec if coreg_result else "Sem corregistro VHR"

    delta_class = (
        "PENDENTE_JANELA_OPTICA_VHR"
        if optical_status == "pendente_janela_optica_vhr" and not delta_records
        else "SUPRESSAO_POS_CORTE_CANDIDATA"
    )

    delta_rows: list[dict[str, Any]] = []
    for idx, rec in enumerate(delta_records, start=1):
        geom = make_valid(rec["geometry"])
        if geom.is_empty:
            continue
        delta_rows.append(
            {
                "delta_id": f"{cod_imovel}_D{idx:03d}",
                "cod_imovel": cod_imovel,
                "ref_base_version_id": ref_base_version_id,
                "v0_sha256": v0_sha256,
                "parent_version": "v0",
                "delta_version": delta_version_id,
                "cutoff_date": cutoff_date,
                "classe_sicar_ad": delta_class,
                "optical_status": optical_status,
                "area_ha": round(geometry_area_ha(geom), 4),
                "spectral_dndvi_mean": rec.get("spectral_dndvi_mean"),
                "spectral_dnbr_mean": rec.get("spectral_dnbr_mean"),
                "vhr_coreg_rmse_m": rmse_m,
                "vhr_pec_pcd_class": pec_cls,
                "hitl_status": "pendente_revisao_humana",
                "protocolo_oema": "",
                "geometry": geom,
            }
        )

    if delta_rows:
        delta_gdf = gpd.GeoDataFrame(delta_rows, geometry="geometry", crs="EPSG:4326")
    else:
        delta_gdf = gpd.GeoDataFrame(
            columns=[
                "delta_id",
                "cod_imovel",
                "ref_base_version_id",
                "v0_sha256",
                "parent_version",
                "delta_version",
                "cutoff_date",
                "classe_sicar_ad",
                "optical_status",
                "area_ha",
                "spectral_dndvi_mean",
                "spectral_dnbr_mean",
                "vhr_coreg_rmse_m",
                "vhr_pec_pcd_class",
                "hitl_status",
                "protocolo_oema",
                "geometry",
            ],
            geometry="geometry",
            crs="EPSG:4326",
        )

    # Topological surgery: subtract delta_union from v0 polygons, then union clean delta rows
    v1_rows: list[dict[str, Any]] = []
    delta_union = unary_union(list(delta_gdf.geometry)) if len(delta_gdf) > 0 else None
    if delta_union is not None:
        delta_union = make_valid(delta_union)

    for _, row in v0_copy.iterrows():
        base_geom = make_valid(row.geometry)
        remaining = make_valid(base_geom.difference(delta_union)) if delta_union is not None else base_geom
        if not remaining.is_empty:
            # Filter out microscopic numerical slivers (< 0.01 ha = 100 m2) from boolean difference
            cleaned_parts = _filter_sliver_parts(remaining, min_area_ha=0.01)
            if cleaned_parts is not None and not cleaned_parts.is_empty:
                v1_rows.append(
                    {
                        "cod_imovel": cod_imovel,
                        "ref_base_version_id": ref_base_version_id,
                        "delta_version": delta_version_id,
                        "cutoff_date": cutoff_date,
                        "classe_sicar_ad": str(row.get("classe_sicar_ad", "VEGETACAO_NATIVA")),
                        "area_ha": round(geometry_area_ha(cleaned_parts), 4),
                        "hitl_status": "preservado_de_v0",
                        "geometry": cleaned_parts,
                    }
                )

    for _, drow in delta_gdf.iterrows():
        v1_rows.append(
            {
                "cod_imovel": cod_imovel,
                "ref_base_version_id": ref_base_version_id,
                "delta_version": delta_version_id,
                "cutoff_date": cutoff_date,
                "classe_sicar_ad": str(drow["classe_sicar_ad"]),
                "area_ha": float(drow["area_ha"]),
                "hitl_status": "pendente_revisao_humana",
                "geometry": make_valid(drow.geometry),
            }
        )

    v1_candidate_gdf = gpd.GeoDataFrame(v1_rows, geometry="geometry", crs="EPSG:4326")
    return delta_gdf, v1_candidate_gdf


def _filter_sliver_parts(geom: Any, min_area_ha: float = 0.01) -> Any:
    """Drop topological artifact slivers smaller than min_area_ha while keeping all real polygons."""
    if geom is None or geom.is_empty:
        return None
    if isinstance(geom, Polygon):
        return geom if geometry_area_ha(geom) >= min_area_ha else None
    if isinstance(geom, MultiPolygon):
        kept = [p for p in geom.geoms if geometry_area_ha(p) >= min_area_ha]
        if not kept:
            return None
        return kept[0] if len(kept) == 1 else MultiPolygon(kept)
    if hasattr(geom, "geoms"):
        polys = [g for g in geom.geoms if isinstance(g, (Polygon, MultiPolygon))]
        kept_all: list[Polygon] = []
        for p in polys:
            if isinstance(p, Polygon) and geometry_area_ha(p) >= min_area_ha:
                kept_all.append(p)
            elif isinstance(p, MultiPolygon):
                kept_all.extend([sp for sp in p.geoms if geometry_area_ha(sp) >= min_area_ha])
        if not kept_all:
            return None
        return kept_all[0] if len(kept_all) == 1 else MultiPolygon(kept_all)
    return geom


def export_deltapack(
    output_dir: Path,
    cod_imovel: str,
    v0_gdf: gpd.GeoDataFrame,
    delta_gdf: gpd.GeoDataFrame,
    v1_candidate_gdf: gpd.GeoDataFrame,
    ref_base_version_id: str,
    v0_sha256: str,
    cutoff_date: str,
    spectral_summary: SpectralDeltaSummary,
    prodes_gdf: gpd.GeoDataFrame | None = None,
    delta_version_id: str = "v1",
) -> DeltaPackArtifacts:
    """Export versioned GeoPackage (.gpkg) + GeoParquet (.parquet) with SHA-256 integrity."""
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_id = cod_imovel.replace("/", "_")
    gpkg_path = output_dir / f"deltapack_{safe_id}_{delta_version_id}.gpkg"
    geoparquet_path = output_dir / f"delta_{safe_id}_{delta_version_id}.parquet"

    if gpkg_path.exists():
        gpkg_path.unlink()

    v0_gdf.to_file(gpkg_path, layer="base_ref_v0_immutable", driver="GPKG")
    delta_gdf.to_file(gpkg_path, layer="delta_polygons_v1", driver="GPKG")
    v1_candidate_gdf.to_file(gpkg_path, layer="base_ref_v1_candidate", driver="GPKG")
    if prodes_gdf is not None and len(prodes_gdf) > 0:
        prodes_gdf.to_file(gpkg_path, layer="prodes_alert_reference", driver="GPKG")

    delta_gdf.to_parquet(geoparquet_path, index=False)
    gpkg_sha256 = _compute_sha256_bytes(gpkg_path.read_bytes())

    # Strictly neutral Do No Harm classification (never "ilegal" / "fraude" / "ASV-washing")
    if spectral_summary.optical_status == "pendente_janela_optica_vhr":
        neutral_cls = "pendente_janela_optica_vhr_fallback_sar"
    elif spectral_summary.changed_polygon_count > 0:
        neutral_cls = "evidencia_alteracao_cobertura_pos_corte_revisao_humana"
    else:
        neutral_cls = "estavel_sem_alteracao_espectral_relevante"

    manifest_path = output_dir / f"deltapack_{safe_id}_{delta_version_id}_manifest.json"
    manifest = {
        "cod_imovel": cod_imovel,
        "ref_base_version_id": ref_base_version_id,
        "v0_sha256": v0_sha256,
        "delta_version_id": delta_version_id,
        "cutoff_date": cutoff_date,
        "gpkg_filename": gpkg_path.name,
        "gpkg_sha256": gpkg_sha256,
        "geoparquet_filename": geoparquet_path.name,
        "neutral_classification": neutral_cls,
        "layers": [
            "base_ref_v0_immutable",
            "delta_polygons_v1",
            "base_ref_v1_candidate",
            *(["prodes_alert_reference"] if prodes_gdf is not None and len(prodes_gdf) > 0 else []),
        ],
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    return DeltaPackArtifacts(
        cod_imovel=cod_imovel,
        ref_base_version_id=ref_base_version_id,
        v0_sha256=v0_sha256,
        delta_version_id=delta_version_id,
        cutoff_date=cutoff_date,
        gpkg_path=gpkg_path,
        geoparquet_path=geoparquet_path,
        gpkg_sha256=gpkg_sha256,
        v0_gdf=v0_gdf,
        delta_gdf=delta_gdf,
        v1_candidate_gdf=v1_candidate_gdf,
        spectral_summary=spectral_summary,
        neutral_classification=neutral_cls,
    )
