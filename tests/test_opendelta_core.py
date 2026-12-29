# SPDX-License-Identifier: GPL-3.0-or-later
"""Comprehensive unit and real-pilot integrity test suite for OpenDelta-VHR."""

from __future__ import annotations

import json
import os
from pathlib import Path

import geopandas as gpd
import numpy as np
import pytest
from PIL import Image
from rasterio.transform import from_origin
from scipy.ndimage import shift as ndimage_shift
from shapely.geometry import Polygon, box

from opendelta_vhr.benchmark import (
    aggregate_biome_benchmark,
    compute_bitemporal_sar_delta_metrics,
    compute_confusion_matrix_vs_prodes,
)
from opendelta_vhr.config import (
    BYOKeyProviderConfig,
    CutoffPreset,
    OpenDeltaConfig,
    POST_NICFI_NOTICE,
)
from opendelta_vhr.coregister import (
    apply_shift_to_transform,
    classify_pec_pcd_scale,
    coregister_subpixel,
)
from opendelta_vhr.delta_engine import (
    build_frozen_v0_baseline,
    compute_nbr,
    compute_ndvi,
    compute_scl_cloud_mask,
    compute_v0_fingerprint,
    export_deltapack,
    extract_spectral_delta_polygons,
    perform_topological_surgery,
)
from opendelta_vhr.dossier import (
    DossierImagePanel,
    generate_visual_dossier_html,
    save_rgb_cutout_png,
)
from opendelta_vhr.iso19157 import validate_deltapack_iso19157
from opendelta_vhr.qgis_plugin.opendelta_hitl.audit_log import (
    append_hitl_decision,
    verify_hitl_audit_chain,
)
from opendelta_vhr.stac import (
    BYOKeySTACProvider,
    CascadeSelection,
    CbersProcessingLevelError,
    OpenSTACClient,
    STACScene,
    validate_cbers4a_l4_item,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
PILOT_ROOT = REPO_ROOT / "pilot_outputs"


# ---------------------------------------------------------------------------
# 1. Config, DPG License Guardrails, Cutoff Date & BYO-Key
# ---------------------------------------------------------------------------


def test_cutoff_date_parametrizable_and_forbidden_sources_blocked() -> None:
    cfg_cmn = OpenDeltaConfig(cutoff_date=CutoffPreset.CMN_5303.value)
    assert cfg_cmn.cutoff_date == "2019-07-31"

    cfg_eudr = OpenDeltaConfig(cutoff_date=CutoffPreset.EUDR_2025_2650.value, jurisdiction_code="CO-RURAL")
    assert cfg_eudr.cutoff_date == "2020-12-31"
    assert cfg_eudr.jurisdiction_code == "CO-RURAL"

    cfg_custom = OpenDeltaConfig(cutoff_date="2022-06-30")
    assert cfg_custom.cutoff_date == "2022-06-30"

    for forbidden in ("google_earth_engine", "alphaearth", "sen2sr", "fabdem", "omnicloudmask_v1", "nicfi_free"):
        with pytest.raises(ValueError, match="bloqueada"):
            cfg_cmn.assert_source_allowed(forbidden)


def test_byo_key_connector_env_resolution(monkeypatch: pytest.MonkeyPatch) -> None:
    prov_cfg = BYOKeyProviderConfig(
        provider_name="planet_tfo",
        protocol="tms",
        endpoint_url="https://tiles.example.org/{z}/{x}/{y}.png",
        api_key_env_var="OPENDELTA_TEST_BYO_KEY",
        nominal_gsd_m=3.0,
    )
    conn = BYOKeySTACProvider(prov_cfg)
    monkeypatch.delenv("OPENDELTA_TEST_BYO_KEY", raising=False)
    assert conn.is_configured() is False
    assert conn.search_scenes((-45.3, -12.95, -45.2, -12.9), "2025-01-01", "2026-01-01") == []

    monkeypatch.setenv("OPENDELTA_TEST_BYO_KEY", "secret-state-token")
    assert conn.is_configured() is True
    assert prov_cfg.build_headers()["Authorization"] == "Bearer secret-state-token"
    scenes = conn.search_scenes((-45.3, -12.95, -45.2, -12.9), "2025-01-01", "2026-01-01")
    assert len(scenes) == 1
    assert scenes[0]["processing_level"] == "BYO-TMS"


# ---------------------------------------------------------------------------
# 2. Strict CBERS-4A Level-4 Guardrail (Rejects L2 / L2B / L1 / Unverified)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "item,collection",
    [
        ({"id": "CBERS_4A_WPM_20250601_204_129_L2", "properties": {}}, "CB4A-WPM-L2-DN-1"),
        ({"id": "CBERS_4A_WPM_20250601_204_129_L2B", "properties": {}}, "CB4A-WPM-L2-DN-1"),
        ({"id": "CBERS_4A_WPM_20250601_204_129", "properties": {"processing:level": "L2B"}}, "CB4A-WPM"),
        ({"id": "CBERS_4A_WPM_20250601_204_129_L1", "properties": {}}, "CB4A-WPM-L1-1"),
        ({"id": "CBERS_4A_WPM_20250601_204_129_UNKNOWN", "properties": {}}, "CB4A-WPM-UNKNOWN"),
    ],
)
def test_cbers4a_rejects_non_l4(item: dict, collection: str) -> None:
    with pytest.raises(CbersProcessingLevelError):
        validate_cbers4a_l4_item(item, collection=collection)


