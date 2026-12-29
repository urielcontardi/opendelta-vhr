# SPDX-License-Identifier: GPL-3.0-or-later
"""Self-contained Visual 2m Dossier generator (HTML/print-PDF + PNG cutouts + SHA-256)."""

from __future__ import annotations

import base64
import hashlib
import html
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw
from pyproj import Transformer
from rasterio.transform import Affine
import shapely
from shapely.geometry import MultiPolygon, Polygon

from opendelta_vhr.config import POST_NICFI_NOTICE, RegulatoryContext
from opendelta_vhr.coregister import CoregistrationResult
from opendelta_vhr.delta_engine import DeltaPackArtifacts
from opendelta_vhr.iso19157 import ISO19157Report
from opendelta_vhr.stac import CascadeSelection


def _percentile_stretch(band: np.ndarray, p_low: float = 2.0, p_high: float = 98.5) -> np.ndarray:
    arr = band.astype(np.float32)
    valid = np.isfinite(arr) & (arr > 0)
    if np.count_nonzero(valid) < 16:
        return np.zeros(arr.shape, dtype=np.uint8)
    lo, hi = np.percentile(arr[valid], [p_low, p_high])
    denom = max(float(hi - lo), 1e-6)
    scaled = np.clip((arr - lo) / denom, 0.0, 1.0)
    scaled[~valid] = 0.0
    return (scaled * 255.0).astype(np.uint8)


def _draw_geometries_on_image(
    img: Image.Image,
    transform: Affine,
    crs: Any,
    overlays: list[tuple[Any, tuple[int, int, int, int], int]],
) -> Image.Image:
    """Draw WGS84 polygon outlines onto an RGB PIL image using raster Affine transform."""
    canvas = img.convert("RGBA")
    draw = ImageDraw.Draw(canvas, "RGBA")
    inv_transform = ~transform
    transformer = Transformer.from_crs("EPSG:4326", crs, always_xy=True)

    def _draw_poly(poly: Polygon, color: tuple[int, int, int, int], width: int) -> None:
        def _fn(coords: np.ndarray) -> np.ndarray:
            xs, ys = transformer.transform(coords[:, 0], coords[:, 1])
            return np.column_stack([xs, ys])

        native = shapely.transform(poly, _fn)
        if not isinstance(native, Polygon):
            return
        coords = []
        for x, y in native.exterior.coords:
            col, row = inv_transform * (x, y)
            coords.append((float(col), float(row)))
        if len(coords) >= 3:
            draw.line(coords, fill=color, width=width)

    for geom, color, width in overlays:
        if geom is None or geom.is_empty:
            continue
        if isinstance(geom, Polygon):
            _draw_poly(geom, color, width)
        elif isinstance(geom, MultiPolygon):
            for part in geom.geoms:
                _draw_poly(part, color, width)
        elif hasattr(geom, "geoms"):
            for part in geom.geoms:
                if isinstance(part, Polygon):
                    _draw_poly(part, color, width)
                elif isinstance(part, MultiPolygon):
                    for sp in part.geoms:
                        _draw_poly(sp, color, width)

    return canvas.convert("RGB")


