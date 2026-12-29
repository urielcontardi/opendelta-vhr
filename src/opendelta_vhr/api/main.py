# SPDX-License-Identifier: GPL-3.0-or-later
"""FastAPI server for the OpenDelta-VHR Web Workbench (InovaCAR Challenge 2)."""

from __future__ import annotations

import json
import os
import threading
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from typing import Any

import geopandas as gpd
import rasterio
from fastapi import FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError
from pyproj import Transformer
from shapely.geometry import MultiPolygon, Polygon

from opendelta_vhr.config import (
    CBERS4A_LAUNCH_DATE,
    FORBIDDEN_SOURCES,
    POST_NICFI_NOTICE,
    SICAR_AD_CLASS_DOMAIN,
    BYOKeyProviderConfig,
    CutoffPreset,
    OpenDeltaConfig,
    RegulatoryContext,
)
from opendelta_vhr.qgis_plugin.opendelta_hitl.audit_log import (
    ALLOWED_HITL_DECISIONS,
    append_hitl_decision,
    verify_hitl_audit_chain,
)

PACKAGE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = PACKAGE_DIR.parent.parent
WEB_DIR = PACKAGE_DIR / "web"
DEFAULT_PILOT_ROOT = Path(os.environ.get("OPENDELTA_PILOT_ROOT", str(REPO_ROOT / "pilot_outputs")))
DEFAULT_HITL_LOG = Path(
    os.environ.get("OPENDELTA_HITL_LOG_PATH", str(DEFAULT_PILOT_ROOT / "hitl_web_audit.jsonl"))
)

_HITL_LOCK = threading.Lock()


class HITLDecisionRequest(BaseModel):
    """Payload to record an auditable human analyst decision (zero automated OCR)."""

    pilot_id: str | None = Field(default=None, description="Slug do piloto (opcional se cod_imovel informado).")
    delta_id: str = Field(..., min_length=1, max_length=160)
    cod_imovel: str | None = Field(default=None, max_length=160)
    ref_base_version_id: str | None = Field(default=None, max_length=160)
    decision: str = Field(..., description="APROVAR_DELTA_V1 | REJEITAR_PEDIR_VHR | ANEXAR_PROTOCOLO_ESTADUAL")
    analyst_id: str = Field(..., min_length=2, max_length=120)
    oema_protocol: str = Field(default="", max_length=160)
    technical_note: str = Field(default="", max_length=2000)


def _load_metrics(pilot_root: Path) -> dict[str, Any]:
    metrics_path = pilot_root / "pilot_metrics.json"
    if not metrics_path.exists():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Arquivo de métricas dos pilotos ausente em {metrics_path}.",
        )
    return json.loads(metrics_path.read_text(encoding="utf-8"))


def _build_layers_descriptor(pilot: dict[str, Any]) -> list[dict[str, Any]]:
    pngs: dict[str, str] = pilot.get("artifacts", {}).get("pngs", {})
    scenes: dict[str, Any] = pilot.get("stac_scenes", {})
    coreg: dict[str, Any] = pilot.get("coregistration", {})
    spec: dict[str, Any] = pilot.get("spectral_delta", {})

    layer_defs: list[tuple[str, str, str, dict[str, Any] | None]] = [
        (
            "s2_anchor",
            "Sentinel-2 2019 (10m · Âncora)",
            "Âncora óptica pré-corte CMN 5.303",
            scenes.get("s2_anchor"),
        ),
        (
            "s2_recent",
            "Sentinel-2 2026 (10m)",
            "Triagem óptica recente Change-First",
            scenes.get("s2_recent"),
        ),
        (
            "cbers4a_2m",
            "CBERS-4A WPM L4 (2m REAL corregistrado)",
            f"INPE CC-BY · ΔX {coreg.get('shift_x_m', 0):+.2f}m / ΔY {coreg.get('shift_y_m', 0):+.2f}m · RMSE rel. {coreg.get('rmse_radial_m', 0):.2f}m",
            scenes.get("cbers4a_l4_fused") or scenes.get("cbers4a_l4_dn"),
        ),
        (
            "dndvi",
            "ΔNDVI Change-First (10m)",
            f"ΔNDVI médio {spec.get('mean_dndvi', 0):+.3f} · {spec.get('changed_area_ha', 0):.1f} ha candidatos",
            scenes.get("s2_recent"),
        ),
        (
            "sentinel1_sar",
            "Sentinel-1 RTC SAR (Amazônia sob nuvem)",
            f"Banda C · VV {spec.get('sar_mean_vv_db')} dB / VH {spec.get('sar_mean_vh_db')} dB",
            scenes.get("sentinel1_sar"),
        ),
    ]

    layers: list[dict[str, Any]] = []
    for key, label, subtitle, scene in layer_defs:
        rel = pngs.get(key)
        if not rel:
            continue
        layers.append(
            {
                "key": key,
                "label": label,
                "subtitle": subtitle,
                "url": f"/media/{rel}",
                "scene_id": scene.get("scene_id") if scene else None,
                "sensor": scene.get("sensor") if scene else None,
                "acquisition_date": scene.get("acquisition_date") if scene else None,
                "processing_level": scene.get("processing_level") if scene else None,
                "nominal_gsd_m": scene.get("nominal_gsd_m") if scene else None,
                "cloud_cover_scene_pct": scene.get("cloud_cover_scene_pct") if scene else None,
                "catalog_url": scene.get("catalog_url") if scene else None,
            }
        )
    return layers


