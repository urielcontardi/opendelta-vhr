# SPDX-License-Identifier: GPL-3.0-or-later
"""API and Web Workbench test suite for OpenDelta-VHR."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from opendelta_vhr.api.main import create_app
from opendelta_vhr.qgis_plugin.opendelta_hitl.audit_log import verify_hitl_audit_chain

REPO_ROOT = Path(__file__).resolve().parent.parent
PILOT_ROOT = REPO_ROOT / "pilot_outputs"


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    hitl_log = tmp_path / "hitl_web_audit.jsonl"
    app = create_app(pilot_root=PILOT_ROOT, hitl_log_path=hitl_log)
    return TestClient(app)


def test_health_and_static_workbench(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {
        "status": "ok",
        "service": "opendelta-vhr",
        "version": "1.0.0",
        "license": "GPL-3.0-or-later",
        "challenge": "InovaCAR Desafio 2",
    }

    home = client.get("/")
    assert home.status_code == 200
    assert "OpenDelta-VHR" in home.text
    assert "Comparador 2m" in home.text

    css = client.get("/static/styles.css")
    assert css.status_code == 200
    assert "#166534" in css.text

    js = client.get("/static/app.js")
    assert js.status_code == 200
    assert "/api/v1/pilots" in js.text


def test_list_and_detail_pilots_and_media(client: TestClient) -> None:
    resp = client.get("/api/v1/pilots")
    assert resp.status_code == 200
    body = resp.json()
    assert body["license"] == "GPL-3.0-or-later"
    assert body["count"] == 6
    slugs = [p["pilot_id"] for p in body["pilots"]]
    assert slugs == [
        "cerrado_ba_sao_desiderio",
        "amazonia_pa_moju",
        "mata_atlantica_ba_encruzilhada",
        "caatinga_ce_santa_quiteria",
        "pantanal_ms_corumba",
        "pampa_rs_sao_gabriel",
    ]
    assert body["benchmark_6_biomas"]["n_biomes"] == 6
    assert body["cloudy_sar_validation"]["cloudy_optical_scene"]["optical_status_triggered"] == "pendente_janela_optica_vhr"

    # Dedicated benchmark endpoint
    bench_resp = client.get("/api/v1/benchmark")
    assert bench_resp.status_code == 200
    bench_body = bench_resp.json()
    assert bench_body["benchmark_6_biomas"]["n_biomes"] == 6
    assert bench_body["benchmark_6_biomas"]["equal_area_crs"] == "EPSG:6933"
    assert bench_body["cloudy_sar_validation"]["cloudy_optical_scene"]["fabricated_optical_polygons"] == 0

    # Check São Desidério/BA detail + real media PNG + vector overlays
    ba = client.get("/api/v1/pilots/cerrado_ba_sao_desiderio")
    assert ba.status_code == 200
    ba_data = ba.json()
    assert ba_data["property"]["uf"] == "BA"
    assert ba_data["iso19157"]["quality_score"] == 100.0
    assert ba_data["summary_badges"]["prodes_adherence_pct"] == 97.7
    assert ba_data["summary_badges"]["prodes_f1_pct"] > 90.0
    assert len(ba_data["delta_polygons"]) == 4
    assert len(ba_data["vector_overlays"]["car_v0"]) == 1
    assert len(ba_data["vector_overlays"]["delta_v1"]) == 4
    assert "cbers4a_2m" in ba_data["media_urls"]

    png_resp = client.get(ba_data["media_urls"]["cbers4a_2m"])
    assert png_resp.status_code == 200
    assert png_resp.content.startswith(b"\x89PNG\r\n\x1a\n")

    # Check Moju/PA detail + SAR layer + lookup by cod_imovel
    pa = client.get("/api/v1/pilots/amazonia_pa_moju")
    assert pa.status_code == 200
    pa_data = pa.json()
    assert pa_data["stac_scenes"]["sar_fallback_triggered"] is True
    assert "sentinel1_sar" in pa_data["media_urls"]
    assert pa_data["coregistration"]["shift_y_m"] == pytest.approx(9.238, abs=0.01)

    # Check the 4 new biomes return valid detail + CBERS-4A 2m media PNG
    for slug in (
        "mata_atlantica_ba_encruzilhada",
        "caatinga_ce_santa_quiteria",
        "pantanal_ms_corumba",
        "pampa_rs_sao_gabriel",
    ):
        r = client.get(f"/api/v1/pilots/{slug}")
        assert r.status_code == 200
        d = r.json()
        assert d["iso19157"]["quality_score"] == 100.0
        assert "cbers4a_2m" in d["media_urls"]
        m_resp = client.get(d["media_urls"]["cbers4a_2m"])
        assert m_resp.status_code == 200
        assert m_resp.content.startswith(b"\x89PNG\r\n\x1a\n")

    cod_imovel = pa_data["property"]["cod_imovel"]
    pa_by_cod = client.get(f"/api/v1/pilots/{cod_imovel}")
    assert pa_by_cod.status_code == 200
    assert pa_by_cod.json()["pilot_id"] == "amazonia_pa_moju"

    missing = client.get("/api/v1/pilots/inexistente")
    assert missing.status_code == 404


def test_dossier_html_and_gpkg_download(client: TestClient) -> None:
    for pilot_id in (
        "cerrado_ba_sao_desiderio",
        "amazonia_pa_moju",
        "mata_atlantica_ba_encruzilhada",
        "caatinga_ce_santa_quiteria",
        "pantanal_ms_corumba",
        "pampa_rs_sao_gabriel",
    ):
        dossier_resp = client.get(f"/api/v1/pilots/{pilot_id}/dossier")
        assert dossier_resp.status_code == 200
        assert "text/html" in dossier_resp.headers["content-type"]
        assert "OpenDelta-VHR" in dossier_resp.text
        assert "Nenhuma decisão jurídica automatizada por OCR" in dossier_resp.text

        gpkg_resp = client.get(f"/api/v1/pilots/{pilot_id}/gpkg")
        assert gpkg_resp.status_code == 200
        assert gpkg_resp.content.startswith(b"SQLite format 3\x00")
        assert ".gpkg" in gpkg_resp.headers.get("content-disposition", "")


def test_hitl_decision_sha256_hash_chain(tmp_path: Path) -> None:
    log_path = tmp_path / "hitl_web_audit.jsonl"
    app = create_app(pilot_root=PILOT_ROOT, hitl_log_path=log_path)
    client = TestClient(app)

    # Empty initial state
    initial = client.get("/api/v1/hitl/log")
    assert initial.status_code == 200
    assert initial.json()["chain_valid"] is True
    assert initial.json()["total_entries"] == 0
    assert initial.json()["ocr_legal_decision_enabled"] is False

    # 1. Approve Delta v1 on BA
    r1 = client.post(
        "/api/v1/hitl/decision",
        json={
            "pilot_id": "cerrado_ba_sao_desiderio",
            "delta_id": "BA-2928901-5D6B5799F9B24475A042F72CC799EC03_D001",
            "decision": "APROVAR_DELTA_V1",
            "analyst_id": "OEMA-BA-LUANA-1042",
            "oema_protocol": "INEMA-BA-2026/004812",
            "technical_note": "Confirmado em CBERS-4A 2m corregistrado (RMSE 2,99 m).",
        },
    )
    assert r1.status_code == 201
    e1 = r1.json()["entry"]
    assert e1["decision"] == "APROVAR_DELTA_V1"
    assert e1["prev_entry_sha256"] == "GENESIS"
    assert len(e1["entry_sha256"]) == 64

    # 2. Attach state protocol on PA (chained to e1)
    r2 = client.post(
        "/api/v1/hitl/decision",
        json={
            "pilot_id": "amazonia_pa_moju",
            "delta_id": "PA-1504703-23D241AE20B94580974CF584DC9D2EA3_D001",
            "decision": "ANEXAR_PROTOCOLO_ESTADUAL",
            "analyst_id": "OEMA-PA-LUANA-1042",
            "oema_protocol": "SEMAS-PA-2026/019204",
            "technical_note": "Conferência manual do protocolo estadual sem OCR.",
        },
    )
    assert r2.status_code == 201
    e2 = r2.json()["entry"]
    assert e2["prev_entry_sha256"] == e1["entry_sha256"]
    assert r2.json()["chain_valid"] is True
    assert r2.json()["total_entries"] == 2

    # 3. Reject / Request new VHR window (chained to e2)
    r3 = client.post(
        "/api/v1/hitl/decision",
        json={
            "pilot_id": "amazonia_pa_moju",
            "delta_id": "PA-1504703-23D241AE20B94580974CF584DC9D2EA3_D002",
            "decision": "REJEITAR_PEDIR_VHR",
            "analyst_id": "OEMA-PA-LUANA-1042",
            "technical_note": "Sombra de nuvem sobre borda norte; solicitar próxima revisita CBERS-4A.",
        },
    )
    assert r3.status_code == 201
    e3 = r3.json()["entry"]
    assert e3["prev_entry_sha256"] == e2["entry_sha256"]

    # Verify cryptographic chain directly with PyQGIS audit_log verifier
    ok, count = verify_hitl_audit_chain(log_path)
    assert ok is True
    assert count == 3

    # Filter log by pilot_id
    pa_log = client.get("/api/v1/hitl/log?pilot_id=amazonia_pa_moju")
    assert pa_log.status_code == 200
    assert pa_log.json()["filtered_count"] == 2
    assert pa_log.json()["total_entries"] == 3

    # Invalid decision rejected with 422
    bad = client.post(
        "/api/v1/hitl/decision",
        json={
            "pilot_id": "cerrado_ba_sao_desiderio",
            "delta_id": "D001",
            "decision": "AUTO_OCR_CONDENAR",
            "analyst_id": "OEMA-BA-LUANA-1042",
        },
    )
    assert bad.status_code == 422


def test_byo_key_config_and_cutoff_presets(client: TestClient) -> None:
    default_resp = client.get("/api/v1/config/byo-key")
    assert default_resp.status_code == 200
    data = default_resp.json()
    assert data["runtime_config"]["cutoff_date"] == "2019-07-31"
    assert data["dpg_compliance"]["license"] == "GPL-3.0-or-later"
    assert data["dpg_compliance"]["zero_google_earth_engine"] is True
    assert data["dpg_compliance"]["zero_synthetic_pixels"] is True
    assert data["dpg_compliance"]["zero_fabdem"] is True
    assert "google_earth_engine" in data["forbidden_sources"]
    assert "sen2sr" in data["forbidden_sources"]
    assert "fabdem" in data["forbidden_sources"]
    assert "properties" in data["provider_schema"]
    assert len(data["provider_templates"]) == 4

    # EUDR preset
    eudr = client.get("/api/v1/config/byo-key?cutoff_date=2020-12-31&jurisdiction_code=EU-EUDR")
    assert eudr.status_code == 200
    assert eudr.json()["runtime_config"]["cutoff_date"] == "2020-12-31"
    assert eudr.json()["runtime_config"]["jurisdiction_code"] == "EU-EUDR"

    # Custom UN DPGA date (Indonesia)
    custom = client.get("/api/v1/config/byo-key?cutoff_date=2022-05-15&jurisdiction_code=ID-KPH")
    assert custom.status_code == 200
    assert custom.json()["runtime_config"]["cutoff_date"] == "2022-05-15"
    assert custom.json()["runtime_config"]["jurisdiction_code"] == "ID-KPH"

    # Invalid ISO date rejected with 422
    bad_date = client.get("/api/v1/config/byo-key?cutoff_date=31-07-2019")
    assert bad_date.status_code == 422
