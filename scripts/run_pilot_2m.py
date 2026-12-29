#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run the real 6-biome OpenDelta-VHR 2m pilot over live open STAC imagery.

Reads 6 real CAR properties with post-31/07/2019 PRODES alerts (read-only from sicar-datahub),
covering all 6 Brazilian biomes:
  1. Cerrado — São Desidério / BA (preserved baseline pilot)
  2. Amazônia Legal — Moju / PA (preserved baseline pilot + Sentinel-1 RTC SAR)
  3. Mata Atlântica — Encruzilhada / BA
  4. Caatinga — Santa Quitéria / CE
  5. Pantanal — Corumbá / MS
  6. Pampa — São Gabriel / RS

Also computes:
  - Real thematic confusion matrix vs INPE PRODES in EPSG:6933 (Precision, Recall, F1, IoU)
  - Real cloudy (>70% cloud) Amazonian optical check + bitemporal Sentinel-1 RTC SAR Δγ0 assay

Generates real satellite PNG cutouts, versioned DeltaPack (.gpkg + .parquet),
ISO 19157 JSON reports, self-contained HTML dossiers (< 5 MB), and consolidated `pilot_metrics.json`.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import geopandas as gpd
from shapely import wkb
from shapely.validation import make_valid

from opendelta_vhr.benchmark import (
    aggregate_biome_benchmark,
    compute_confusion_matrix_from_gpkg,
    run_cloudy_amazon_sar_assay,
)
from opendelta_vhr.config import OpenDeltaConfig, POST_NICFI_NOTICE
from opendelta_vhr.pipeline import run_property_pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("run_pilot_2m")

REPO_ROOT = Path(__file__).resolve().parent.parent
SICAR_DATA_DIR = Path(
    os.environ.get("OPENDELTA_SICAR_DATA_DIR", str(REPO_ROOT.parent / "sicar-datahub" / "data"))
)
OUT_ROOT = REPO_ROOT / "pilot_outputs"

PILOT_TARGETS = [
    {
        "slug": "cerrado_ba_sao_desiderio",
        "uf": "BA",
        "bioma": "Cerrado",
        "cod_imovel": "BA-2928901-5D6B5799F9B24475A042F72CC799EC03",
        "force_sar_fallback": False,
        "preserve_existing": True,
    },
    {
        "slug": "amazonia_pa_moju",
        "uf": "PA",
        "bioma": "Amazônia Legal",
        "cod_imovel": "PA-1504703-23D241AE20B94580974CF584DC9D2EA3",
        "force_sar_fallback": True,
        "preserve_existing": True,
    },
    {
        "slug": "mata_atlantica_ba_encruzilhada",
        "uf": "BA",
        "bioma": "Mata Atlântica",
        "cod_imovel": "BA-2910404-193531C57525428ABBD4CB22EE8DC753",
        "force_sar_fallback": False,
        "preserve_existing": False,
        "recent_start": "2026-09-01",
    },
    {
        "slug": "caatinga_ce_santa_quiteria",
        "uf": "CE",
        "bioma": "Caatinga",
        "cod_imovel": "CE-2312205-6D414722F6214E9DB3BD3E57EB570708",
        "force_sar_fallback": False,
        "preserve_existing": True,
        "recent_start": "2026-09-01",
    },
    {
        "slug": "pantanal_ms_corumba",
        "uf": "MS",
        "bioma": "Pantanal",
        "cod_imovel": "MS-5003207-67B29E7D66514F1E8F191C4BD4D4CEDC",
        "force_sar_fallback": False,
        "preserve_existing": True,
        "recent_start": "2026-09-01",
    },
    {
        "slug": "pampa_rs_sao_gabriel",
        "uf": "RS",
        "bioma": "Pampa",
        "cod_imovel": "RS-4318309-62DCA11E0C494BBEAB44FAE4CFAD15C1",
        "force_sar_fallback": False,
        "preserve_existing": False,
        "recent_start": "2026-09-01",
    },
]


