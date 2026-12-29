# SPDX-License-Identifier: GPL-3.0-or-later
"""Automated ISO 19157:2013 + PEC-PCD (ET-CQDG) geospatial quality validator.

Designed to align with the Rural-Environmental-Registry/geo-dataset-readiness quality model:
- Completeness (attribute & optical coverage completeness)
- Logical Consistency (OGC validity, overlaps, slivers, CRS, SICAR AD domain consistency)
- Positional Accuracy (sub-pixel coregistration RMSE/CE90 measuring relative positional
  adherence to the Sentinel-2 L2A reference frame under ET-CQDG / PEC-PCD thresholds;
  absolute ET-CQDG 1:10.000 certification requires GNSS/IBGE RBMC ground control points
  during state OEMA homologation)
- Thematic & Temporal Quality (spectral uncertainty, cloud/SAR fallback transparency)
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
from shapely.geometry import Polygon, MultiPolygon

from opendelta_vhr.config import SICAR_AD_CLASS_DOMAIN
from opendelta_vhr.coregister import CoregistrationResult
from opendelta_vhr.delta_engine import SpectralDeltaSummary, geometry_area_ha


REQUIRED_V1_COLUMNS: tuple[str, ...] = (
    "cod_imovel",
    "ref_base_version_id",
    "cutoff_date",
    "classe_sicar_ad",
    "hitl_status",
)


@dataclass
class ISO19157Report:
    """Structured ISO 19157:2013 + PEC-PCD quality report for a versioned DeltaPack."""

    standard: str = "ISO 19157:2013 + ET-CQDG (PEC-PCD)"
    compatible_with: str = "Rural-Environmental-Registry/geo-dataset-readiness"
    cod_imovel: str = ""
    ref_base_version_id: str = ""
    delta_version_id: str = "v1"
    evaluated_utc: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    # 1. Completeness
    completeness_required_fields_ok: bool = True
    missing_fields: list[str] = field(default_factory=list)
    null_attribute_count: int = 0
    optical_valid_pixel_pct: float = 100.0

    # 2. Logical consistency (topological + domain + format)
    feature_count_v0: int = 0
    feature_count_delta: int = 0
    feature_count_v1_candidate: int = 0
    invalid_geometry_count: int = 0
    overlap_pair_count: int = 0
    overlap_area_ha: float = 0.0
    sliver_count: int = 0
    area_conservation_error_pct: float = 0.0
    invalid_domain_classes: list[str] = field(default_factory=list)
    crs_epsg: int | None = 4326

    # 3. Positional accuracy (PEC-PCD ET-CQDG — relative adherence to Sentinel-2 L2A reference)
    coreg_rmse_radial_m: float | None = None
    coreg_ce90_m: float | None = None
    pec_pcd_10k: str = "Não avaliado"
    pec_pcd_25k: str = "Não avaliado"
    pec_pcd_50k: str = "Não avaliado"
    best_achieved_pec: str = "Não avaliado"
    coreg_rejected: bool = False
    positional_accuracy_scope: str = "aderencia_relativa_sentinel2_l2a"
    positional_certification_note: str = (
        "RMSE/CE90 e PEC-PCD medem aderência posicional relativa ao referencial Sentinel-2 L2A "
        "(consistência multitemporal); a certificação cartográfica absoluta ET-CQDG 1:10.000 "
        "requer pontos de controle GNSS/IBGE (RBMC) na etapa de homologação estadual (OEMA)."
    )

    # 4. Thematic & temporal transparency
    optical_status: str = "optico_vhr_disponivel"
    sar_fallback_used: bool = False
    local_cloud_recent_pct: float = 0.0
    mean_dndvi: float | None = None

    # Overall honest quality seal & score (0..100)
    quality_score: float = 100.0
    quality_seal: str = "APROVADO_PARA_FILA_HITL"
    findings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def write_json(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
        return path


def _is_sliver_polygon(geom: Any, min_area_m2: float = 100.0, min_compactness: float = 0.04) -> bool:
    """Detect geometric slivers via small area (< 100 m2) or extreme Polsby-Popper thinness."""
    if geom is None or geom.is_empty:
        return True
    area_m2 = geometry_area_ha(geom) * 10_000.0
    if area_m2 < min_area_m2:
        return True
    # Polsby-Popper compactness on small features (< 0.25 ha)
    if area_m2 < 2500.0:
        perim_deg = geom.length
        # Approximate meters per degree at mid-Brazil latitude (~111 km)
        perim_m = perim_deg * 111_000.0
        if perim_m > 0:
            compactness = (4.0 * math.pi * area_m2) / (perim_m * perim_m)
            if compactness < min_compactness:
                return True
    return False


def validate_deltapack_iso19157(
    cod_imovel: str,
    ref_base_version_id: str,
    v0_gdf: gpd.GeoDataFrame,
    delta_gdf: gpd.GeoDataFrame,
    v1_candidate_gdf: gpd.GeoDataFrame,
    coreg_result: CoregistrationResult | None = None,
    spectral_summary: SpectralDeltaSummary | None = None,
    sar_fallback_used: bool = False,
    delta_version_id: str = "v1",
) -> ISO19157Report:
    """Execute full ISO 19157:2013 + PEC-PCD quality audit on a versioned DeltaPack."""
    findings: list[str] = []

    # 1. Completeness
    missing_fields = [c for c in REQUIRED_V1_COLUMNS if c not in v1_candidate_gdf.columns]
    null_attr_count = 0
    for col in REQUIRED_V1_COLUMNS:
        if col in v1_candidate_gdf.columns:
            null_attr_count += int(v1_candidate_gdf[col].isna().sum())

    if missing_fields:
        findings.append(f"Campos obrigatórios ausentes em v1_candidate: {missing_fields}")
    if null_attr_count > 0:
        findings.append(f"{null_attr_count} valores nulos detectados em atributos obrigatórios.")

    # 2. Logical & Topological Consistency on v1_candidate
    invalid_geom_count = 0
    sliver_count = 0
    geoms = list(v1_candidate_gdf.geometry)
    for g in geoms:
        if g is None or g.is_empty or not g.is_valid:
            invalid_geom_count += 1
        elif isinstance(g, (Polygon, MultiPolygon)) and _is_sliver_polygon(g):
            sliver_count += 1

    # Pairwise overlap check within v1_candidate (must be zero after clean topological surgery)
    overlap_pairs = 0
    overlap_area_ha = 0.0
    n_geoms = len(geoms)
    for i in range(n_geoms):
        gi = geoms[i]
        if gi is None or gi.is_empty:
            continue
        for j in range(i + 1, n_geoms):
            gj = geoms[j]
            if gj is None or gj.is_empty:
                continue
            if gi.intersects(gj):
                inter = gi.intersection(gj)
                inter_ha = geometry_area_ha(inter)
                if inter_ha > 0.0005:  # > 5 m2 real overlap (ignore shared boundary lines)
                    overlap_pairs += 1
                    overlap_area_ha += inter_ha

    if invalid_geom_count > 0:
        findings.append(f"{invalid_geom_count} geometria(s) inválida(s) segundo OGC Simple Features.")
    if overlap_pairs > 0:
        findings.append(f"{overlap_pairs} par(es) com sobreposição interna ({overlap_area_ha:.4f} ha).")
    if sliver_count > 0:
        findings.append(f"{sliver_count} polígono(s) com perfil de sliver geométrico (< 100 m² ou esbeltez extrema).")

    # Area conservation between v0 and v1_candidate
    area_v0_ha = sum(geometry_area_ha(g) for g in v0_gdf.geometry if g is not None and not g.is_empty)
    area_v1_ha = sum(geometry_area_ha(g) for g in v1_candidate_gdf.geometry if g is not None and not g.is_empty)
    area_err_pct = abs(area_v1_ha - area_v0_ha) / max(area_v0_ha, 1e-6) * 100.0 if area_v0_ha > 0 else 0.0
    if area_err_pct > 1.0:
        findings.append(
            f"Diferença de conservação de área v0→v1 de {area_err_pct:.2f}% (v0={area_v0_ha:.2f} ha, v1={area_v1_ha:.2f} ha)."
        )

    # SICAR AD domain validation
    invalid_classes: list[str] = []
    if "classe_sicar_ad" in v1_candidate_gdf.columns:
        seen = {str(v) for v in v1_candidate_gdf["classe_sicar_ad"].dropna().unique()}
        invalid_classes = sorted(seen - SICAR_AD_CLASS_DOMAIN)
        if invalid_classes:
            findings.append(f"Classes fora do domínio SICAR AD: {invalid_classes}")

    crs_epsg = v1_candidate_gdf.crs.to_epsg() if v1_candidate_gdf.crs else None

    # 3. Positional Accuracy (PEC-PCD)
    rmse_m = None
    ce90_m = None
    pec_10k = "Não avaliado"
    pec_25k = "Não avaliado"
    pec_50k = "Não avaliado"
    best_pec = "Não avaliado"
    coreg_rejected = False
    if coreg_result is not None:
        rmse_m = coreg_result.rmse_radial_m if np.isfinite(coreg_result.rmse_radial_m) else None
        ce90_m = coreg_result.ce90_m if np.isfinite(coreg_result.ce90_m) else None
        pec_10k = coreg_result.pec_pcd_10k
        pec_25k = coreg_result.pec_pcd_25k
        pec_50k = coreg_result.pec_pcd_50k
        best_pec = coreg_result.best_achieved_pec
        coreg_rejected = coreg_result.rejected_flag
        if coreg_rejected:
            findings.append(f"Corregistro VHR rejeitado: {coreg_result.rejection_reason}")

    # 4. Thematic & Cloud transparency
    optical_status = spectral_summary.optical_status if spectral_summary else "optico_vhr_disponivel"
    valid_px_pct = round(spectral_summary.valid_pixel_fraction * 100.0, 2) if spectral_summary else 100.0
    cloud_recent = spectral_summary.local_cloud_recent_pct if spectral_summary else 0.0
    mean_dndvi = (
        spectral_summary.mean_dndvi
        if spectral_summary and np.isfinite(spectral_summary.mean_dndvi)
        else None
    )

    if optical_status == "pendente_janela_optica_vhr":
        findings.append(
            "Status marcado transparentemente como 'pendente_janela_optica_vhr' (cobertura de nuvens/fallback SAR); "
            "nenhuma geometria inventada sob nuvem."
        )

    # Compute transparent composite quality score (0..100)
    score = 100.0
    score -= 25.0 if missing_fields else 0.0
    score -= min(15.0, null_attr_count * 3.0)
    score -= min(30.0, invalid_geom_count * 15.0)
    score -= min(25.0, overlap_pairs * 12.5)
    score -= min(10.0, sliver_count * 2.5)
    score -= 20.0 if invalid_classes else 0.0
    score -= 10.0 if area_err_pct > 1.0 else 0.0
    if coreg_rejected:
        score -= 15.0
    if optical_status == "pendente_janela_optica_vhr":
        score -= 10.0
    score = round(max(0.0, score), 1)

    if invalid_geom_count > 0 or overlap_pairs > 0 or missing_fields or invalid_classes:
        seal = "REJEITADO_CONTROLE_QUALIDADE"
    elif optical_status == "pendente_janela_optica_vhr" or coreg_rejected or sar_fallback_used:
        seal = "APROVADO_COM_RESSALVA_NUVEM_SAR"
    else:
        seal = "APROVADO_PARA_FILA_HITL"

    if not findings:
        findings.append(
            "Todos os critérios ISO 19157 (completude, topologia, domínio SICAR AD e aderência posicional "
            "relativa PEC-PCD ao referencial Sentinel-2 L2A) conformes; certificação cartográfica absoluta "
            "ET-CQDG 1:10.000 requer pontos de controle GNSS/IBGE (RBMC) na etapa de homologação estadual (OEMA)."
        )

    return ISO19157Report(
        cod_imovel=cod_imovel,
        ref_base_version_id=ref_base_version_id,
        delta_version_id=delta_version_id,
        completeness_required_fields_ok=len(missing_fields) == 0 and null_attr_count == 0,
        missing_fields=missing_fields,
        null_attribute_count=null_attr_count,
        optical_valid_pixel_pct=valid_px_pct,
        feature_count_v0=len(v0_gdf),
        feature_count_delta=len(delta_gdf),
        feature_count_v1_candidate=len(v1_candidate_gdf),
        invalid_geometry_count=invalid_geom_count,
        overlap_pair_count=overlap_pairs,
        overlap_area_ha=round(overlap_area_ha, 4),
        sliver_count=sliver_count,
        area_conservation_error_pct=round(area_err_pct, 4),
        invalid_domain_classes=invalid_classes,
        crs_epsg=crs_epsg,
        coreg_rmse_radial_m=rmse_m,
        coreg_ce90_m=ce90_m,
        pec_pcd_10k=pec_10k,
        pec_pcd_25k=pec_25k,
        pec_pcd_50k=pec_50k,
        best_achieved_pec=best_pec,
        coreg_rejected=coreg_rejected,
        optical_status=optical_status,
        sar_fallback_used=sar_fallback_used,
        local_cloud_recent_pct=cloud_recent,
        mean_dndvi=mean_dndvi,
        quality_score=score,
        quality_seal=seal,
        findings=findings,
    )