def _enrich_pilot(pilot: dict[str, Any], pilot_root: Path) -> dict[str, Any]:
    slug = pilot["slug"]
    prop = pilot.get("property", {})
    spec = pilot.get("spectral_delta", {})
    deltapack = pilot.get("deltapack", {})
    artifacts = pilot.get("artifacts", {})

    prodes_ha = float(prop.get("prodes_2019_area_ha") or 0.0)
    changed_ha = float(spec.get("changed_area_ha") or 0.0)
    prodes_adherence_pct: float | None = None
    if prodes_ha > 0:
        prodes_adherence_pct = round((changed_ha / prodes_ha) * 100.0, 1)

    gpkg_file = pilot_root / deltapack["gpkg_path"]
    gpkg_size_bytes = gpkg_file.stat().st_size if gpkg_file.exists() else 0

    media_urls = {k: f"/media/{v}" for k, v in artifacts.get("pngs", {}).items()}
    coreg = pilot.get("coregistration") or {}
    cm = pilot.get("confusion_matrix_prodes") or {}

    return {
        "pilot_id": slug,
        **pilot,
        "summary_badges": {
            "prodes_adherence_pct": prodes_adherence_pct,
            "area_ha": prop.get("area_ha"),
            "changed_area_ha": changed_ha,
            "shift_magnitude_m": coreg.get("shift_magnitude_m"),
            "sar_fallback_triggered": pilot.get("stac_scenes", {}).get("sar_fallback_triggered", False),
            "iso_score": pilot.get("iso19157", {}).get("quality_score"),
            "iso_seal": pilot.get("iso19157", {}).get("quality_seal"),
            "prodes_f1_pct": round(float(cm["f1"]) * 100.0, 1) if "f1" in cm else None,
            "prodes_iou_pct": round(float(cm["iou"]) * 100.0, 1) if "iou" in cm else None,
        },
        "media_urls": media_urls,
        "layers": _build_layers_descriptor(pilot),
        "dossier_url": f"/api/v1/pilots/{slug}/dossier",
        "gpkg_url": f"/api/v1/pilots/{slug}/gpkg",
        "gpkg_filename": gpkg_file.name,
        "gpkg_size_bytes": gpkg_size_bytes,
    }