def load_real_car_and_prodes(uf: str, cod_imovel: str, bioma: str) -> tuple[Any, dict[str, Any], gpd.GeoDataFrame]:
    """Read-only extraction of real CAR property geometry + intersecting PRODES post-2019 polygons."""
    con = duckdb.connect()
    enriched_pq = SICAR_DATA_DIR / "enriched" / f"uf={uf}" / "data.parquet"
    assess_pq = SICAR_DATA_DIR / "assessment_v2" / f"uf={uf}" / "data.parquet"
    prodes_pq = SICAR_DATA_DIR / "assessment_v2" / "sources" / "inpe_prodes.parquet"

    row = con.execute(
        f"""
        SELECT e.cod_imovel, e.uf, e.municipio, e.status_imovel, e.area, e.m_fiscal,
               e.xmin, e.ymin, e.xmax, e.ymax, e.geometry,
               a.prodes_2019_area_ha, a.prodes_2019_pct, a.prodes_2021_area_ha,
               a.asv_reconciliation_status
        FROM read_parquet('{enriched_pq}') e
        JOIN read_parquet('{assess_pq}') a ON e.cod_imovel = a.cod_imovel
        WHERE e.cod_imovel = ?
        LIMIT 1
        """,
        [cod_imovel],
    ).fetchone()
    if row is None:
        raise ValueError(f"Imóvel {cod_imovel} não encontrado em {enriched_pq}")

    geom_bytes = bytes(row[10]) if not isinstance(row[10], bytes) else row[10]
    prop_geom = make_valid(wkb.loads(geom_bytes))
    minx, miny, maxx, maxy = float(row[6]), float(row[7]), float(row[8]), float(row[9])

    meta = {
        "cod_imovel": row[0],
        "uf": row[1],
        "municipio": row[2],
        "bioma": bioma,
        "status_imovel": row[3],
        "area_ha": round(float(row[4]), 2),
        "m_fiscal": round(float(row[5]), 2),
        "prodes_2019_area_ha": round(float(row[11]), 2),
        "prodes_2019_pct": round(float(row[12]), 2),
        "prodes_2021_area_ha": round(float(row[13]), 2),
        "asv_reconciliation_status": str(row[14]),
        "bbox_wgs84": [round(minx, 6), round(miny, 6), round(maxx, 6), round(maxy, 6)],
    }

    prodes_rows = con.execute(
        f"""
        SELECT source_feature_id, year, biome, geometry
        FROM read_parquet('{prodes_pq}')
        WHERE year >= 2020
          AND xmax >= ? AND xmin <= ?
          AND ymax >= ? AND ymin <= ?
        """,
        [minx, maxx, miny, maxy],
    ).fetchall()

    p_records = []
    for fid, yr, bm, g_raw in prodes_rows:
        g_bytes = bytes(g_raw) if not isinstance(g_raw, bytes) else g_raw
        pg = make_valid(wkb.loads(g_bytes))
        if pg.intersects(prop_geom):
            clipped = make_valid(pg.intersection(prop_geom))
            if not clipped.is_empty:
                p_records.append(
                    {"source_feature_id": str(fid), "prodes_year": int(yr), "biome": str(bm), "geometry": clipped}
                )

    prodes_gdf = (
        gpd.GeoDataFrame(p_records, geometry="geometry", crs="EPSG:4326")
        if p_records
        else gpd.GeoDataFrame(
            columns=["source_feature_id", "prodes_year", "biome", "geometry"],
            geometry="geometry",
            crs="EPSG:4326",
        )
    )
    return prop_geom, meta, prodes_gdf


