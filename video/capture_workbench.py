# SPDX-License-Identifier: GPL-3.0-or-later
"""Grava os 5 clipes reais 1920x1080 @ 30fps do Web Workbench OpenDelta-VHR (:8502)
via Playwright para o Vídeo 2 (Protótipo Técnico ao Vivo), além de capturas QA desktop/mobile.

Clipes gerados em video/public/captures/:
  1. clip_01_ba_comparator.mp4   (~30s) — Comparador 2m São Desidério/BA (S2 2019 × S2 2026 × CBERS-4A 2m + vetores SVG + métricas)
  2. clip_02_pa_amazonia_sar.mp4 (~29s) — Troca para Moju/PA (+9,24 m → RMSE 2,17 m) + Slider CBERS-4A 2m × Sentinel-1 RTC SAR sob nuvem
  3. clip_03_hitl_sha256.mp4     (~28s) — Aba Fila HITL (Analista Luana) registrando APROVAR_DELTA_V1 + cadeia SHA-256 ao vivo (zero OCR)
  4. clip_04_dossier_deltapack.mp4 (~25s) — Aba Dossiê 2m & Escala: cascata pós-NICFI + botão .gpkg + prévia integrada do Dossiê HTML/PDF
  5. clip_05_byokey_dpg.mp4      (~22s) — Aba BYO-Key & DPG Global: cutoff_date (2019-07-31 → 2020-12-31 EUDR → CO-RURAL) + provedores + bloqueios
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import Page, sync_playwright

VIDEO_DIR = Path(__file__).resolve().parent
REPO_DIR = VIDEO_DIR.parent
PUB_CAP_DIR = VIDEO_DIR / "public" / "captures"
QA_WEB_DIR = VIDEO_DIR / "out" / "qa_web"
HITL_LOG_PATH = REPO_DIR / "pilot_outputs" / "hitl_web_audit.jsonl"

PUB_CAP_DIR.mkdir(parents=True, exist_ok=True)
QA_WEB_DIR.mkdir(parents=True, exist_ok=True)

URL = "http://127.0.0.1:8502/"
CHROME_EXEC = "/usr/bin/google-chrome"

CURSOR_SCRIPT = r"""
(() => {
  if (window.__odDemoCursorReady) return;
  window.__odDemoCursorReady = true;
  window.addEventListener("DOMContentLoaded", () => {
    const style = document.createElement("style");
    style.textContent = `
      #demo-cursor {
        position: fixed;
        top: -100px;
        left: -100px;
        width: 28px;
        height: 28px;
        pointer-events: none;
        z-index: 999999;
        transform: translate(-3px, -2px);
        transition: transform 0.08s ease;
        filter: drop-shadow(0 3px 6px rgba(0,0,0,0.42));
      }
      #demo-cursor.clicking {
        transform: translate(-3px, -2px) scale(0.84);
      }
      .demo-ripple {
        position: fixed;
        width: 48px;
        height: 48px;
        border-radius: 999px;
        border: 3px solid #166534;
        background: rgba(22, 101, 52, 0.24);
        pointer-events: none;
        z-index: 999998;
        transform: translate(-50%, -50%) scale(0.3);
        opacity: 0.95;
        animation: demoRippleAnim 0.58s ease-out forwards;
      }
      @keyframes demoRippleAnim {
        to {
          transform: translate(-50%, -50%) scale(1.55);
          opacity: 0;
        }
      }
    `;
    document.head.appendChild(style);
    const cur = document.createElement("div");
    cur.id = "demo-cursor";
    cur.innerHTML = `<svg width="28" height="28" viewBox="0 0 28 28" fill="none">
      <path d="M4 3L22 14.5L14 16.5L10.5 24.5L4 3Z" fill="#ffffff" stroke="#111613" stroke-width="2.2" stroke-linejoin="round"/>
    </svg>`;
    document.body.appendChild(cur);
    document.addEventListener("mousemove", (e) => {
      cur.style.left = e.clientX + "px";
      cur.style.top = e.clientY + "px";
    }, true);
    document.addEventListener("mousedown", (e) => {
      cur.classList.add("clicking");
      const r = document.createElement("div");
      r.className = "demo-ripple";
      r.style.left = e.clientX + "px";
      r.style.top = e.clientY + "px";
      document.body.appendChild(r);
      setTimeout(() => r.remove(), 620);
    }, true);
    document.addEventListener("mouseup", () => {
      cur.classList.remove("clicking");
    }, true);
  });
})();
"""


def wait_images_loaded(page: Page, settle_ms: int = 450, timeout_ms: int = 10000) -> None:
    t0 = time.monotonic()
    while (time.monotonic() - t0) * 1000 < timeout_ms:
        ok = page.evaluate(
            """() => {
                const l = document.getElementById('img-left');
                const r = document.getElementById('img-right');
                if (!l || !r) return false;
                return l.complete && l.naturalWidth > 0 && r.complete && r.naturalWidth > 0;
            }"""
        )
        if ok:
            break
        page.wait_for_timeout(120)
    page.wait_for_timeout(settle_ms)


def smooth_move(page: Page, x: float, y: float, steps: int = 24, delay_ms: int = 14) -> None:
    page.mouse.move(x, y, steps=steps)
    page.wait_for_timeout(delay_ms)


def click_smooth(page: Page, selector: str, steps: int = 22, pause_before: int = 160) -> None:
    loc = page.locator(selector).first
    loc.wait_for(state="visible", timeout=15000)
    loc.scroll_into_view_if_needed()
    box = loc.bounding_box()
    if not box:
        loc.click()
        return
    cx = box["x"] + box["width"] / 2.0
    cy = box["y"] + box["height"] / 2.0
    smooth_move(page, cx, cy, steps=steps)
    page.wait_for_timeout(pause_before)
    page.mouse.down()
    page.wait_for_timeout(90)
    page.mouse.up()


def drag_slider_smooth(page: Page, targets_pct: list[float], step_ms: int = 32) -> None:
    """Arrasta fisicamente o divisor do comparador passando pelos percentuais indicados."""
    frame = page.locator("#compare-frame")
    frame.wait_for(state="visible", timeout=10000)
    box = frame.bounding_box()
    assert box is not None, "#compare-frame not visible"
    cy = box["y"] + box["height"] * 0.50

    cur_pct = page.evaluate("() => Number(document.getElementById('compare-divider')?.getAttribute('aria-valuenow') || 50)")
    start_x = box["x"] + box["width"] * (cur_pct / 100.0)
    smooth_move(page, start_x, cy, steps=20)
    page.mouse.down()
    page.wait_for_timeout(100)

    for target in targets_pct:
        steps = max(24, int(abs(target - cur_pct) * 0.95))
        for i in range(1, steps + 1):
            p = i / steps
            ease = p * p * (3 - 2 * p)
            val = cur_pct + (target - cur_pct) * ease
            x = box["x"] + box["width"] * (val / 100.0)
            page.mouse.move(x, cy)
            page.wait_for_timeout(step_ms)
        cur_pct = target
        page.wait_for_timeout(280)

    page.mouse.up()
    page.wait_for_timeout(180)


def smooth_scroll(page: Page, target_y: int, duration_ms: int = 950) -> None:
    page.evaluate(
        """([targetY, dur]) => new Promise((resolve) => {
            const startY = window.scrollY;
            const delta = targetY - startY;
            const t0 = performance.now();
            function step(now) {
                const p = Math.min(1, (now - t0) / dur);
                const ease = p < 0.5 ? 2*p*p : 1 - Math.pow(-2*p + 2, 2)/2;
                window.scrollTo(0, startY + delta * ease);
                if (p < 1) requestAnimationFrame(step);
                else resolve();
            }
            requestAnimationFrame(step);
        })""",
        [target_y, duration_ms],
    )


def smooth_scroll_iframe(page: Page, selector: str, target_y: int, duration_ms: int = 1200) -> None:
    page.evaluate(
        """([sel, targetY, dur]) => new Promise((resolve) => {
            const ifr = document.querySelector(sel);
            if (!ifr || !ifr.contentWindow) return resolve();
            const win = ifr.contentWindow;
            const startY = win.scrollY;
            const delta = targetY - startY;
            const t0 = performance.now();
            function step(now) {
                const p = Math.min(1, (now - t0) / dur);
                const ease = p < 0.5 ? 2*p*p : 1 - Math.pow(-2*p + 2, 2)/2;
                win.scrollTo(0, startY + delta * ease);
                if (p < 1) requestAnimationFrame(step);
                else resolve();
            }
            requestAnimationFrame(step);
        })""",
        [selector, target_y, duration_ms],
    )


def transcode_to_mp4(webm_path: Path, out_mp4: Path, trim_start_s: float = 0.65) -> float:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg,
        "-y",
        "-ss",
        f"{trim_start_s:.2f}",
        "-i",
        str(webm_path),
        "-vf",
        "fps=30,scale=1920:1080:flags=lanczos",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-an",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    proc = subprocess.run([ffmpeg, "-i", str(out_mp4)], capture_output=True, text=True)
    for line in proc.stderr.splitlines():
        if "Duration:" in line:
            part = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = part.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def record_clip(name: str, actions_fn) -> dict:
    print(f"\n[REC] Gravando {name} ...", flush=True)
    with tempfile.TemporaryDirectory(prefix="odvhr_cap_") as tmpdir:
        tmp = Path(tmpdir)
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=CHROME_EXEC,
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--font-render-hinting=none",
                ],
            )
            context = browser.new_context(
                viewport={"width": 1920, "height": 1080},
                device_scale_factor=1,
                locale="pt-BR",
                record_video_dir=str(tmp),
                record_video_size={"width": 1920, "height": 1080},
            )
            context.add_init_script(CURSOR_SCRIPT)
            page = context.new_page()
            page.goto(URL, wait_until="networkidle")
            wait_images_loaded(page, settle_ms=550)

            actions_fn(page)

            page.wait_for_timeout(450)
            video = page.video
            context.close()
            browser.close()
            raw_webm = Path(video.path())

        out_mp4 = PUB_CAP_DIR / f"{name}.mp4"
        dur = transcode_to_mp4(raw_webm, out_mp4, trim_start_s=0.65)
        size_mb = out_mp4.stat().st_size / (1024 * 1024)
        print(f"  ✓ {out_mp4.name}: {dur:.2f}s ({size_mb:.2f} MB)", flush=True)
        return {"name": name, "file": f"captures/{out_mp4.name}", "duration_s": round(dur, 3), "size_mb": round(size_mb, 2)}


# ==============================================================================
# 5 CLIPES REAIS DO WORKBENCH (:8502)
# ==============================================================================


def action_clip_01_ba_comparator(page: Page) -> None:
    """São Desidério/BA: S2 2019 × S2 2026 × CBERS-4A WPM L4 2m + vetores SVG + métricas."""
    page.wait_for_timeout(900)
    # 1. Trocar camada direita para Sentinel-2 2026 (10m) para mostrar abertura pós-2019
    click_smooth(page, "#select-right-layer", steps=20)
    page.select_option("#select-right-layer", "s2_recent")
    wait_images_loaded(page, settle_ms=500)
    drag_slider_smooth(page, [18, 82, 46], step_ms=28)
    page.wait_for_timeout(450)

    # 2. Clicar preset S2 2019 × CBERS-4A 2m (real 2m do INPE)
    click_smooth(page, '.preset-btn[data-left="s2_anchor"][data-right="cbers4a_2m"]', steps=22)
    wait_images_loaded(page, settle_ms=550)
    drag_slider_smooth(page, [84, 16, 44], step_ms=34)
    page.wait_for_timeout(500)

    # 3. Alternar sobreposições vetoriais SVG (PRODES e Delta v1) ao vivo
    click_smooth(page, '.toggle-chip[data-overlay="prodes"]', steps=18, pause_before=120)
    page.wait_for_timeout(550)
    click_smooth(page, '.toggle-chip[data-overlay="prodes"]', steps=14, pause_before=120)
    page.wait_for_timeout(400)
    click_smooth(page, '.toggle-chip[data-overlay="delta_v1"]', steps=18, pause_before=120)
    page.wait_for_timeout(550)
    click_smooth(page, '.toggle-chip[data-overlay="delta_v1"]', steps=14, pause_before=120)
    page.wait_for_timeout(450)

    # 4. Rolar suavemente para evidenciar RMSE 2,99 m, PEC-PCD Classe B 1:10k / A 1:25k, 153,27 ha (97,7%) e ISO 100/100
    smooth_scroll(page, 210, duration_ms=1100)
    page.wait_for_timeout(900)
    box_coreg = page.locator("#card-coreg").bounding_box()
    if box_coreg:
        smooth_move(page, box_coreg["x"] + 160, box_coreg["y"] + 80, steps=24)
    page.wait_for_timeout(1600)
    box_topo = page.locator("#card-topology").bounding_box()
    if box_topo:
        smooth_move(page, box_topo["x"] + 160, box_topo["y"] + 90, steps=24)
    page.wait_for_timeout(1800)


def action_clip_02_pa_amazonia_sar(page: Page) -> None:
    """Moju/PA (Amazônia Legal): troca de piloto (+9,24 m → RMSE 2,17 m) + CBERS-4A 2m × Sentinel-1 SAR."""
    page.wait_for_timeout(700)
    # 1. Trocar para Piloto 2 (Amazônia Legal — Moju/PA)
    click_smooth(page, '.pilot-pill[data-pilot-id="amazonia_pa_moju"]', steps=24, pause_before=220)
    wait_images_loaded(page, settle_ms=750)

    # Mostrar card de corregistro (+9,24 m -> RMSE 2,17 m)
    box_coreg = page.locator("#card-coreg").bounding_box()
    if box_coreg:
        smooth_move(page, box_coreg["x"] + 190, box_coreg["y"] + 95, steps=24)
    page.wait_for_timeout(1600)

    # 2. Selecionar preset CBERS-4A 2m × Sentinel-1 SAR
    click_smooth(page, '.preset-btn[data-left="cbers4a_2m"][data-right="sentinel1_sar"]', steps=24, pause_before=220)
    wait_images_loaded(page, settle_ms=650)

    # 3. Arrastar divisor perfurando a nuvem cúmulus com o radar Banda C
    drag_slider_smooth(page, [14, 86, 26, 62], step_ms=34)
    page.wait_for_timeout(750)

    # 4. Rolar suavemente e destacar selo ISO 19157: 100/100 (APROVADO_COM_RESSALVA_NUVEM_SAR) + SAR VV/VH dB
    smooth_scroll(page, 180, duration_ms=1000)
    page.wait_for_timeout(600)
    box_iso = page.locator("#card-iso19157").bounding_box()
    if box_iso:
        smooth_move(page, box_iso["x"] + 170, box_iso["y"] + 70, steps=22)
    page.wait_for_timeout(1800)
    box_topo = page.locator("#card-topology").bounding_box()
    if box_topo:
        smooth_move(page, box_topo["x"] + 170, box_topo["y"] + 110, steps=22)
    page.wait_for_timeout(1900)


def action_clip_03_hitl_sha256(page: Page) -> None:
    """Fila HITL (Analista Luana): seleciona delta BA, preenche protocolo + nota, aprova e gera SHA-256 ao vivo."""
    page.wait_for_timeout(500)
    # 1. Abrir aba Fila HITL
    click_smooth(page, "#tab-btn-hitl", steps=20, pause_before=160)
    page.locator("#hitl-polygons-tbody tr").first.wait_for(state="visible", timeout=10000)
    page.wait_for_timeout(1200)

    # 2. Selecionar primeiro polígono Delta v1 de São Desidério/BA
    click_smooth(page, "#hitl-polygons-tbody tr:first-child", steps=20, pause_before=180)
    page.wait_for_timeout(750)

    # 3. Rolar levemente para enquadrar formulário e cadeia SHA-256 lado a lado
    smooth_scroll(page, 150, duration_ms=800)
    page.wait_for_timeout(400)

    # 4. Preencher Protocolo Estadual (manual, sem OCR) e Nota Técnica
    click_smooth(page, "#hitl-protocol", steps=18, pause_before=120)
    page.locator("#hitl-protocol").fill("")
    page.locator("#hitl-protocol").type("INEMA-BA-2026/004812", delay=48)
    page.wait_for_timeout(350)

    click_smooth(page, "#hitl-note", steps=18, pause_before=120)
    page.locator("#hitl-note").fill("")
    page.locator("#hitl-note").type(
        "Conferência visual CBERS-4A WPM L4 2m (RMSE 2,99 m, aderência 97,7% PRODES). Zero decisão por OCR.",
        delay=26,
    )
    page.wait_for_timeout(550)

    # 5. Posicionar sobre "Aprovar Delta v1", pausar 0,8s e clicar
    btn_sel = '.decision-actions button[data-decision="APROVAR_DELTA_V1"]'
    loc = page.locator(btn_sel).first
    box = loc.bounding_box()
    if box:
        smooth_move(page, box["x"] + box["width"] / 2.0, box["y"] + box["height"] / 2.0, steps=22)
    page.wait_for_timeout(850)
    page.mouse.down()
    page.wait_for_timeout(95)
    page.mouse.up()

    # 6. Esperar feedback + atualização da cadeia SHA-256 ao vivo
    page.locator("#hitl-feedback").wait_for(state="visible", timeout=10000)
    page.wait_for_timeout(1200)

    # Mover cursor para a cadeia SHA-256 íntegra à direita
    chain_box = page.locator(".chain-card").bounding_box()
    if chain_box:
        smooth_move(page, chain_box["x"] + 210, chain_box["y"] + 150, steps=26)
    page.wait_for_timeout(2400)
    if chain_box:
        smooth_move(page, chain_box["x"] + 210, chain_box["y"] + 290, steps=22)
    page.wait_for_timeout(2200)


def action_clip_04_dossier_deltapack(page: Page) -> None:
    """Dossiê Visual 2m HTML/PDF + DeltaPack .gpkg + Cascata Pós-NICFI."""
    page.wait_for_timeout(450)
    click_smooth(page, "#tab-btn-dossier", steps=20, pause_before=160)
    page.locator("#cascade-grid .cascade-step").first.wait_for(state="visible", timeout=10000)
    page.wait_for_timeout(1300)

    # Destacar botões de Dossiê e Download .gpkg
    gpkg_box = page.locator("#link-download-gpkg").bounding_box()
    if gpkg_box:
        smooth_move(page, gpkg_box["x"] + gpkg_box["width"] / 2.0, gpkg_box["y"] + gpkg_box["height"] / 2.0, steps=24)
    page.wait_for_timeout(1400)

    # Percorrer visualmente a Cascata Pós-NICFI
    casc_box = page.locator("#cascade-grid").bounding_box()
    if casc_box:
        smooth_move(page, casc_box["x"] + casc_box["width"] * 0.35, casc_box["y"] + 70, steps=24)
        page.wait_for_timeout(1100)
        smooth_move(page, casc_box["x"] + casc_box["width"] * 0.72, casc_box["y"] + 70, steps=24)
    page.wait_for_timeout(1100)

    # Rolar para a prévia integrada do Dossiê Visual 2m HTML/PDF
    smooth_scroll(page, 460, duration_ms=1100)
    page.wait_for_timeout(1400)

    # Rolar suavemente dentro do iframe do Dossiê autocontido (4 painéis + PEC-PCD + ISO + ART)
    smooth_scroll_iframe(page, "#dossier-iframe", 420, duration_ms=1500)
    page.wait_for_timeout(1800)
    smooth_scroll_iframe(page, "#dossier-iframe", 920, duration_ms=1500)
    page.wait_for_timeout(2000)
    smooth_scroll_iframe(page, "#dossier-iframe", 1420, duration_ms=1400)
    page.wait_for_timeout(2100)


def action_clip_05_byokey_dpg(page: Page) -> None:
    """BYO-Key & DPG Global: cutoff_date (CMN 5.303 → EUDR → CO-RURAL) + fontes bloqueadas + provedores."""
    page.wait_for_timeout(450)
    click_smooth(page, "#tab-btn-byo", steps=20, pause_before=160)
    page.locator("#cutoff-presets button").first.wait_for(state="visible", timeout=10000)
    page.wait_for_timeout(1300)

    # 1. Alternar cutoff_date para EUDR (2020-12-31)
    click_smooth(page, '#cutoff-presets button[data-cutoff="2020-12-31"]', steps=22, pause_before=200)
    page.wait_for_timeout(1800)

    # 2. Alternar jurisdição para Colômbia (CO-RURAL)
    click_smooth(page, "#select-jurisdiction", steps=18, pause_before=150)
    page.select_option("#select-jurisdiction", "CO-RURAL")
    page.wait_for_timeout(1700)

    # 3. Destacar checklist GPL-3.0 / UN DPGA e tabela de Fontes Bloqueadas à direita
    dpg_box = page.locator("#dpg-checklist").bounding_box()
    if dpg_box:
        smooth_move(page, dpg_box["x"] + 200, dpg_box["y"] + 60, steps=22)
    page.wait_for_timeout(1500)
    forb_box = page.locator("#forbidden-sources-tbody").bounding_box()
    if forb_box:
        smooth_move(page, forb_box["x"] + 180, forb_box["y"] + 90, steps=22)
    page.wait_for_timeout(1600)

    # 4. Rolar até Contrato Aberto BYO-Key (STAC / COG / TMS) e alternar provedores
    smooth_scroll(page, 560, duration_ms=1100)
    page.wait_for_timeout(900)
    click_smooth(page, '#provider-tabs button[data-provider-idx="1"]', steps=20, pause_before=160)
    page.wait_for_timeout(1700)
    click_smooth(page, '#provider-tabs button[data-provider-idx="2"]', steps=20, pause_before=160)
    page.wait_for_timeout(1700)
    click_smooth(page, '#provider-tabs button[data-provider-idx="0"]', steps=20, pause_before=160)
    page.wait_for_timeout(1600)


def capture_responsive_qa() -> None:
    """Captura evidências visuais Playwright (desktop 1440x900 e mobile 390x844) do Workbench :8502."""
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_EXEC, headless=True, args=["--no-sandbox"])
        for label, vp in [("desktop_1440x900", {"width": 1440, "height": 900}), ("mobile_390x844", {"width": 390, "height": 844})]:
            ctx = browser.new_context(viewport=vp, locale="pt-BR")
            page = ctx.new_page()
            page.goto(URL, wait_until="networkidle")
            wait_images_loaded(page, settle_ms=400)
            page.screenshot(path=str(QA_WEB_DIR / f"{label}_comparator.png"), full_page=False)
            ctx.close()
        browser.close()
    print(f"[QA] Capturas responsivas salvas em {QA_WEB_DIR}", flush=True)


def main() -> None:
    # Backup determinístico do estado inicial do log HITL (1 registro canônico Moju/PA)
    initial_hitl = HITL_LOG_PATH.read_text(encoding="utf-8") if HITL_LOG_PATH.exists() else ""
    first_line = initial_hitl.strip().splitlines()[0] + "\n" if initial_hitl.strip() else ""
    if first_line:
        HITL_LOG_PATH.write_text(first_line, encoding="utf-8")

    manifest = []
    manifest.append(record_clip("clip_01_ba_comparator", action_clip_01_ba_comparator))
    manifest.append(record_clip("clip_02_pa_amazonia_sar", action_clip_02_pa_amazonia_sar))
    manifest.append(record_clip("clip_03_hitl_sha256", action_clip_03_hitl_sha256))
    manifest.append(record_clip("clip_04_dossier_deltapack", action_clip_04_dossier_deltapack))
    manifest.append(record_clip("clip_05_byokey_dpg", action_clip_05_byokey_dpg))

    capture_responsive_qa()

    (PUB_CAP_DIR / "captures_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Validar integridade da cadeia SHA-256 após gravação (2 registros canônicos: PA + BA)
    sys.path.insert(0, str(REPO_DIR / "src"))
    from opendelta_vhr.qgis_plugin.opendelta_hitl.audit_log import verify_hitl_audit_chain

    ok, count = verify_hitl_audit_chain(HITL_LOG_PATH)
    print(f"\n[HITL] Cadeia SHA-256 pós-gravação: valid={ok}, entries={count}", flush=True)
    if not ok or count > 2:
        # Restaura baseline determinístico se algo fugiu do esperado
        HITL_LOG_PATH.write_text(first_line, encoding="utf-8")
        ok2, count2 = verify_hitl_audit_chain(HITL_LOG_PATH)
        print(f"[HITL] Restaurado para baseline limpo: valid={ok2}, entries={count2}", flush=True)

    print("\n=== RESUMO DOS CLIPES GRAVADOS ===", flush=True)
    for item in manifest:
        print(f"  {item['name']:28s} | {item['duration_s']:6.2f}s | {item['size_mb']:5.2f} MB", flush=True)


if __name__ == "__main__":
    main()