def _geom_to_svg_paths(
    geom: Any,
    transformer: Transformer,
    inv_transform: Any,
    scale_x: float,
    scale_y: float,
) -> list[str]:
    """Convert a WGS84 Polygon/MultiPolygon to simplified SVG path strings in normalized coordinates."""
    paths: list[str] = []

    def _ring_to_cmd(coords: Any) -> str:
        pts: list[str] = []
        raw_coords = list(coords)
        # Light decimation for very dense rasterized contours while preserving shape
        step = max(1, len(raw_coords) // 180)
        sampled = raw_coords[::step]
        if sampled and sampled[-1] != raw_coords[-1]:
            sampled.append(raw_coords[-1])
        for lon, lat in sampled:
            x, y = transformer.transform(lon, lat)
            col, row = inv_transform * (x, y) if not hasattr(inv_transform, "__matmul__") else (
                inv_transform.a * x + inv_transform.b * y + inv_transform.c,
                inv_transform.d * x + inv_transform.e * y + inv_transform.f,
            )
            sx = round(float(col) * scale_x, 2)
            sy = round(float(row) * scale_y, 2)
            pts.append(f"{sx},{sy}")
        if len(pts) < 3:
            return ""
        return "M" + " L".join(pts) + " Z"

    def _add_poly(poly: Polygon) -> None:
        cmd = _ring_to_cmd(poly.exterior.coords)
        if cmd:
            paths.append(cmd)

    if geom is None or geom.is_empty:
        return paths
    if isinstance(geom, Polygon):
        _add_poly(geom)
    elif isinstance(geom, MultiPolygon):
        for part in geom.geoms:
            _add_poly(part)
    elif hasattr(geom, "geoms"):
        for part in geom.geoms:
            if isinstance(part, Polygon):
                _add_poly(part)
            elif isinstance(part, MultiPolygon):
                for sp in part.geoms:
                    _add_poly(sp)
    return paths


@lru_cache(maxsize=16)
def _extract_pilot_gpkg_details(gpkg_path_str: str, tif_path_str: str) -> dict[str, Any]:
    """Read delta_polygons_v1 table and exact raster-aligned SVG vector overlays from real GeoPackage."""
    gpkg_path = Path(gpkg_path_str)
    tif_path = Path(tif_path_str) if tif_path_str else None

    delta_polygons: list[dict[str, Any]] = []
    if gpkg_path.exists():
        dgdf = gpd.read_file(gpkg_path, layer="delta_polygons_v1")
        for _, row in dgdf.iterrows():
            delta_polygons.append(
                {
                    "delta_id": str(row.get("delta_id", "")),
                    "cod_imovel": str(row.get("cod_imovel", "")),
                    "ref_base_version_id": str(row.get("ref_base_version_id", "")),
                    "classe_sicar_ad": str(row.get("classe_sicar_ad", "")),
                    "optical_status": str(row.get("optical_status", "")),
                    "area_ha": round(float(row.get("area_ha", 0.0)), 4),
                    "spectral_dndvi_mean": round(float(row.get("spectral_dndvi_mean", 0.0)), 4),
                    "spectral_dnbr_mean": (
                        round(float(row["spectral_dnbr_mean"]), 4)
                        if row.get("spectral_dnbr_mean") is not None
                        and row.get("spectral_dnbr_mean") == row.get("spectral_dnbr_mean")
                        else None
                    ),
                    "vhr_coreg_rmse_m": (
                        round(float(row["vhr_coreg_rmse_m"]), 3)
                        if row.get("vhr_coreg_rmse_m") is not None
                        and row.get("vhr_coreg_rmse_m") == row.get("vhr_coreg_rmse_m")
                        else None
                    ),
                    "vhr_pec_pcd_class": str(row.get("vhr_pec_pcd_class", "")),
                    "hitl_status": str(row.get("hitl_status", "pendente_revisao_humana")),
                    "protocolo_oema": str(row.get("protocolo_oema", "") or ""),
                }
            )

    vector_overlays: dict[str, Any] = {
        "viewBox_width": 1000,
        "viewBox_height": 600,
        "aspect_ratio": 1.6667,
        "car_v0": [],
        "prodes": [],
        "delta_v1": [],
    }
    if gpkg_path.exists() and tif_path is not None and tif_path.exists():
        with rasterio.open(tif_path) as ds:
            w = float(ds.width)
            h = float(ds.height)
            vb_w = 1000.0
            vb_h = round(1000.0 * (h / w), 2)
            scale_x = vb_w / w
            scale_y = vb_h / h
            inv_tf = ~ds.transform
            transformer = Transformer.from_crs("EPSG:4326", ds.crs, always_xy=True)

            vector_overlays["viewBox_width"] = vb_w
            vector_overlays["viewBox_height"] = vb_h
            vector_overlays["aspect_ratio"] = round(w / h, 5)

            for key, layer_name in [
                ("car_v0", "base_ref_v0_immutable"),
                ("prodes", "prodes_alert_reference"),
                ("delta_v1", "delta_polygons_v1"),
            ]:
                try:
                    lgdf = gpd.read_file(gpkg_path, layer=layer_name)
                except Exception:
                    continue
                items: list[dict[str, Any]] = []
                for idx, row in lgdf.iterrows():
                    svg_paths = _geom_to_svg_paths(row.geometry, transformer, inv_tf, scale_x, scale_y)
                    if not svg_paths:
                        continue
                    label = (
                        str(row.get("delta_id"))
                        if key == "delta_v1"
                        else str(row.get("ref_base_version_id") or row.get("source_feature_id") or f"{key}_{idx + 1}")
                    )
                    area_val = row.get("area_ha")
                    dndvi_val = row.get("spectral_dndvi_mean")
                    items.append(
                        {
                            "id": label,
                            "d": " ".join(svg_paths),
                            "area_ha": round(float(area_val), 2) if area_val is not None else None,
                            "dndvi": round(float(dndvi_val), 3) if dndvi_val is not None else None,
                            "prodes_year": int(row["prodes_year"]) if "prodes_year" in row and row["prodes_year"] else None,
                        }
                    )
                vector_overlays[key] = items

    return {"delta_polygons": delta_polygons, "vector_overlays": vector_overlays}


def _read_hitl_entries(log_path: Path) -> tuple[bool, list[dict[str, Any]]]:
    chain_valid, _ = verify_hitl_audit_chain(log_path)
    if not log_path.exists():
        return chain_valid, []
    entries: list[dict[str, Any]] = []
    for line in log_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            entries.append(json.loads(line))
    return chain_valid, entries


def _find_pilot(metrics: dict[str, Any], pilot_id: str) -> dict[str, Any]:
    for p in metrics.get("pilots", []):
        if p.get("slug") == pilot_id or p.get("property", {}).get("cod_imovel") == pilot_id:
            return p
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Piloto '{pilot_id}' não encontrado.",
    )