def test_cbers4a_accepts_only_verified_l4() -> None:
    lvl_dn = validate_cbers4a_l4_item(
        {"id": "CBERS_4A_WPM_20261009_203_129_L4", "properties": {}},
        collection="CB4A-WPM-L4-DN-1",
    )
    assert lvl_dn == "L4"

    lvl_fused = validate_cbers4a_l4_item(
        {"id": "CBERS4A_WPM_PCA_RGB321_20261009_203_129", "properties": {}},
        collection="CB4A-WPM-PCA-FUSED-1",
    )
    assert lvl_fused == "L4-PCA-FUSED"


def test_cbers4a_pre_launch_date_returns_empty() -> None:
    """Honest temporal boundary: CBERS-4A launched 2019-12-20, cannot cover July 2019 or 2008."""
    with OpenSTACClient() as client:
        scenes, rejected = client.search_cbers4a_l4((-45.3, -12.95, -45.2, -12.9), "2019-01-01", "2019-07-31")
        assert scenes == []
        assert rejected == 0


# ---------------------------------------------------------------------------
# 3. Sub-Pixel Phase Correlation Coregistration & Honest PEC-PCD (ET-CQDG)
# ---------------------------------------------------------------------------


def test_coregister_subpixel_recovers_known_shift_and_pec_pcd() -> None:
    rng = np.random.default_rng(42)
    h, w = 180, 180
    # Structured landscape pattern (agricultural fields + roads + rivers) for sharp phase correlation
    ref = np.zeros((h, w), dtype=np.float64)
    ref[20:80, 20:90] = 0.7
    ref[95:155, 40:140] = 0.45
    ref[10:170, 110:115] = 0.95
    ref[60:64, 10:170] = 0.9
    ref += rng.normal(0.0, 0.03, size=(h, w))
    ref = np.clip(ref, 0.05, 1.0)

    # Shift target by +2.4 px in X (+24m) and -1.6 px in Y (-16m row -> +16m north)
    true_dx_px = 2.4
    true_dy_px = -1.6
    pixel_size_m = 10.0
    tgt = ndimage_shift(ref, shift=(true_dy_px, true_dx_px), order=3, mode="nearest")
    # Simulate slight radiometric contrast change across sensors
    tgt = np.clip(tgt * 1.15 + 0.04, 0.05, 1.5)

    res = coregister_subpixel(ref, tgt, pixel_size_m=pixel_size_m, max_shift_m=80.0, grid_divisions=3)
    assert not res.rejected_flag
    assert abs(res.shift_x_m - (true_dx_px * pixel_size_m)) < 2.5
    assert abs(res.shift_y_m - (-true_dy_px * pixel_size_m)) < 2.5
    assert res.rmse_radial_m < 4.5
    assert res.confidence > 0.4
    assert "Classe" in res.pec_pcd_25k

    # Verify affine shift application modifies only geotransform origin (zero synthetic pixels)
    orig_tf = from_origin(500000.0, 8600000.0, 2.0, 2.0)
    shifted_tf = apply_shift_to_transform(orig_tf, res.shift_x_m, res.shift_y_m)
    assert shifted_tf.a == orig_tf.a
    assert shifted_tf.e == orig_tf.e
    assert pytest.approx(shifted_tf.c) == orig_tf.c - res.shift_x_m
    assert pytest.approx(shifted_tf.f) == orig_tf.f - res.shift_y_m