def build_combined_index_html(
    results: list[dict[str, Any]],
    benchmark: dict[str, Any] | None,
    out_path: Path,
) -> Path:
    """Create a top-level `dossier_piloto.html` linking all 6 biome dossiers."""
    bench_by_slug = {r["slug"]: r for r in (benchmark or {}).get("per_biome", [])}
    cards = []
    for r in results:
        meta = r["property"]
        coreg = r["coregistration"] or {}
        iso = r["iso19157"]
        spec = r["spectral_delta"]
        rel_dossier = r["artifacts"]["dossier_html"]
        cbers_png = r["artifacts"]["pngs"].get("cbers4a_2m") or r["artifacts"]["pngs"].get("s2_recent", "")
        cm = bench_by_slug.get(r["slug"], {})
        cm_line = (
            f"F1 {cm['f1']*100:.1f}% · IoU {cm['iou']*100:.1f}%"
            if "f1" in cm
            else "N/D"
        )
        cards.append(
            f"""
            <article class="card">
              <div class="card-head">
                <div>
                  <span class="biome">{meta['bioma']}</span>
                  <h2>{meta['municipio']} / {meta['uf']}</h2>
                  <p class="code"><code>{meta['cod_imovel']}</code></p>
                </div>
                <span class="seal">{iso['quality_seal']} ({iso['quality_score']}/100)</span>
              </div>
              <img src="{cbers_png}" alt="Recorte 2m corregistrado em {meta['municipio']}/{meta['uf']}" />
              <div class="stats">
                <div><strong>Área CAR:</strong> {meta['area_ha']} ha ({meta['m_fiscal']} MF)</div>
                <div><strong>PRODES pós-2019:</strong> {meta['prodes_2019_area_ha']} ha</div>
                <div><strong>Delta v1 detectado:</strong> {spec['changed_area_ha']} ha ({spec['changed_polygon_count']} pol.)</div>
                <div><strong>Matriz PRODES (EPSG:6933):</strong> {cm_line}</div>
                <div><strong>RMSE Relativo (S2 L2A):</strong> {coreg.get('rmse_radial_m', 'N/D')} m ({coreg.get('best_achieved_pec', 'N/D')})</div>
                <div><strong>Fallback SAR:</strong> {'Ativo (' + str(r['stac_scenes']['sentinel1_sar']['scene_id']) + ')' if r['stac_scenes']['sentinel1_sar'] else 'Não necessário'}</div>
              </div>
              <a class="cta" href="{rel_dossier}">Abrir Dossiê Visual 2m Completo →</a>
            </article>
            """
        )

    doc = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>OpenDelta-VHR — Piloto Real 2m nos 6 Biomas Brasileiros</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; background: #f8fafc; color: #0f172a; }}
    main {{ max-width: 1280px; margin: 0 auto; padding: 28px 20px 48px; }}
    header {{ background: #0f172a; color: #f8fafc; padding: 24px 28px; border-radius: 12px; margin-bottom: 22px; }}
    header h1 {{ margin: 0 0 8px; font-size: 1.5rem; }}
    header p {{ margin: 0; color: #cbd5e1; font-size: 0.92rem; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 370px), 1fr)); gap: 20px; }}
    .card {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 12px; overflow: hidden; display: flex; flex-direction: column; }}
    .card-head {{ padding: 16px 18px; display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; border-bottom: 1px solid #e2e8f0; }}
    .card-head h2 {{ margin: 4px 0 2px; font-size: 1.12rem; }}
    .biome {{ display: inline-block; background: #166534; color: #fff; font-size: 0.72rem; font-weight: 700; text-transform: uppercase; padding: 3px 8px; border-radius: 4px; }}
    .seal {{ background: #e2e8f0; color: #0f172a; font-size: 0.72rem; font-weight: 700; padding: 5px 10px; border-radius: 999px; }}
    .card img {{ width: 100%; height: auto; display: block; background: #0b1120; }}
    .stats {{ padding: 14px 18px; font-size: 0.86rem; display: grid; gap: 6px; flex: 1; }}
    .cta {{ display: block; text-align: center; padding: 12px 16px; background: #0f172a; color: #fff; text-decoration: none; font-weight: 600; }}
    .cta:hover {{ background: #166534; }}
    code {{ background: #f1f5f9; padding: 2px 5px; border-radius: 4px; font-size: 0.78rem; word-break: break-all; }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>OpenDelta-VHR — Piloto Real em Todos os 6 Biomas Brasileiros (Desafio 2 · InovaCAR)</h1>
      <p>{POST_NICFI_NOTICE}</p>
    </header>
    <div class="grid">{"".join(cards)}</div>
  </main>
</body>
</html>
"""
    out_path.write_text(doc, encoding="utf-8")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Executa piloto real 6 biomas OpenDelta-VHR.")
    parser.add_argument("--rerun-all", action="store_true", help="Reexecuta também os 2 pilotos base (BA e PA).")
    args = parser.parse_args()

    cfg = OpenDeltaConfig(cutoff_date="2019-07-31")
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    metrics_path = OUT_ROOT / "pilot_metrics.json"

    existing_by_slug: dict[str, dict[str, Any]] = {}
    if metrics_path.exists():
        prev = json.loads(metrics_path.read_text(encoding="utf-8"))
        for p in prev.get("pilots", []):
            existing_by_slug[p["slug"]] = p

    summary_items: list[dict[str, Any]] = []

    for target in PILOT_TARGETS:
        slug = target["slug"]
        if (
            not args.rerun_all
            and target.get("preserve_existing")
            and slug in existing_by_slug
            and (OUT_ROOT / existing_by_slug[slug]["deltapack"]["gpkg_path"]).exists()
        ):
            logger.info("=== Preservando piloto real validado: %s (%s) ===", slug, target["cod_imovel"])
            summary_items.append(existing_by_slug[slug])
            continue

        logger.info("=== Executando piloto real: %s (%s) ===", slug, target["cod_imovel"])
        prop_geom, prop_meta, prodes_gdf = load_real_car_and_prodes(
            target["uf"], target["cod_imovel"], target["bioma"]
        )
        prop_out = OUT_ROOT / slug
        res = run_property_pipeline(
            cod_imovel=target["cod_imovel"],
            property_geom_wgs84=prop_geom,
            property_meta=prop_meta,
            output_dir=prop_out,
            prodes_gdf=prodes_gdf,
            config=cfg,
            force_sar_fallback=target["force_sar_fallback"],
            recent_start=target.get("recent_start", "2026-06-01"),
        )
        rel_pngs = {k: str(p.relative_to(OUT_ROOT)) for k, p in res.png_paths.items()}
        summary_items.append(
            {
                "slug": slug,
                "property": prop_meta,
                "stac_scenes": {
                    "s2_anchor": res.cascade.s2_anchor.to_metadata_dict() if res.cascade.s2_anchor else None,
                    "s2_recent": res.cascade.s2_recent.to_metadata_dict() if res.cascade.s2_recent else None,
                    "cbers4a_l4_dn": res.cascade.cbers4a_l4_dn.to_metadata_dict() if res.cascade.cbers4a_l4_dn else None,
                    "cbers4a_l4_fused": res.cascade.cbers4a_l4_fused.to_metadata_dict() if res.cascade.cbers4a_l4_fused else None,
                    "sentinel1_sar": res.cascade.sentinel1_sar.to_metadata_dict() if res.cascade.sentinel1_sar else None,
                    "rejected_non_l4_count": res.cascade.rejected_non_l4_count,
                    "sar_fallback_triggered": res.cascade.sar_fallback_triggered,
                    "sar_fallback_reason": res.cascade.sar_fallback_reason,
                },
                "coregistration": res.coreg.to_dict() if res.coreg else None,
                "spectral_delta": {
                    "mean_ndvi_anchor": res.deltapack.spectral_summary.mean_ndvi_anchor,
                    "mean_ndvi_recent": res.deltapack.spectral_summary.mean_ndvi_recent,
                    "mean_dndvi": res.deltapack.spectral_summary.mean_dndvi,
                    "min_dndvi": res.deltapack.spectral_summary.min_dndvi,
                    "mean_dnbr": res.deltapack.spectral_summary.mean_dnbr,
                    "local_cloud_anchor_pct": res.deltapack.spectral_summary.local_cloud_anchor_pct,
                    "local_cloud_recent_pct": res.deltapack.spectral_summary.local_cloud_recent_pct,
                    "valid_pixel_fraction": res.deltapack.spectral_summary.valid_pixel_fraction,
                    "changed_area_ha": res.deltapack.spectral_summary.changed_area_ha,
                    "changed_polygon_count": res.deltapack.spectral_summary.changed_polygon_count,
                    "optical_status": res.deltapack.spectral_summary.optical_status,
                    "sar_mean_vv_db": res.deltapack.spectral_summary.sar_mean_vv_db,
                    "sar_mean_vh_db": res.deltapack.spectral_summary.sar_mean_vh_db,
                    "sar_vh_vv_ratio_db": res.deltapack.spectral_summary.sar_vh_vv_ratio_db,
                },
                "deltapack": {
                    "ref_base_version_id": res.deltapack.ref_base_version_id,
                    "v0_sha256": res.deltapack.v0_sha256,
                    "delta_version_id": res.deltapack.delta_version_id,
                    "gpkg_path": str(res.deltapack.gpkg_path.relative_to(OUT_ROOT)),
                    "gpkg_sha256": res.deltapack.gpkg_sha256,
                    "geoparquet_path": str(res.deltapack.geoparquet_path.relative_to(OUT_ROOT)),
                    "neutral_classification": res.deltapack.neutral_classification,
                },
                "iso19157": res.iso_report.to_dict(),
                "artifacts": {
                    "dossier_html": str(res.dossier.html_path.relative_to(OUT_ROOT)),
                    "dossier_sha256": res.dossier.html_sha256,
                    "coreg_vhr_tif": str(res.coreg_vhr_tif_path.relative_to(OUT_ROOT)) if res.coreg_vhr_tif_path else None,
                    "pngs": rel_pngs,
                },
            }
        )

    # 2. Compute real confusion matrix vs INPE PRODES across all 6 biomes in EPSG:6933
    logger.info("=== Calculando matriz de confusão real vs INPE PRODES (6 biomas, EPSG:6933) ===")
    cm_results = []
    for item in summary_items:
        prop = item["property"]
        gpkg_path = OUT_ROOT / item["deltapack"]["gpkg_path"]
        cm = compute_confusion_matrix_from_gpkg(
            gpkg_path,
            slug=item["slug"],
            cod_imovel=prop["cod_imovel"],
            bioma=prop["bioma"],
            uf=prop["uf"],
            municipio=prop["municipio"],
        )
        cm_results.append(cm)
        item["confusion_matrix_prodes"] = cm.to_dict()

    benchmark_6_biomas = aggregate_biome_benchmark(cm_results, pilot_entries=summary_items)

    # 3. Empirical cloudy (>70% cloud) Amazonian optical check + bitemporal Sentinel-1 RTC SAR Δγ0 assay
    logger.info("=== Executando ensaio real cena amazônica >70%% nuvem + Sentinel-1 RTC SAR bitemporal (Δγ0) ===")
    moju_item = next(p for p in summary_items if p["slug"] == "amazonia_pa_moju")
    moju_gpkg = OUT_ROOT / moju_item["deltapack"]["gpkg_path"]
    cloudy_sar_validation = run_cloudy_amazon_sar_assay(
        gpkg_path=moju_gpkg,
        cod_imovel=moju_item["property"]["cod_imovel"],
        municipio=moju_item["property"]["municipio"],
        uf=moju_item["property"]["uf"],
        bioma=moju_item["property"]["bioma"],
        config=cfg,
    )

    index_html = build_combined_index_html(summary_items, benchmark_6_biomas, OUT_ROOT / "dossier_piloto.html")
    metrics_payload = {
        "project": "OpenDelta-VHR",
        "license": "GPL-3.0-or-later",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "cutoff_date": cfg.cutoff_date,
        "post_nicfi_notice": POST_NICFI_NOTICE,
        "pilot_index_html": str(index_html.relative_to(OUT_ROOT)),
        "pilots": summary_items,
        "benchmark_6_biomas": benchmark_6_biomas,
        "cloudy_sar_validation": cloudy_sar_validation,
    }
    metrics_path.write_text(json.dumps(metrics_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("Piloto 6 biomas concluído! Métricas salvas em %s", metrics_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