def create_app(
    pilot_root: Path | None = None,
    hitl_log_path: Path | None = None,
) -> FastAPI:
    """Create and configure the OpenDelta-VHR FastAPI application."""
    resolved_pilot_root = (pilot_root or DEFAULT_PILOT_ROOT).resolve()
    resolved_hitl_log = (hitl_log_path or (resolved_pilot_root / "hitl_web_audit.jsonl")).resolve()

    application = FastAPI(
        title="OpenDelta-VHR API & Web Workbench",
        description=(
            "API aberta GPL-3.0-or-later para detecção Change-First, corregistro VHR 2m CBERS-4A L4, "
            "auditoria ISO 19157, fila HITL encadeada por SHA-256 e contrato BYO-Key (InovaCAR Desafio 2)."
        ),
        version="1.0.0",
        license_info={
            "name": "GPL-3.0-or-later",
            "url": "https://www.gnu.org/licenses/gpl-3.0.html",
        },
    )
    application.state.pilot_root = resolved_pilot_root
    application.state.hitl_log_path = resolved_hitl_log

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    if resolved_pilot_root.exists():
        application.mount(
            "/media",
            StaticFiles(directory=str(resolved_pilot_root)),
            name="media",
        )
    if WEB_DIR.exists():
        application.mount(
            "/static",
            StaticFiles(directory=str(WEB_DIR)),
            name="static",
        )

    @application.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "service": "opendelta-vhr",
            "version": "1.0.0",
            "license": "GPL-3.0-or-later",
            "challenge": "InovaCAR Desafio 2",
        }

    @application.get("/favicon.ico", include_in_schema=False)
    def favicon() -> Response:
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @application.get("/", response_class=HTMLResponse, include_in_schema=False)
    def serve_index() -> FileResponse:
        index_file = WEB_DIR / "index.html"
        if not index_file.exists():
            raise HTTPException(status_code=404, detail="Frontend web/index.html não encontrado.")
        return FileResponse(index_file, media_type="text/html; charset=utf-8")

    @application.get("/api/v1/pilots", tags=["pilots"])
    def list_pilots(request: Request) -> dict[str, Any]:
        p_root: Path = request.app.state.pilot_root
        metrics = _load_metrics(p_root)
        pilots = [_enrich_pilot(p, p_root) for p in metrics.get("pilots", [])]
        return {
            "project": metrics.get("project", "OpenDelta-VHR"),
            "license": metrics.get("license", "GPL-3.0-or-later"),
            "generated_utc": metrics.get("generated_utc"),
            "cutoff_date": metrics.get("cutoff_date", CutoffPreset.CMN_5303.value),
            "post_nicfi_notice": metrics.get("post_nicfi_notice", POST_NICFI_NOTICE),
            "count": len(pilots),
            "pilots": pilots,
            "benchmark_6_biomas": metrics.get("benchmark_6_biomas"),
            "cloudy_sar_validation": metrics.get("cloudy_sar_validation"),
        }

    @application.get("/api/v1/benchmark", tags=["pilots"])
    def get_benchmark(request: Request) -> dict[str, Any]:
        p_root: Path = request.app.state.pilot_root
        metrics = _load_metrics(p_root)
        return {
            "project": metrics.get("project", "OpenDelta-VHR"),
            "license": metrics.get("license", "GPL-3.0-or-later"),
            "cutoff_date": metrics.get("cutoff_date", CutoffPreset.CMN_5303.value),
            "benchmark_6_biomas": metrics.get("benchmark_6_biomas"),
            "cloudy_sar_validation": metrics.get("cloudy_sar_validation"),
        }

    @application.get("/api/v1/pilots/{pilot_id}", tags=["pilots"])
    def get_pilot_detail(pilot_id: str, request: Request) -> dict[str, Any]:
        p_root: Path = request.app.state.pilot_root
        log_path: Path = request.app.state.hitl_log_path
        metrics = _load_metrics(p_root)
        raw_pilot = _find_pilot(metrics, pilot_id)
        enriched = _enrich_pilot(raw_pilot, p_root)

        gpkg_path = p_root / raw_pilot["deltapack"]["gpkg_path"]
        raw_tif = raw_pilot.get("artifacts", {}).get("coreg_vhr_tif")
        tif_path_str = str(p_root / raw_tif) if raw_tif else ""
        gpkg_details = _extract_pilot_gpkg_details(str(gpkg_path), tif_path_str)

        cod_imovel = raw_pilot["property"]["cod_imovel"]
        chain_valid, all_entries = _read_hitl_entries(log_path)
        pilot_entries = [e for e in all_entries if e.get("cod_imovel") == cod_imovel]

        enriched["delta_polygons"] = gpkg_details["delta_polygons"]
        enriched["vector_overlays"] = gpkg_details["vector_overlays"]
        enriched["hitl_audit"] = {
            "chain_valid": chain_valid,
            "total_chain_entries": len(all_entries),
            "pilot_entries_count": len(pilot_entries),
            "entries": pilot_entries,
            "ocr_legal_decision_enabled": False,
        }
        return enriched

    @application.get("/api/v1/pilots/{pilot_id}/dossier", tags=["pilots"])
    def get_pilot_dossier(pilot_id: str, request: Request) -> FileResponse:
        p_root: Path = request.app.state.pilot_root
        metrics = _load_metrics(p_root)
        raw_pilot = _find_pilot(metrics, pilot_id)
        dossier_path = p_root / raw_pilot["artifacts"]["dossier_html"]
        if not dossier_path.exists():
            raise HTTPException(status_code=404, detail="Dossiê Visual 2m HTML não encontrado.")
        return FileResponse(dossier_path, media_type="text/html; charset=utf-8")

    @application.get("/api/v1/pilots/{pilot_id}/gpkg", tags=["pilots"])
    def download_pilot_gpkg(pilot_id: str, request: Request) -> FileResponse:
        p_root: Path = request.app.state.pilot_root
        metrics = _load_metrics(p_root)
        raw_pilot = _find_pilot(metrics, pilot_id)
        gpkg_path = p_root / raw_pilot["deltapack"]["gpkg_path"]
        if not gpkg_path.exists():
            raise HTTPException(status_code=404, detail="GeoPackage DeltaPack v1 não encontrado.")
        return FileResponse(
            gpkg_path,
            media_type="application/geopackage+sqlite3",
            filename=gpkg_path.name,
        )

    @application.get("/api/v1/hitl/log", tags=["hitl"])
    def get_hitl_log(
        request: Request,
        cod_imovel: str | None = Query(default=None),
        pilot_id: str | None = Query(default=None),
    ) -> dict[str, Any]:
        p_root: Path = request.app.state.pilot_root
        log_path: Path = request.app.state.hitl_log_path

        filter_cod = cod_imovel
        if pilot_id and not filter_cod:
            metrics = _load_metrics(p_root)
            raw_pilot = _find_pilot(metrics, pilot_id)
            filter_cod = raw_pilot["property"]["cod_imovel"]

        with _HITL_LOCK:
            chain_valid, all_entries = _read_hitl_entries(log_path)

        filtered = [e for e in all_entries if e.get("cod_imovel") == filter_cod] if filter_cod else all_entries
        return {
            "chain_valid": chain_valid,
            "total_entries": len(all_entries),
            "filtered_count": len(filtered),
            "allowed_decisions": sorted(ALLOWED_HITL_DECISIONS),
            "ocr_legal_decision_enabled": False,
            "disclaimer": (
                "Registro auditável humano (HITL) encadeado por SHA-256. "
                "Nenhuma decisão jurídica automatizada por OCR."
            ),
            "entries": filtered,
        }

    @application.post("/api/v1/hitl/decision", status_code=status.HTTP_201_CREATED, tags=["hitl"])
    def post_hitl_decision(payload: HITLDecisionRequest, request: Request) -> dict[str, Any]:
        p_root: Path = request.app.state.pilot_root
        log_path: Path = request.app.state.hitl_log_path

        cod_imovel = (payload.cod_imovel or "").strip()
        ref_base_version_id = (payload.ref_base_version_id or "").strip()

        if payload.pilot_id:
            metrics = _load_metrics(p_root)
            raw_pilot = _find_pilot(metrics, payload.pilot_id)
            if not cod_imovel:
                cod_imovel = raw_pilot["property"]["cod_imovel"]
            if not ref_base_version_id:
                ref_base_version_id = raw_pilot["deltapack"]["ref_base_version_id"]

        if not cod_imovel or not ref_base_version_id:
            raise HTTPException(
                status_code=422,
                detail="Informe pilot_id ou ambos cod_imovel e ref_base_version_id.",
            )

        if payload.decision not in ALLOWED_HITL_DECISIONS:
            raise HTTPException(
                status_code=422,
                detail=f"Decisão HITL inválida '{payload.decision}'. Permitidas: {sorted(ALLOWED_HITL_DECISIONS)}",
            )

        with _HITL_LOCK:
            try:
                entry = append_hitl_decision(
                    log_path=log_path,
                    delta_id=payload.delta_id.strip(),
                    cod_imovel=cod_imovel,
                    ref_base_version_id=ref_base_version_id,
                    decision=payload.decision,
                    analyst_id=payload.analyst_id.strip(),
                    oema_protocol=payload.oema_protocol.strip(),
                    technical_note=payload.technical_note.strip(),
                )
            except ValueError as exc:
                raise HTTPException(status_code=422, detail=str(exc)) from exc

            chain_valid, total_entries = verify_hitl_audit_chain(log_path)

        return {
            "status": "recorded",
            "entry": entry.to_dict(),
            "chain_valid": chain_valid,
            "total_entries": total_entries,
            "ocr_legal_decision_enabled": False,
        }

    @application.get("/api/v1/config/byo-key", tags=["config"])
    def get_byo_key_config(
        cutoff_date: str = Query(default=CutoffPreset.CMN_5303.value),
        jurisdiction_code: str = Query(default="BR-SICAR"),
    ) -> dict[str, Any]:
        try:
            runtime_cfg = OpenDeltaConfig(
                cutoff_date=cutoff_date,
                jurisdiction_code=jurisdiction_code,
            )
        except ValidationError as exc:
            raise HTTPException(
                status_code=422,
                detail=f"Parâmetro cutoff_date/jurisdiction_code inválido: {exc.errors()}",
            ) from exc

        templates = [
            BYOKeyProviderConfig(
                provider_name="planet_tfo",
                protocol="tms",
                endpoint_url="https://tiles.planet.com/basemaps/v1/planet-tiles/{mosaic}/gmap/{z}/{x}/{y}.png",
                collection="global_monthly_vhr",
                auth_header="Authorization",
                auth_scheme="api-key",
                api_key_env_var="OPENDELTA_PLANET_TFO_KEY",
                nominal_gsd_m=3.0,
                license_note="Contrato institucional Planet TFO pós-NICFI (chave isolada em variável de ambiente).",
            ),
            BYOKeyProviderConfig(
                provider_name="brasil_mais_sccon",
                protocol="stac",
                endpoint_url="https://api.plataforma.brasilmais.mj.gov.br/stac/v1",
                collection="planet-psscene-3m",
                auth_header="Authorization",
                auth_scheme="Bearer",
                api_key_env_var="OPENDELTA_BRASIL_MAIS_TOKEN",
                nominal_gsd_m=3.0,
                license_note="Acesso conveniado Programa Brasil M.A.I.S. / SCCON para órgãos públicos brasileiros.",
            ),
            BYOKeyProviderConfig(
                provider_name="ortofoto_estadual_oema",
                protocol="cog",
                endpoint_url="https://geoportal.oema.uf.gov.br/cog/ortofotos_2025/{tile_id}.tif",
                collection="ortofoto-rgb-05m",
                auth_header="X-API-Key",
                auth_scheme="",
                api_key_env_var="OPENDELTA_OEMA_ORTOFOTO_KEY",
                nominal_gsd_m=0.5,
                license_note="Base aerofotogramétrica ou mosaico estadual sob custódia direta da OEMA.",
            ),
            BYOKeyProviderConfig(
                provider_name="regional_stac_id_rdc",
                protocol="stac",
                endpoint_url="https://stac.national-forest-registry.org/v1",
                collection="vhr-optical-cbers-spot",
                auth_header="Authorization",
                auth_scheme="Bearer",
                api_key_env_var="OPENDELTA_DPG_PARTNER_KEY",
                nominal_gsd_m=1.5,
                license_note="Portabilidade UN DPGA para Indonésia (ID-KPH), RDC (CD-RDC) e Colômbia (CO-RURAL).",
            ),
        ]

        return {
            "contract_version": "1.0.0",
            "post_nicfi_notice": POST_NICFI_NOTICE,
            "cbers4a_launch_date": CBERS4A_LAUNCH_DATE.isoformat(),
            "cutoff_presets": [
                {
                    "id": "CMN_5303",
                    "label": "CMN 5.303 / Brasil (31/07/2019)",
                    "cutoff_date": CutoffPreset.CMN_5303.value,
                    "jurisdiction_code": "BR-SICAR",
                    "regulation": "Resoluções CMN nº 5.193/2024, 5.267/2025 e 5.303/2026 (PRODES)",
                },
                {
                    "id": "EUDR_2025_2650",
                    "label": "EUDR / União Europeia (31/12/2020)",
                    "cutoff_date": CutoffPreset.EUDR_2025_2650.value,
                    "jurisdiction_code": "EU-EUDR",
                    "regulation": "Regulamento (UE) 2025/2650 (Due Diligence livre de desmatamento)",
                },
                {
                    "id": "CUSTOM_DPGA",
                    "label": "Customizado UN DPGA (Indonésia / RDC / Colômbia)",
                    "cutoff_date": runtime_cfg.cutoff_date,
                    "jurisdiction_code": runtime_cfg.jurisdiction_code,
                    "regulation": "Data de corte soberana configurável por país/jurisdição",
                },
            ],
            "jurisdiction_examples": [
                {"code": "BR-SICAR", "country": "Brasil", "baseline_v0": "2008-07-22", "default_cutoff": "2019-07-31"},
                {"code": "CO-RURAL", "country": "Colômbia", "baseline_v0": "2010-01-01", "default_cutoff": "2020-12-31"},
                {"code": "ID-KPH", "country": "Indonésia", "baseline_v0": "2011-05-20", "default_cutoff": "2020-12-31"},
                {"code": "CD-RDC", "country": "Rep. Dem. do Congo", "baseline_v0": "2014-01-01", "default_cutoff": "2020-12-31"},
            ],
            "runtime_config": runtime_cfg.model_dump(),
            "provider_schema": BYOKeyProviderConfig.model_json_schema(),
            "provider_templates": [t.model_dump() for t in templates],
            "sicar_ad_class_domain": sorted(SICAR_AD_CLASS_DOMAIN),
            "forbidden_sources": FORBIDDEN_SOURCES,
            "regulatory_context": asdict(RegulatoryContext()),
            "dpg_compliance": {
                "license": "GPL-3.0-or-later",
                "un_dpga_aligned": True,
                "zero_google_earth_engine": True,
                "zero_synthetic_pixels": True,
                "zero_fabdem": True,
                "zero_omnicloudmask_v1": True,
                "zero_ocr_legal_decisions": True,
            },
        }

    return application


app = create_app()