def test_coregister_rejects_flat_cloudy_image_and_pec_pcd_thresholds() -> None:
    flat = np.zeros((100, 100), dtype=np.float32)
    res = coregister_subpixel(flat, flat, pixel_size_m=10.0)
    assert res.rejected_flag is True
    assert res.pec_pcd_10k_class_a_achieved is False

    # Honest ET-CQDG scale classification checks
    assert classify_pec_pcd_scale(1.5, 2.3, "1:10.000") == "Classe A (1:10.000)"
    assert classify_pec_pcd_scale(2.2, 3.3, "1:10.000") == "Classe B (1:10.000)"
    assert classify_pec_pcd_scale(4.0, 6.1, "1:25.000") == "Classe A (1:25.000)"
    assert classify_pec_pcd_scale(12.0, 18.2, "1:25.000") == "Classe C (1:25.000)"


# ---------------------------------------------------------------------------
# 4. Change-First Delta, Immutable v0 Topological Surgery & ISO 19157
# ---------------------------------------------------------------------------


def test_topological_surgery_preserves_immutable_v0_and_passes_iso19157(tmp_path: Path) -> None:
    # Property polygon in EPSG:4326 (~2 km x 2 km in Bahia)
    prop_poly = box(-45.26, -12.95, -45.24, -12.93)
    v0_gdf, version_id, v0_sha = build_frozen_v0_baseline(
        cod_imovel="BA-TEST-0001",
        property_geom_wgs84=prop_poly,
        baseline_date="2008-07-22",
    )
    v0_before_id, v0_before_sha = compute_v0_fingerprint(v0_gdf, "2008-07-22")
    assert v0_before_id == version_id
    assert v0_before_sha == v0_sha

    # Build synthetic 10m-like EPSG:4326 grid with strong deforestation patch inside property
    h, w = 120, 120
    px_deg = 0.03 / 120.0
    tf = from_origin(-45.265, -12.925, px_deg, px_deg)
    ndvi_2019 = np.full((h, w), 0.72, dtype=np.float32)
    ndvi_2026 = np.full((h, w), 0.70, dtype=np.float32)
    # Clear-cut patch (~30x30 px) inside property
    ndvi_2026[40:75, 45:80] = 0.22

    delta_recs, dndvi, spec = extract_spectral_delta_polygons(
        ndvi_anchor=ndvi_2019,
        ndvi_recent=ndvi_2026,
        transform=tf,
        crs="EPSG:4326",
        property_geom_wgs84=prop_poly,
        config=OpenDeltaConfig(min_delta_polygon_ha=0.5),
    )
    assert len(delta_recs) >= 1
    assert spec.changed_area_ha > 20.0
    assert spec.optical_status == "optico_vhr_disponivel"

    delta_gdf, v1_gdf = perform_topological_surgery(
        v0_gdf=v0_gdf,
        delta_records=delta_recs,
        cod_imovel="BA-TEST-0001",
        ref_base_version_id=version_id,
        v0_sha256=v0_sha,
        cutoff_date="2019-07-31",
        coreg_result=None,
        optical_status=spec.optical_status,
    )

    # Confirm v0 was NEVER mutated
    v0_after_id, v0_after_sha = compute_v0_fingerprint(v0_gdf, "2008-07-22")
    assert v0_after_sha == v0_before_sha
    assert len(delta_gdf) == len(delta_recs)
    assert all(delta_gdf["ref_base_version_id"] == version_id)

    # ISO 19157 validation must report zero invalid geometries, zero overlaps, and clean area conservation
    report = validate_deltapack_iso19157(
        cod_imovel="BA-TEST-0001",
        ref_base_version_id=version_id,
        v0_gdf=v0_gdf,
        delta_gdf=delta_gdf,
        v1_candidate_gdf=v1_gdf,
        spectral_summary=spec,
    )
    assert report.invalid_geometry_count == 0
    assert report.overlap_pair_count == 0
    assert report.area_conservation_error_pct < 0.5
    assert report.invalid_domain_classes == []
    assert report.quality_seal == "APROVADO_PARA_FILA_HITL"

    # Export DeltaPack and verify layers exist in GeoPackage
    artifacts = export_deltapack(
        output_dir=tmp_path,
        cod_imovel="BA-TEST-0001",
        v0_gdf=v0_gdf,
        delta_gdf=delta_gdf,
        v1_candidate_gdf=v1_gdf,
        ref_base_version_id=version_id,
        v0_sha256=v0_sha,
        cutoff_date="2019-07-31",
        spectral_summary=spec,
    )
    assert artifacts.gpkg_path.exists()
    assert artifacts.geoparquet_path.exists()
    assert len(artifacts.gpkg_sha256) == 64
    v0_loaded = gpd.read_file(artifacts.gpkg_path, layer="base_ref_v0_immutable")
    assert len(v0_loaded) == 1