def save_rgb_cutout_png(
    red: np.ndarray,
    green: np.ndarray,
    blue: np.ndarray,
    transform: Affine,
    crs: Any,
    out_path: Path,
    overlays: list[tuple[Any, tuple[int, int, int, int], int]] | None = None,
    target_width: int = 720,
) -> Path:
    """Render a real 3-band RGB satellite cutout with vector overlays to PNG."""
    rgb = np.stack(
        [
            _percentile_stretch(red),
            _percentile_stretch(green),
            _percentile_stretch(blue),
        ],
        axis=-1,
    )
    img = Image.fromarray(rgb, mode="RGB")
    h, w = rgb.shape[:2]
    if overlays:
        img = _draw_geometries_on_image(img, transform, crs, overlays)
    if max(w, h) > 0 and target_width and max(w, h) > target_width:
        scale = target_width / float(max(w, h))
        img = img.resize(
            (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
            Image.Resampling.LANCZOS,
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True, compress_level=9)
    return out_path


def save_gray_or_sar_png(
    band: np.ndarray,
    transform: Affine,
    crs: Any,
    out_path: Path,
    overlays: list[tuple[Any, tuple[int, int, int, int], int]] | None = None,
    log_db: bool = False,
    target_width: int = 720,
) -> Path:
    """Render a real single-band PAN 2m or Sentinel-1 RTC SAR cutout to PNG."""
    arr = band.astype(np.float32)
    if log_db:
        valid = np.isfinite(arr) & (arr > 0)
        db = np.full_like(arr, np.nan)
        db[valid] = 10.0 * np.log10(np.maximum(arr[valid], 1e-6))
        # Shift positive for percentile stretch
        valid_db = np.isfinite(db)
        if np.any(valid_db):
            lo, hi = np.percentile(db[valid_db], [3, 98])
            norm = np.clip((db - lo) / max(float(hi - lo), 1e-6), 0.0, 1.0)
            norm[~valid_db] = 0.0
            gray = (norm * 255.0).astype(np.uint8)
        else:
            gray = np.zeros(arr.shape, dtype=np.uint8)
    else:
        gray = _percentile_stretch(arr, 1.5, 98.5)

    rgb = np.stack([gray, gray, gray], axis=-1)
    img = Image.fromarray(rgb, mode="RGB")
    h, w = rgb.shape[:2]
    if overlays:
        img = _draw_geometries_on_image(img, transform, crs, overlays)
    if max(w, h) > 0 and target_width and max(w, h) > target_width:
        scale = target_width / float(max(w, h))
        img = img.resize(
            (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
            Image.Resampling.LANCZOS,
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True, compress_level=9)
    return out_path


def save_dndvi_map_png(
    dndvi: np.ndarray,
    transform: Affine,
    crs: Any,
    out_path: Path,
    overlays: list[tuple[Any, tuple[int, int, int, int], int]] | None = None,
    target_width: int = 720,
) -> Path:
    """Render diverging dNDVI change-first heatmap (red = canopy loss, neutral = stable, green = gain)."""
    h, w = dndvi.shape
    rgb = np.full((h, w, 3), 24, dtype=np.uint8)
    valid = np.isfinite(dndvi)
    val = np.clip(dndvi, -0.5, 0.5)

    # Loss (< 0): transition from slate-neutral to vivid crimson/orange
    loss = valid & (val < 0)
    t_loss = np.clip(-val[loss] / 0.45, 0.0, 1.0)
    rgb[loss, 0] = (46 + t_loss * 204).astype(np.uint8)
    rgb[loss, 1] = (58 + (1.0 - t_loss) * 65 * (1.0 - 0.6 * t_loss)).astype(np.uint8)
    rgb[loss, 2] = (62 * (1.0 - t_loss)).astype(np.uint8)

    # Stable/Gain (>= 0): transition from neutral slate to emerald green
    gain = valid & (val >= 0)
    t_gain = np.clip(val[gain] / 0.45, 0.0, 1.0)
    rgb[gain, 0] = (46 * (1.0 - 0.6 * t_gain)).astype(np.uint8)
    rgb[gain, 1] = (72 + t_gain * 130).astype(np.uint8)
    rgb[gain, 2] = (70 + t_gain * 45).astype(np.uint8)

    img = Image.fromarray(rgb, mode="RGB")
    if overlays:
        img = _draw_geometries_on_image(img, transform, crs, overlays)
    if max(w, h) > 0 and target_width and max(w, h) > target_width:
        scale = target_width / float(max(w, h))
        img = img.resize(
            (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
            Image.Resampling.LANCZOS,
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True, compress_level=9)
    return out_path


@dataclass
class DossierImagePanel:
    """Metadata and path for a single real satellite PNG panel in the dossier."""

    title: str
    subtitle: str
    sensor_badge: str
    acquisition_date: str
    png_path: Path
    alt_text: str


@dataclass
class DossierOutput:
    """Generated HTML dossier path and SHA-256 fingerprint."""

    html_path: Path
    html_sha256: str


def _encode_png_data_uri(path: Path, max_embed_bytes: int = 650_000) -> str:
    raw = path.read_bytes()
    if len(raw) > max_embed_bytes:
        import io

        with Image.open(path) as im:
            im_rgb = im.convert("RGB")
            scale = (max_embed_bytes / float(len(raw))) ** 0.5
            new_w = max(320, int(round(im_rgb.width * scale)))
            new_h = max(240, int(round(im_rgb.height * scale)))
            resized = im_rgb.resize((new_w, new_h), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            resized.save(buf, format="PNG", optimize=True, compress_level=9)
            raw = buf.getvalue()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _esc(val: Any) -> str:
    return html.escape(str(val if val is not None else "—"))


def generate_visual_dossier_html(
    output_path: Path,
    property_meta: dict[str, Any],
    cascade: CascadeSelection,
    coreg: CoregistrationResult | None,
    deltapack: DeltaPackArtifacts,
    iso_report: ISO19157Report,
    panels: list[DossierImagePanel],
    reg_context: RegulatoryContext | None = None,
    embed_images: bool = True,
) -> DossierOutput:
    """Generate a self-contained, accessible, print-ready HTML Visual 2m Dossier."""
    reg = reg_context or RegulatoryContext()
    generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    seal_colors = {
        "APROVADO_PARA_FILA_HITL": ("#065f46", "#d1fae5"),
        "APROVADO_COM_RESSALVA_NUVEM_SAR": ("#92400e", "#fef3c7"),
        "REJEITADO_CONTROLE_QUALIDADE": ("#991b1b", "#fee2e2"),
    }
    seal_fg, seal_bg = seal_colors.get(iso_report.quality_seal, ("#1f2937", "#e5e7eb"))

    panel_cards_html: list[str] = []
    for p in panels:
        src = _encode_png_data_uri(p.png_path) if embed_images else p.png_path.name
        panel_cards_html.append(
            f"""
            <figure class="panel-card">
              <div class="panel-head">
                <div>
                  <h3>{_esc(p.title)}</h3>
                  <p class="panel-sub">{_esc(p.subtitle)}</p>
                </div>
                <span class="badge">{_esc(p.sensor_badge)} · {_esc(p.acquisition_date)}</span>
              </div>
              <img src="{src}" alt="{_esc(p.alt_text)}" loading="lazy" />
            </figure>
            """
        )

    findings_li = "".join(f"<li>{_esc(f)}</li>" for f in iso_report.findings)

    # Build scene provenance table rows
    scene_rows: list[str] = []
    for label, sc in [
        ("Camada 1A — Âncora Pré-Corte (S2 10m)", cascade.s2_anchor),
        ("Camada 1B — Triagem Recente (S2 10m)", cascade.s2_recent),
        ("Camada 2A — VHR Real CBERS-4A WPM L4 (2m PAN/MS)", cascade.cbers4a_l4_dn),
        ("Camada 2B — VHR Real CBERS-4A WPM L4 PCA-Fused (2m RGB)", cascade.cbers4a_l4_fused),
        ("Camada 3 — Fallback Nuvens Sentinel-1 RTC SAR", cascade.sentinel1_sar),
    ]:
        if sc is not None:
            cc_str = f"{sc.cloud_cover:.1f}%" if sc.cloud_cover is not None else "N/D (verificado localmente)"
            scene_rows.append(
                f"<tr><td>{_esc(label)}</td><td><code>{_esc(sc.scene_id)}</code></td>"
                f"<td>{_esc(sc.acquisition_date)}</td><td>{_esc(sc.processing_level)}</td>"
                f"<td>{_esc(sc.gsd_m)} m</td><td>{_esc(cc_str)}</td></tr>"
            )
        else:
            scene_rows.append(
                f"<tr><td>{_esc(label)}</td><td colspan='5' class='muted'>Não acionada ou indisponível nesta janela</td></tr>"
            )

    coreg_html = ""
    if coreg is not None:
        coreg_html = f"""
        <table class="metrics-table" aria-label="Métricas de corregistro sub-pixel e PEC-PCD">
          <thead>
            <tr>
              <th>Deslocamento (ΔX / ΔY)</th>
              <th>RMSE Radial Real</th>
              <th>CE90 (90%)</th>
              <th>PEC-PCD 1:10.000</th>
              <th>PEC-PCD 1:25.000</th>
              <th>PEC-PCD 1:50.000</th>
              <th>Tie-Points Válidos</th>
              <th>Confiança PSR</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>{coreg.shift_x_m:+.2f} m / {coreg.shift_y_m:+.2f} m</td>
              <td><strong>{coreg.rmse_radial_m:.2f} m</strong></td>
              <td>{coreg.ce90_m:.2f} m</td>
              <td>{_esc(coreg.pec_pcd_10k)}</td>
              <td>{_esc(coreg.pec_pcd_25k)}</td>
              <td>{_esc(coreg.pec_pcd_50k)}</td>
              <td>{coreg.tie_points_valid}/{coreg.tie_points_total}</td>
              <td>{coreg.confidence:.2f}</td>
            </tr>
          </tbody>
        </table>
        """
    else:
        coreg_html = "<p class='muted'>Corregistro VHR não executado (sem cena óptica VHR livre de nuvens).</p>"

    html_doc = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Dossiê Visual 2m — OpenDelta-VHR | {_esc(deltapack.cod_imovel)}</title>
  <style>
    :root {{
      --ink: #0f172a;
      --muted: #475569;
      --bg: #f8fafc;
      --card: #ffffff;
      --border: #cbd5e1;
      --accent: #0f766e;
      --accent-soft: #f0fdfa;
      --warn-bg: #fffbeb;
      --warn-border: #f59e0b;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      color: var(--ink);
      background: var(--bg);
      line-height: 1.5;
    }}
    main {{
      max-width: 1220px;
      margin: 0 auto;
      padding: 24px 20px 48px;
    }}
    header.hero {{
      background: #0f172a;
      color: #f8fafc;
      border-radius: 12px;
      padding: 24px 28px;
      margin-bottom: 20px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 16px;
      align-items: flex-start;
    }}
    header.hero h1 {{ margin: 0 0 6px; font-size: 1.45rem; letter-spacing: -0.01em; overflow-wrap: anywhere; }}
    header.hero p {{ margin: 0 0 4px; color: #cbd5e1; font-size: 0.92rem; overflow-wrap: anywhere; }}
    header.hero code {{ background: rgba(255, 255, 255, 0.14); color: #f8fafc; }}
    .seal-pill {{
      display: inline-block;
      padding: 8px 14px;
      border-radius: 999px;
      font-weight: 700;
      font-size: 0.82rem;
      color: {seal_fg};
      background: {seal_bg};
      border: 1px solid currentColor;
      max-width: 100%;
      overflow-wrap: anywhere;
    }}
    .notice-banner {{
      background: var(--warn-bg);
      border-left: 4px solid var(--warn-border);
      padding: 12px 16px;
      border-radius: 6px;
      margin-bottom: 20px;
      font-size: 0.9rem;
    }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 210px), 1fr));
      gap: 14px;
      margin-bottom: 22px;
    }}
    .kpi-card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px 16px;
    }}
    .kpi-label {{ font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); }}
    .kpi-value {{ font-size: 1.25rem; font-weight: 700; margin-top: 4px; color: var(--ink); }}
    .kpi-sub {{ font-size: 0.8rem; color: var(--muted); margin-top: 2px; }}
    section.block {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 20px 22px;
      margin-bottom: 20px;
    }}
    section.block h2 {{
      margin: 0 0 12px;
      font-size: 1.12rem;
      border-bottom: 1px solid #e2e8f0;
      padding-bottom: 8px;
    }}
    .panels-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 460px), 1fr));
      gap: 16px;
    }}
    figure.panel-card {{
      margin: 0;
      border: 1px solid var(--border);
      border-radius: 8px;
      overflow: hidden;
      background: #0b1120;
    }}
    .panel-head {{
      background: #f1f5f9;
      padding: 10px 12px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-start;
      gap: 8px;
    }}
    .panel-head h3 {{ margin: 0; font-size: 0.95rem; color: var(--ink); }}
    .panel-sub {{ margin: 2px 0 0; font-size: 0.78rem; color: var(--muted); overflow-wrap: anywhere; }}
    .badge {{
      background: #0f172a;
      color: #f8fafc;
      font-size: 0.72rem;
      font-weight: 600;
      padding: 4px 8px;
      border-radius: 6px;
      max-width: 100%;
    }}
    figure.panel-card img {{
      display: block;
      width: 100%;
      height: auto;
      background: #0b1120;
    }}
    .legend-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 16px;
      margin-bottom: 14px;
      font-size: 0.85rem;
    }}
    .legend-chip {{ display: inline-flex; align-items: center; gap: 6px; }}
    .swatch {{ width: 16px; height: 4px; display: inline-block; border-radius: 2px; }}
    table.metrics-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.86rem;
      overflow-x: auto;
      display: block;
    }}
    table.metrics-table th, table.metrics-table td {{
      text-align: left;
      padding: 8px 10px;
      border-bottom: 1px solid #e2e8f0;
    }}
    table.metrics-table th {{ background: #f8fafc; color: var(--muted); font-weight: 600; }}
    code {{
      background: #f1f5f9;
      padding: 2px 5px;
      border-radius: 4px;
      font-size: 0.82rem;
      word-break: break-all;
    }}
    .muted {{ color: var(--muted); }}
    footer.audit-footer {{
      font-size: 0.8rem;
      color: var(--muted);
      border-top: 1px solid var(--border);
      padding-top: 16px;
      margin-top: 24px;
    }}
    @media print {{
      body {{ background: #fff; }}
      main {{ max-width: 100%; padding: 0; }}
      section.block, figure.panel-card {{ break-inside: avoid; }}
    }}
  </style>
</head>
<body>
  <main>
    <header class="hero">
      <div>
        <h1>OpenDelta-VHR — Dossiê Visual 2m de Atualização &amp; Contestação Cartográfica</h1>
        <p>Imóvel CAR: <strong>{_esc(deltapack.cod_imovel)}</strong> · {_esc(property_meta.get("municipio"))}/{_esc(property_meta.get("uf"))} · Bioma: {_esc(property_meta.get("bioma"))}</p>
        <p>Gerado em {_esc(generated_utc)} · Licença <code>{_esc(reg.license_spdx)}</code> · Data de Corte: <code>{_esc(deltapack.cutoff_date)}</code></p>
      </div>
      <div>
        <span class="seal-pill">{_esc(iso_report.quality_seal)} (ISO 19157: {iso_report.quality_score:.1f}/100)</span>
      </div>
    </header>

    <div class="notice-banner" role="note">
      <strong>Postura Neutra (Do No Harm / HITL — Sem Decisão Jurídica por OCR):</strong>
      {_esc(reg.hitl_non_ocr_disclaimer)}<br />
      <strong>Posicionamento Pós-NICFI:</strong> {_esc(POST_NICFI_NOTICE)}
    </div>

    <div class="kpi-grid" aria-label="Resumo quantitativo do imóvel e do delta">
      <div class="kpi-card">
        <div class="kpi-label">Área do Imóvel (CAR)</div>
        <div class="kpi-value">{property_meta.get("area_ha", 0.0):.2f} ha</div>
        <div class="kpi-sub">{property_meta.get("m_fiscal", 0.0):.2f} MF · Status: {_esc(property_meta.get("status_imovel"))}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Alerta PRODES Pós-31/07/2019</div>
        <div class="kpi-value">{property_meta.get("prodes_2019_area_ha", 0.0):.2f} ha</div>
        <div class="kpi-sub">{property_meta.get("prodes_2019_pct", 0.0):.1f}% do imóvel (referência INPE)</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Delta Espectral Detectado (v1)</div>
        <div class="kpi-value">{deltapack.spectral_summary.changed_area_ha:.2f} ha</div>
        <div class="kpi-sub">{deltapack.spectral_summary.changed_polygon_count} polígono(s) · ΔNDVI médio: {deltapack.spectral_summary.mean_dndvi:+.3f}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Classificação Neutra CMN 5.303</div>
        <div class="kpi-value" style="font-size:0.95rem;"><code>{_esc(deltapack.neutral_classification)}</code></div>
        <div class="kpi-sub">Status óptico: {_esc(deltapack.spectral_summary.optical_status)}</div>
      </div>
    </div>

    <section class="block">
      <h2>1. Evidência Multissensor Real (Âncora S2 2019 × Recente S2 × CBERS-4A WPM L4 2m × SAR)</h2>
      <div class="legend-row" aria-label="Legenda dos vetores sobrepostos">
        <span class="legend-chip"><span class="swatch" style="background:#00e5ff;"></span> Perímetro CAR (Base v0 Imutável)</span>
        <span class="legend-chip"><span class="swatch" style="background:#facc15;"></span> Alerta PRODES INPE (Referência)</span>
        <span class="legend-chip"><span class="swatch" style="background:#ff3b30;"></span> Delta Candidato OpenDelta v1 (Fila HITL)</span>
      </div>
      <div class="panels-grid">
        {"".join(panel_cards_html)}
      </div>
    </section>

    <section class="block">
      <h2>2. Corregistro Sub-Pixel Físico &amp; Acurácia Planimétrica PEC-PCD Relativa (ET-CQDG)</h2>
      <p>Corregistro realizado por correlação de fase FFT multi-tile (princípio AROSICS) com translação afim pura — <strong>zero pixels sintéticos (SEN2SR proibido)</strong>. RMSE/CE90 e PEC-PCD medem <strong>aderência posicional relativa ao referencial Sentinel-2 L2A</strong> (consistência multitemporal); a certificação cartográfica absoluta ET-CQDG 1:10.000 requer pontos de controle GNSS/IBGE (RBMC) na etapa de homologação estadual (OEMA):</p>
      {coreg_html}
    </section>

    <section class="block">
      <h2>3. Controle de Qualidade ISO 19157:2013 &amp; Cirurgia Topológica Versionada (v0 Imutável → v1)</h2>
      <table class="metrics-table">
        <thead>
          <tr>
            <th>Base v0 Imutável (ID)</th>
            <th>SHA-256 Base v0</th>
            <th>Geometrias Inválidas</th>
            <th>Sobreposições Internas</th>
            <th>Slivers</th>
            <th>Conservação de Área v0→v1</th>
            <th>Pixels Ópticos Válidos</th>
            <th>Fallback SAR Acionado</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>{_esc(deltapack.ref_base_version_id)}</code></td>
            <td><code>{_esc(deltapack.v0_sha256[:16])}…</code></td>
            <td>{iso_report.invalid_geometry_count}</td>
            <td>{iso_report.overlap_pair_count} ({iso_report.overlap_area_ha:.4f} ha)</td>
            <td>{iso_report.sliver_count}</td>
            <td>Δ {iso_report.area_conservation_error_pct:.3f}%</td>
            <td>{iso_report.optical_valid_pixel_pct:.1f}%</td>
            <td>{"Sim" if iso_report.sar_fallback_used else "Não"}</td>
          </tr>
        </tbody>
      </table>
      <p style="margin-top:12px;"><strong>Achados ISO 19157 (compatível com <code>geo-dataset-readiness</code>):</strong></p>
      <ul>{findings_li}</ul>
    </section>

    <section class="block">
      <h2>4. Proveniência STAC Aberta &amp; Cadeia de Custódia do DeltaPack</h2>
      <table class="metrics-table">
        <thead>
          <tr>
            <th>Camada da Cascata</th>
            <th>ID Oficial da Cena STAC</th>
            <th>Data</th>
            <th>Nível</th>
            <th>GSD</th>
            <th>Nuvem Cena</th>
          </tr>
        </thead>
        <tbody>
          {"".join(scene_rows)}
        </tbody>
      </table>
      <p style="margin-top:12px;">
        <strong>DeltaPack GeoPackage:</strong> <code>{_esc(deltapack.gpkg_path.name)}</code> ·
        <strong>SHA-256:</strong> <code>{_esc(deltapack.gpkg_sha256)}</code> ·
        <strong>Cenas CBERS-4A não-L4 rejeitadas:</strong> {cascade.rejected_non_l4_count}
      </p>
    </section>

    <footer class="audit-footer">
      <p><strong>Marcos Regulatórios de Referência:</strong> {_esc(reg.cmn_5193_mcr_2_9)} · {_esc(reg.cmn_5267_gt_300ha)} · {_esc(reg.cmn_5303_prodes)} · {_esc(reg.eudr_2025_2650)}.</p>
      <p><strong>OpenDelta-VHR</strong> (InovaCAR Desafio 2 · Bem Público Digital · <code>GPL-3.0-or-later</code>). Pronto para revisão humana no QGIS via plugin <code>opendelta_hitl</code>.</p>
    </footer>
  </main>
</body>
</html>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html_doc, encoding="utf-8")
    digest = hashlib.sha256(output_path.read_bytes()).hexdigest()
    return DossierOutput(html_path=output_path, html_sha256=digest)