def test_persistent_cloud_marks_pendente_janela_optica_and_never_fabricates_polygons() -> None:
    prop_poly = box(-49.12, -2.46, -49.10, -2.44)
    tf = from_origin(-49.125, -2.435, 0.03 / 60.0, 0.03 / 60.0)
    ndvi_a = np.full((60, 60), 0.78, dtype=np.float32)
    ndvi_r = np.full((60, 60), 0.15, dtype=np.float32)
    # 90% clouds in SCL (class 9 = cloud high probability)
    scl = np.full((60, 60), 9, dtype=np.uint8)
    valid_mask, cloud_pct = compute_scl_cloud_mask(scl)
    assert cloud_pct == 100.0

    recs, _, spec = extract_spectral_delta_polygons(
        ndvi_anchor=ndvi_a,
        ndvi_recent=ndvi_r,
        transform=tf,
        crs="EPSG:4326",
        property_geom_wgs84=prop_poly,
        valid_mask=valid_mask,
        local_cloud_recent_pct=cloud_pct,
    )
    assert recs == []
    assert spec.optical_status == "pendente_janela_optica_vhr"
    assert spec.changed_area_ha == 0.0


def test_iso19157_detects_overlaps_and_invalid_domain() -> None:
    p1 = box(-45.26, -12.95, -45.245, -12.93)
    p2 = box(-45.255, -12.95, -45.24, -12.93)  # overlaps p1!
    bad_v1 = gpd.GeoDataFrame(
        [
            {
                "cod_imovel": "BA-BAD",
                "ref_base_version_id": "v0-test",
                "cutoff_date": "2019-07-31",
                "classe_sicar_ad": "CLASSE_INEXISTENTE",
                "hitl_status": "pendente_revisao_humana",
            },
            {
                "cod_imovel": "BA-BAD",
                "ref_base_version_id": "v0-test",
                "cutoff_date": "2019-07-31",
                "classe_sicar_ad": "VEGETACAO_NATIVA",
                "hitl_status": "pendente_revisao_humana",
            },
        ],
        geometry=[p1, p2],
        crs="EPSG:4326",
    )
    v0 = gpd.GeoDataFrame(
        [{"cod_imovel": "BA-BAD", "classe_sicar_ad": "VEGETACAO_NATIVA"}],
        geometry=[box(-45.26, -12.95, -45.24, -12.93)],
        crs="EPSG:4326",
    )
    report = validate_deltapack_iso19157("BA-BAD", "v0-test", v0, bad_v1.iloc[:1], bad_v1)
    assert report.overlap_pair_count == 1
    assert "CLASSE_INEXISTENTE" in report.invalid_domain_classes
    assert report.quality_seal == "REJEITADO_CONTROLE_QUALIDADE"


# ---------------------------------------------------------------------------
# 5. Dossier Neutrality (Do No Harm / No OCR Legal Decision) & PyQGIS HITL Log
# ---------------------------------------------------------------------------


def test_dossier_neutrality_and_hitl_audit_chain(tmp_path: Path) -> None:
    prop_poly = box(-45.26, -12.95, -45.24, -12.93)
    v0_gdf, version_id, v0_sha = build_frozen_v0_baseline("BA-DOSSIER-1", prop_poly)
    tf = from_origin(-45.265, -12.925, 0.03 / 64.0, 0.03 / 64.0)
    band = np.linspace(100, 2000, 64 * 64, dtype=np.uint16).reshape(64, 64)
    png_path = save_rgb_cutout_png(band, band, band, tf, "EPSG:4326", tmp_path / "panel.png")

    delta_gdf, v1_gdf = perform_topological_surgery(
        v0_gdf, [], "BA-DOSSIER-1", version_id, v0_sha, "2019-07-31", None, "optico_vhr_disponivel"
    )
    _, _, spec = extract_spectral_delta_polygons(
        np.full((64, 64), 0.6, dtype=np.float32),
        np.full((64, 64), 0.6, dtype=np.float32),
        tf,
        "EPSG:4326",
        prop_poly,
    )
    deltapack = export_deltapack(tmp_path, "BA-DOSSIER-1", v0_gdf, delta_gdf, v1_gdf, version_id, v0_sha, "2019-07-31", spec)
    iso = validate_deltapack_iso19157("BA-DOSSIER-1", version_id, v0_gdf, delta_gdf, v1_gdf, spectral_summary=spec)

    cascade = CascadeSelection(None, None, None, None, None)
    dossier = generate_visual_dossier_html(
        output_path=tmp_path / "dossier.html",
        property_meta={"municipio": "São Desidério", "uf": "BA", "bioma": "Cerrado", "area_ha": 499.6, "m_fiscal": 7.69, "status_imovel": "AT"},
        cascade=cascade,
        coreg=None,
        deltapack=deltapack,
        iso_report=iso,
        panels=[
            DossierImagePanel("Teste", "Sub", "CBERS-4A WPM L4 · 2m", "2026-10-09", png_path, "alt")
        ],
    )
    html_text = dossier.html_path.read_text(encoding="utf-8")
    assert "data:image/png;base64," in html_text
    assert "ASV-washing" not in html_text
    assert "Nenhuma decisão jurídica automatizada por OCR" in html_text
    assert "CBERS-4A WPM L4" in html_text

    # PyQGIS HITL hash-chained audit trail
    log_path = tmp_path / "hitl_audit_log.jsonl"
    e1 = append_hitl_decision(
        log_path, "BA-DOSSIER-1_D001", "BA-DOSSIER-1", version_id,
        "APROVADO_HITL", "OEMA-BA-1042", "INEMA-2026/001", "Confirmado em CBERS-4A 2m"
    )
    e2 = append_hitl_decision(
        log_path, "BA-DOSSIER-1_D001", "BA-DOSSIER-1", version_id,
        "PROTOCOLO_ESTADUAL_ANEXADO", "OEMA-BA-1042", "INEMA-2026/001", "Protocolo anexado"
    )
    assert e2.prev_entry_sha256 == e1.entry_sha256
    ok, count = verify_hitl_audit_chain(log_path)
    assert ok is True and count == 2


# ---------------------------------------------------------------------------
# 6. Confusion Matrix Benchmark (EPSG:6933) & Bitemporal SAR Δγ0 Unit Tests
# ---------------------------------------------------------------------------


def test_confusion_matrix_vs_prodes_and_aggregate() -> None:
    prop = box(-45.26, -12.95, -45.24, -12.93)
    # PRODES covers left half of property; Delta covers middle half (50% overlap -> TP=50%, FP=50%, FN=50%)
    prodes_poly = box(-45.26, -12.95, -45.25, -12.93)
    delta_poly = box(-45.255, -12.95, -45.245, -12.93)

    prodes_gdf = gpd.GeoDataFrame([{"year": 2024}], geometry=[prodes_poly], crs="EPSG:4326")
    delta_gdf = gpd.GeoDataFrame([{"delta_id": "D001"}], geometry=[delta_poly], crs="EPSG:4326")

    cm = compute_confusion_matrix_vs_prodes(
        slug="test_cerrado",
        cod_imovel="BA-TEST-CM",
        bioma="Cerrado",
        uf="BA",
        municipio="São Desidério",
        property_geom_wgs84=prop,
        delta_gdf=delta_gdf,
        prodes_gdf=prodes_gdf,
    )
    assert cm.equal_area_crs == "EPSG:6933"
    assert cm.tp_ha > 0 and cm.fp_ha > 0 and cm.fn_ha > 0
    assert cm.precision == pytest.approx(0.5, abs=0.02)
    assert cm.recall == pytest.approx(0.5, abs=0.02)
    assert cm.f1 == pytest.approx(0.5, abs=0.02)
    assert cm.iou == pytest.approx(1.0 / 3.0, abs=0.02)

    agg = aggregate_biome_benchmark([cm])
    assert agg["n_biomes"] == 1
    assert agg["equal_area_crs"] == "EPSG:6933"
    assert agg["aggregate"]["micro_f1"] == pytest.approx(cm.f1, abs=1e-4)
    assert agg["aggregate"]["macro_iou"] == pytest.approx(cm.iou, abs=1e-4)


def test_bitemporal_sar_delta_gamma0_metrics() -> None:
    shape = (40, 40)
    prop_mask = np.ones(shape, dtype=bool)
    prodes_mask = np.zeros(shape, dtype=bool)
    prodes_mask[10:30, 10:30] = True  # 400 px deforested

    # Pre-2019: forest canopy (-12 dB VH, -6 dB VV)
    vh_pre = np.full(shape, 10.0 ** (-12.0 / 10.0), dtype=np.float32)
    vv_pre = np.full(shape, 10.0 ** (-6.0 / 10.0), dtype=np.float32)
    # Recent 2026: -3 dB backscatter drop inside PRODES, stable outside
    vh_rec = vh_pre.copy()
    vv_rec = vv_pre.copy()
    vh_rec[prodes_mask] = 10.0 ** (-15.0 / 10.0)
    vv_rec[prodes_mask] = 10.0 ** (-9.0 / 10.0)

    sar = compute_bitemporal_sar_delta_metrics(
        vv_pre_linear=vv_pre,
        vv_rec_linear=vv_rec,
        vh_pre_linear=vh_pre,
        vh_rec_linear=vh_rec,
        prop_mask=prop_mask,
        prodes_mask=prodes_mask,
        pixel_area_ha=0.01,
        sar_drop_threshold_db=-2.0,
    )
    assert sar["vh_inside_prodes"]["delta_gamma0_mean_db"] == pytest.approx(-3.0, abs=0.05)
    assert sar["vv_inside_prodes"]["delta_gamma0_mean_db"] == pytest.approx(-3.0, abs=0.05)
    assert sar["vh_outside_prodes"]["delta_gamma0_mean_db"] == pytest.approx(0.0, abs=0.05)
    assert sar["vh_prodes_vs_stable_contrast_db"] == pytest.approx(-3.0, abs=0.05)
    assert sar["sar_structural_drop_inside_prodes_ha"] == pytest.approx(4.0, abs=0.01)


# ---------------------------------------------------------------------------
# 7. Real 6-Biome Satellite Pilot, Confusion Matrix & Cloudy SAR Integrity
# ---------------------------------------------------------------------------


def test_real_pilot_outputs_integrity() -> None:
    metrics_path = PILOT_ROOT / "pilot_metrics.json"
    if not metrics_path.exists():
        pytest.skip("pilot_outputs/pilot_metrics.json ainda não gerado nesta execução.")

    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    assert metrics["license"] == "GPL-3.0-or-later"
    assert metrics["cutoff_date"] == "2019-07-31"
    assert len(metrics["pilots"]) == 6

    biomes = {p["property"]["bioma"] for p in metrics["pilots"]}
    assert biomes == {
        "Cerrado",
        "Amazônia Legal",
        "Mata Atlântica",
        "Caatinga",
        "Pantanal",
        "Pampa",
    }

    # Verify 6-biome confusion matrix benchmark vs PRODES in EPSG:6933
    bench = metrics["benchmark_6_biomas"]
    assert bench["n_biomes"] == 6
    assert bench["equal_area_crs"] == "EPSG:6933"
    assert len(bench["per_biome"]) == 6
    agg = bench["aggregate"]
    assert agg["prodes_ha"] > 500.0
    assert agg["tp_ha"] > 0.0
    assert 0.0 < agg["micro_f1"] <= 1.0
    assert 0.0 < agg["micro_iou"] <= 1.0

    # Verify empirical cloudy (>70%) Amazonian SAR bitemporal validation
    sar_val = metrics["cloudy_sar_validation"]
    opt_cloudy = sar_val["cloudy_optical_scene"]
    assert opt_cloudy["scene_cloud_cover_pct"] > 70.0
    assert opt_cloudy["local_scl_cloud_pct"] > 70.0
    assert opt_cloudy["optical_status_triggered"] == "pendente_janela_optica_vhr"
    assert opt_cloudy["fabricated_optical_polygons"] == 0
    sar_met = sar_val["sar_bitemporal_metrics"]
    assert sar_met["vh_inside_prodes"]["delta_gamma0_mean_db"] < 0.0
    assert sar_met["vv_inside_prodes"]["delta_gamma0_mean_db"] < 0.0
    assert sar_met["vh_prodes_vs_stable_contrast_db"] < 0.0

    for p in metrics["pilots"]:
        # Real STAC scenes captured (S2 anchor 2019 + S2 recent + CBERS-4A L4 2m)
        assert p["stac_scenes"]["s2_anchor"] is not None
        assert p["stac_scenes"]["s2_anchor"]["acquisition_date"] <= "2019-07-31"
        assert p["stac_scenes"]["s2_recent"] is not None
        assert p["stac_scenes"]["cbers4a_l4_fused"] is not None
        assert "L4" in p["stac_scenes"]["cbers4a_l4_fused"]["processing_level"]

        # Amazonia pilot must have triggered and fetched real Sentinel-1 RTC SAR
        if p["property"]["bioma"] == "Amazônia Legal":
            assert p["stac_scenes"]["sar_fallback_triggered"] is True
            assert p["stac_scenes"]["sentinel1_sar"] is not None

        # DeltaPack GeoPackage & ISO 19157 integrity
        gpkg = PILOT_ROOT / p["deltapack"]["gpkg_path"]
        assert gpkg.exists()
        assert p["iso19157"]["invalid_geometry_count"] == 0
        assert p["iso19157"]["overlap_pair_count"] == 0

        # Real PNG cutouts exist and are non-blank RGB images
        for key, rel_png in p["artifacts"]["pngs"].items():
            png_file = PILOT_ROOT / rel_png
            assert png_file.exists(), f"PNG ausente: {png_file}"
            arr = np.asarray(Image.open(png_file))
            assert arr.ndim == 3 and arr.shape[2] == 3
            assert float(arr.std()) > 10.0, f"PNG {key} parece vazio/uniforme (std={arr.std()})"

        # Self-contained HTML dossier exists and respects < 5 MB git hygiene
        dossier_html = PILOT_ROOT / p["artifacts"]["dossier_html"]
        assert dossier_html.exists()
        assert dossier_html.stat().st_size < 5 * 1024 * 1024
        assert "ASV-washing" not in dossier_html.read_text(encoding="utf-8")
