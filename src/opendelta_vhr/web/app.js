/* SPDX-License-Identifier: GPL-3.0-or-later */
(() => {
  "use strict";

  const state = {
    pilots: [],
    benchmark: null,
    cloudySar: null,
    activePilotId: null,
    activePilotDetail: null,
    activeTab: "comparator",
    leftLayerKey: "s2_anchor",
    rightLayerKey: "cbers4a_2m",
    splitPct: 50,
    overlays: {
      car_v0: true,
      prodes: true,
      delta_v1: true,
    },
    selectedDeltaId: null,
    hitlEntries: [],
    hitlChainValid: true,
    filterPilotOnly: false,
    byoConfig: null,
    activeProviderIndex: 0,
  };

  const $ = (id) => document.getElementById(id);

  function esc(val) {
    return String(val ?? "—")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  function fmtNum(val, decimals = 2) {
    if (val === null || val === undefined || Number.isNaN(Number(val))) return "—";
    return Number(val).toLocaleString("pt-BR", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    });
  }

  function fmtCity(name) {
    if (!name) return "—";
    return String(name)
      .replace("Sao Desiderio", "São Desidério")
      .replace("Santa Quiteria", "Santa Quitéria")
      .replace("Corumba", "Corumbá")
      .replace("Sao Gabriel", "São Gabriel");
  }

  function shortLayerTitle(layer) {
    const map = {
      s2_anchor: "Sentinel-2 2019 (10m)",
      s2_recent: "Sentinel-2 2026 (10m)",
      cbers4a_2m: "CBERS-4A WPM L4 (2m)",
      dndvi: "ΔNDVI Change-First",
      sentinel1_sar: "Sentinel-1 RTC SAR",
    };
    return map[layer.key] || layer.label;
  }

  function fmtBytes(bytes) {
    if (!bytes) return "—";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  async function fetchJson(url, options) {
    const res = await fetch(url, options);
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || `Erro HTTP ${res.status}`);
    }
    return data;
  }

  /* ------------------------------------------------------------------------
   * Navigation Tabs
   * ------------------------------------------------------------------------ */
  function initTabs() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        switchTab(btn.dataset.tab);
      });
    });
  }

  function switchTab(tabName) {
    state.activeTab = tabName;
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      const active = btn.dataset.tab === tabName;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-selected", active ? "true" : "false");
    });

    const panelMap = {
      comparator: "panel-comparator",
      hitl: "panel-hitl",
      dossier: "panel-dossier",
      byo: "panel-byo",
    };
    Object.entries(panelMap).forEach(([key, panelId]) => {
      const panel = $(panelId);
      const isActive = key === tabName;
      panel.hidden = !isActive;
      panel.classList.toggle("is-active", isActive);
    });

    const strip = $("pilot-strip");
    strip.hidden = tabName === "byo";
    window.scrollTo({ top: 0, behavior: "instant" });

    if (tabName === "hitl") {
      refreshHitlLog();
    }
    if (tabName === "dossier" && state.activePilotDetail) {
      renderDossierTab(state.activePilotDetail);
    }
  }

  /* ------------------------------------------------------------------------
   * Pilot Loading & Switcher
   * ------------------------------------------------------------------------ */
  async function loadPilots() {
    const data = await fetchJson("/api/v1/pilots");
    state.pilots = data.pilots || [];
    state.benchmark = data.benchmark_6_biomas || null;
    state.cloudySar = data.cloudy_sar_validation || null;
    $("post-nicfi-caption").textContent = data.post_nicfi_notice || "";

    renderPilotSwitcher();
    renderBenchmarkSection();
    if (state.pilots.length > 0) {
      await selectPilot(state.pilots[0].pilot_id);
    }
  }

  function renderPilotSwitcher() {
    const container = $("pilot-switcher");
    container.innerHTML = state.pilots
      .map((p) => {
        const prop = p.property;
        const badges = p.summary_badges || {};
        const coreg = p.coregistration || {};
        const isSar = Boolean(badges.sar_fallback_triggered);
        const f1Text = badges.prodes_f1_pct !== null && badges.prodes_f1_pct !== undefined
          ? `F1 ${fmtNum(badges.prodes_f1_pct, 1)}%`
          : `PRODES ${fmtNum(badges.prodes_adherence_pct, 1)}%`;
        const highlight = isSar
          ? `${fmtCity(prop.municipio)}/${prop.uf} · +${fmtNum(coreg.shift_y_m, 2)} m · SAR`
          : `${fmtCity(prop.municipio)}/${prop.uf} · ${fmtNum(prop.area_ha, 0)} ha · ${f1Text}`;
        const isActive = p.pilot_id === state.activePilotId;
        return `
          <button
            type="button"
            class="pilot-pill ${isActive ? "is-active" : ""}"
            data-pilot-id="${esc(p.pilot_id)}"
            aria-pressed="${isActive ? "true" : "false"}"
          >
            <div class="pilot-pill-top">
              <span class="pilot-pill-name">${esc(prop.bioma)} (${esc(prop.uf)})</span>
              <span class="chip ${isSar ? "chip-amber" : "chip-forest"} mono">ISO ${fmtNum(badges.iso_score, 0)}</span>
            </div>
            <span class="pilot-pill-meta">${esc(highlight)}</span>
          </button>
        `;
      })
      .join("");

    container.querySelectorAll(".pilot-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectPilot(btn.dataset.pilotId);
      });
    });
  }

  async function selectPilot(pilotId) {
    state.activePilotId = pilotId;
    renderPilotSwitcher();

    const detail = await fetchJson(`/api/v1/pilots/${encodeURIComponent(pilotId)}`);
    state.activePilotDetail = detail;

    // Default comparator pair: Sentinel-2 2019 Anchor vs CBERS-4A 2m Real
    const availableKeys = detail.layers.map((l) => l.key);
    state.leftLayerKey = availableKeys.includes("s2_anchor") ? "s2_anchor" : availableKeys[0];
    state.rightLayerKey = availableKeys.includes("cbers4a_2m")
      ? "cbers4a_2m"
      : availableKeys[availableKeys.length - 1];

    // Default analyst matricula per state
    const analystInput = $("hitl-analyst-id");
    if (analystInput && (!analystInput.value || analystInput.value.startsWith("OEMA-"))) {
      analystInput.value = `OEMA-${detail.property.uf}-LUANA-1042`;
    }

    renderPilotMetaStrip(detail);
    renderComparator(detail);
    renderTelemetryCards(detail);
    renderBenchmarkSection();
    renderHitlPolygons(detail);
    if (state.activeTab === "dossier") {
      renderDossierTab(detail);
    }
    await refreshHitlLog();
  }

  function renderPilotMetaStrip(detail) {
    const prop = detail.property;
    const bbox = prop.bbox_wgs84 || [];
    const bboxStr =
      bbox.length === 4
        ? `${bbox[0].toFixed(4)}, ${bbox[1].toFixed(4)} → ${bbox[2].toFixed(4)}, ${bbox[3].toFixed(4)}`
        : "—";
    $("pilot-meta-strip").innerHTML = `
      <span>Imóvel CAR · Status <strong>${esc(prop.status_imovel)}</strong> · ${fmtNum(prop.m_fiscal, 2)} MF</span>
      <strong class="mono">${esc(prop.cod_imovel)}</strong>
      <span class="mono">WGS84: ${esc(bboxStr)}</span>
    `;
  }

  /* ------------------------------------------------------------------------
   * Tab 1: Interactive 2m Split-Curtain Comparator & Vector Overlays
   * ------------------------------------------------------------------------ */
  function renderComparator(detail) {
    const leftSel = $("select-left-layer");
    const rightSel = $("select-right-layer");

    const optionsHtml = detail.layers
      .map((l) => `<option value="${esc(l.key)}">${esc(l.label)}</option>`)
      .join("");
    leftSel.innerHTML = optionsHtml;
    rightSel.innerHTML = optionsHtml;
    leftSel.value = state.leftLayerKey;
    rightSel.value = state.rightLayerKey;

    // Set exact aspect ratio matching the pilot's real raster grid
    const ratio = detail.vector_overlays?.aspect_ratio || 1.75;
    $("compare-frame").style.aspectRatio = `${ratio} / 1`;

    renderPresets(detail);
    updateComparatorImages(detail);
    renderVectorOverlays(detail);
    applySplitPosition(state.splitPct);
  }

  function renderPresets(detail) {
    const keys = new Set(detail.layers.map((l) => l.key));
    const presets = [
      { label: "S2 2019 × CBERS-4A 2m", left: "s2_anchor", right: "cbers4a_2m" },
      { label: "S2 2026 × CBERS-4A 2m", left: "s2_recent", right: "cbers4a_2m" },
      { label: "ΔNDVI × CBERS-4A 2m", left: "dndvi", right: "cbers4a_2m" },
    ];
    if (keys.has("sentinel1_sar")) {
      presets.push({ label: "CBERS-4A 2m × Sentinel-1 SAR", left: "cbers4a_2m", right: "sentinel1_sar" });
      presets.push({ label: "S2 2019 × Sentinel-1 SAR", left: "s2_anchor", right: "sentinel1_sar" });
    }

    const row = $("preset-row");
    row.innerHTML = presets
      .filter((pr) => keys.has(pr.left) && keys.has(pr.right))
      .map((pr) => {
        const active = state.leftLayerKey === pr.left && state.rightLayerKey === pr.right;
        return `<button type="button" class="preset-btn ${active ? "is-active" : ""}" data-left="${pr.left}" data-right="${pr.right}">${esc(pr.label)}</button>`;
      })
      .join("");

    row.querySelectorAll(".preset-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.leftLayerKey = btn.dataset.left;
        state.rightLayerKey = btn.dataset.right;
        $("select-left-layer").value = state.leftLayerKey;
        $("select-right-layer").value = state.rightLayerKey;
        updateComparatorImages(state.activePilotDetail);
        renderPresets(state.activePilotDetail);
      });
    });
  }

  function updateComparatorImages(detail) {
    if (!detail) return;
    const findLayer = (k) => detail.layers.find((l) => l.key === k) || detail.layers[0];
    const left = findLayer(state.leftLayerKey);
    const right = findLayer(state.rightLayerKey);

    $("img-left").src = left.url;
    $("img-left").alt = `${left.label} — ${detail.property.municipio}/${detail.property.uf}`;
    $("img-right").src = right.url;
    $("img-right").alt = `${right.label} — ${detail.property.municipio}/${detail.property.uf}`;

    $("stamp-left").innerHTML = `
      <strong>${esc(shortLayerTitle(left))}</strong>
      <span>${esc(left.acquisition_date || "")} · ${left.nominal_gsd_m ? `${left.nominal_gsd_m}m` : ""}</span>
    `;
    $("stamp-right").innerHTML = `
      <strong>${esc(shortLayerTitle(right))}</strong>
      <span>${esc(right.acquisition_date || "")} · ${right.nominal_gsd_m ? `${right.nominal_gsd_m}m` : ""}</span>
    `;

    $("provenance-bar").innerHTML = `
      <div class="prov-cell">
        <strong>Esquerda:</strong> <span class="mono">${esc(left.scene_id || left.key)}</span><br />
        <span>${esc(left.subtitle)}</span>
      </div>
      <div class="prov-cell">
        <strong>Direita:</strong> <span class="mono">${esc(right.scene_id || right.key)}</span><br />
        <span>${esc(right.subtitle)}</span>
      </div>
    `;
  }

  function renderVectorOverlays(detail) {
    const svg = $("vector-overlay-svg");
    const vec = detail.vector_overlays;
    if (!vec) {
      svg.innerHTML = "";
      return;
    }
    svg.setAttribute("viewBox", `0 0 ${vec.viewBox_width} ${vec.viewBox_height}`);

    const parts = [];
    if (state.overlays.car_v0) {
      for (const item of vec.car_v0 || []) {
        parts.push(
          `<path class="vec-car" d="${esc(item.d)}" data-label="CAR Base v0 Imutável · ${esc(item.id)} (${fmtNum(item.area_ha, 1)} ha)" />`
        );
      }
    }
    if (state.overlays.prodes) {
      for (const item of vec.prodes || []) {
        parts.push(
          `<path class="vec-prodes" d="${esc(item.d)}" data-label="Alerta PRODES INPE ${item.prodes_year || ""} · ${esc(item.id)}" />`
        );
      }
    }
    if (state.overlays.delta_v1) {
      for (const item of vec.delta_v1 || []) {
        parts.push(
          `<path class="vec-delta" d="${esc(item.d)}" data-label="Delta v1 · ${esc(item.id)} · ${fmtNum(item.area_ha, 2)} ha · ΔNDVI ${item.dndvi ?? "—"}" />`
        );
      }
    }
    svg.innerHTML = parts.join("");

    const tooltip = $("vector-tooltip");
    svg.querySelectorAll("path").forEach((pathEl) => {
      pathEl.addEventListener("mouseenter", () => {
        tooltip.textContent = pathEl.dataset.label;
        tooltip.hidden = false;
      });
      pathEl.addEventListener("mouseleave", () => {
        tooltip.hidden = true;
      });
    });
  }

  function applySplitPosition(pct) {
    const clamped = Math.max(0, Math.min(100, pct));
    state.splitPct = clamped;
    $("compare-clip").style.clipPath = `inset(0 ${100 - clamped}% 0 0)`;
    $("compare-divider").style.left = `${clamped}%`;
    $("compare-divider").setAttribute("aria-valuenow", String(Math.round(clamped)));
  }

  function initComparatorControls() {
    $("select-left-layer").addEventListener("change", (e) => {
      state.leftLayerKey = e.target.value;
      updateComparatorImages(state.activePilotDetail);
      renderPresets(state.activePilotDetail);
    });
    $("select-right-layer").addEventListener("change", (e) => {
      state.rightLayerKey = e.target.value;
      updateComparatorImages(state.activePilotDetail);
      renderPresets(state.activePilotDetail);
    });
    $("btn-swap-layers").addEventListener("click", () => {
      const tmp = state.leftLayerKey;
      state.leftLayerKey = state.rightLayerKey;
      state.rightLayerKey = tmp;
      $("select-left-layer").value = state.leftLayerKey;
      $("select-right-layer").value = state.rightLayerKey;
      updateComparatorImages(state.activePilotDetail);
      renderPresets(state.activePilotDetail);
    });

    document.querySelectorAll(".toggle-chip[data-overlay]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const key = btn.dataset.overlay;
        state.overlays[key] = !state.overlays[key];
        btn.classList.toggle("is-on", state.overlays[key]);
        btn.setAttribute("aria-pressed", state.overlays[key] ? "true" : "false");
        renderVectorOverlays(state.activePilotDetail);
      });
    });

    // Pointer + touch dragging on the optical frame
    const frame = $("compare-frame");
    const divider = $("compare-divider");
    let dragging = false;

    function setFromClientX(clientX) {
      const rect = frame.getBoundingClientRect();
      if (rect.width <= 0) return;
      const pct = ((clientX - rect.left) / rect.width) * 100;
      applySplitPosition(pct);
    }

    frame.addEventListener("pointerdown", (e) => {
      dragging = true;
      frame.setPointerCapture(e.pointerId);
      setFromClientX(e.clientX);
    });

    frame.addEventListener("pointermove", (e) => {
      if (!dragging) return;
      setFromClientX(e.clientX);
    });

    const stopDrag = () => {
      dragging = false;
    };
    frame.addEventListener("pointerup", stopDrag);
    frame.addEventListener("pointercancel", stopDrag);

    // Keyboard accessibility for the slider
    divider.addEventListener("keydown", (e) => {
      const step = e.shiftKey ? 10 : 2;
      if (e.key === "ArrowLeft") {
        e.preventDefault();
        applySplitPosition(state.splitPct - step);
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        applySplitPosition(state.splitPct + step);
      } else if (e.key === "Home") {
        e.preventDefault();
        applySplitPosition(0);
      } else if (e.key === "End") {
        e.preventDefault();
        applySplitPosition(100);
      }
    });
  }

  /* ------------------------------------------------------------------------
   * Telemetry Sidebar Cards (ISO 19157, Coregistration, Topological Surgery)
   * ------------------------------------------------------------------------ */
  function renderTelemetryCards(detail) {
    const iso = detail.iso19157;
    const coreg = detail.coregistration;
    const spec = detail.spectral_delta;
    const dp = detail.deltapack;
    const prop = detail.property;
    const isSarCaveat = iso.quality_seal.includes("SAR");

    // Card 1: ISO 19157:2013 Seal
    $("card-iso19157").innerHTML = `
      <div class="seal-header">
        <div>
          <h2 class="card-title">Selo ISO 19157:2013</h2>
          <p class="card-sub">Compatível com <code>geo-dataset-readiness</code></p>
        </div>
        <span class="score-big mono">${fmtNum(iso.quality_score, 0)}/100</span>
      </div>
      <div style="margin-bottom: 10px;">
        <span class="chip ${isSarCaveat ? "chip-amber" : "chip-forest"} mono">${esc(iso.quality_seal)}</span>
      </div>
      <div class="kv-grid">
        <div class="kv-item">
          <span class="kv-label">Geometrias Inválidas</span>
          <span class="kv-val is-forest">${iso.invalid_geometry_count}</span>
        </div>
        <div class="kv-item">
          <span class="kv-label">Sobreposições / Slivers</span>
          <span class="kv-val is-forest">${iso.overlap_pair_count} / ${iso.sliver_count}</span>
        </div>
        <div class="kv-item">
          <span class="kv-label">Conservação v0→v1</span>
          <span class="kv-val">Δ ${fmtNum(iso.area_conservation_error_pct, 3)}%</span>
        </div>
        <div class="kv-item">
          <span class="kv-label">Pixels Ópticos Válidos</span>
          <span class="kv-val">${fmtNum(iso.optical_valid_pixel_pct, 1)}%</span>
        </div>
      </div>
    `;

    // Card 2: Coregistration & Honest Relative PEC-PCD
    $("card-coreg").innerHTML = `
      <div class="card-head">
        <div>
          <h2 class="card-title">Corregistro Sub-Pixel &amp; PEC-PCD Relativo</h2>
          <p class="card-sub">Aderência relativa ao Sentinel-2 L2A (ET-CQDG 1:10k absoluto exige GNSS/IBGE na OEMA)</p>
        </div>
        <span class="chip chip-forest mono">${coreg.tie_points_valid}/${coreg.tie_points_total} tie-pts</span>
      </div>
      <div class="kv-grid">
        <div class="kv-item">
          <span class="kv-label">Deslocamento ΔX / ΔY</span>
          <span class="kv-val">${coreg.shift_x_m >= 0 ? "+" : ""}${fmtNum(coreg.shift_x_m, 2)} m / ${coreg.shift_y_m >= 0 ? "+" : ""}${fmtNum(coreg.shift_y_m, 2)} m</span>
        </div>
        <div class="kv-item">
          <span class="kv-label">Magnitude |Δ|</span>
          <span class="kv-val">${fmtNum(coreg.shift_magnitude_m, 2)} m</span>
        </div>
        <div class="kv-item">
          <span class="kv-label">RMSE Relativo (S2)</span>
          <span class="kv-val is-forest">${fmtNum(coreg.rmse_radial_m, 2)} m</span>
        </div>
        <div class="kv-item">
          <span class="kv-label">CE90 Relativo (90%)</span>
          <span class="kv-val">${fmtNum(coreg.ce90_m, 2)} m</span>
        </div>
      </div>
      <div class="pec-scale-row" aria-label="Declaração honesta PEC-PCD relativo por escala">
        <span class="chip chip-neutral mono">1:10k rel. · ${esc(coreg.pec_pcd_10k.replace(" (1:10.000)", ""))}</span>
        <span class="chip chip-forest mono">1:25k rel. · ${esc(coreg.pec_pcd_25k.replace(" (1:25.000)", ""))}</span>
        <span class="chip chip-forest mono">1:50k rel. · ${esc(coreg.pec_pcd_50k.replace(" (1:50.000)", ""))}</span>
      </div>
    `;

    // Card 3: Topological Surgery v0 -> v1
    const cm = detail.confusion_matrix_prodes;
    const fourthCell = detail.stac_scenes.sar_fallback_triggered
      ? `<div class="kv-item">
           <span class="kv-label">Fallback SAR (VV / VH)</span>
           <span class="kv-val">${fmtNum(spec.sar_mean_vv_db, 2)} / ${fmtNum(spec.sar_mean_vh_db, 2)} dB</span>
         </div>`
      : cm
      ? `<div class="kv-item">
           <span class="kv-label">Matriz PRODES (F1 / IoU)</span>
           <span class="kv-val is-forest">${fmtNum(cm.f1 * 100, 1)}% / ${fmtNum(cm.iou * 100, 1)}%</span>
         </div>`
      : `<div class="kv-item">
           <span class="kv-label">Aderência ao PRODES</span>
           <span class="kv-val is-forest">${fmtNum(detail.summary_badges.prodes_adherence_pct, 1)}%</span>
         </div>`;

    $("card-topology").innerHTML = `
      <div class="card-head">
        <div>
          <h2 class="card-title">Cirurgia Topológica (v0 → v1)</h2>
          <p class="card-sub">Base 2008 congelada · Área equivalente EPSG:6933</p>
        </div>
        <span class="chip chip-neutral mono">${spec.changed_polygon_count} polígono(s)</span>
      </div>
      <div class="kv-grid">
        <div class="kv-item">
          <span class="kv-label">Delta v1 Candidato</span>
          <span class="kv-val is-alert">${fmtNum(spec.changed_area_ha, 2)} ha</span>
        </div>
        <div class="kv-item">
          <span class="kv-label">PRODES 2019 (INPE)</span>
          <span class="kv-val">${fmtNum(prop.prodes_2019_area_ha, 2)} ha</span>
        </div>
        <div class="kv-item">
          <span class="kv-label">ΔNDVI / ΔNBR Médio</span>
          <span class="kv-val">${fmtNum(spec.mean_dndvi, 3)} / ${fmtNum(spec.mean_dnbr, 3)}</span>
        </div>
        ${fourthCell}
      </div>
      <div class="hash-box">
        <strong>v0 Imutável:</strong> <code>${esc(dp.ref_base_version_id)}</code><br />
        <strong>SHA-256 v0:</strong> <code>${esc(dp.v0_sha256.slice(0, 24))}…</code><br />
        <strong>SHA-256 v1 .gpkg:</strong> <code>${esc(dp.gpkg_sha256.slice(0, 24))}…</code>
      </div>
    `;
  }

  function renderBenchmarkSection() {
    const card = $("benchmark-card");
    if (!card) return;
    const bench = state.benchmark;
    const sar = state.cloudySar;
    if (!bench) {
      card.hidden = true;
      return;
    }
    card.hidden = false;

    const agg = bench.aggregate || {};
    $("bench-n-biomes").textContent = `N = ${bench.n_biomes} biomas · ${bench.equal_area_crs}`;
    $("bench-mean-rmse").textContent = `RMSE rel. médio ${fmtNum(agg.mean_coreg_rmse_radial_m, 2)} m`;

    const tbody = $("benchmark-tbody");
    tbody.innerHTML = (bench.per_biome || [])
      .map((r) => {
        const active = r.slug === state.activePilotId;
        const isoChip = String(r.iso19157_seal || "").includes("SAR") ? "chip-amber" : "chip-forest";
        const shortPec = String(r.best_achieved_pec_relative || "N/D").replace(" (1:10.000)", " 1:10k");
        return `
          <tr class="${active ? "is-active-row" : ""}" data-bench-slug="${esc(r.slug)}">
            <td>
              <strong>${esc(r.bioma)}</strong><br />
              <span class="muted-sm">${esc(fmtCity(r.municipio))}/${esc(r.uf)}</span>
            </td>
            <td class="mono">${fmtNum(r.prodes_ha, 1)} / ${fmtNum(r.delta_v1_ha, 1)}</td>
            <td class="mono">${fmtNum(r.precision * 100, 1)}% / ${fmtNum(r.recall * 100, 1)}%</td>
            <td class="mono"><strong>${fmtNum(r.f1 * 100, 1)}%</strong> / ${fmtNum(r.iou * 100, 1)}%</td>
            <td class="mono">${fmtNum(r.coreg_rmse_radial_m, 2)} m · ${esc(shortPec)}</td>
            <td><span class="chip ${isoChip} mono">${fmtNum(r.iso19157_score, 0)}/100</span></td>
          </tr>
        `;
      })
      .join("");

    tbody.querySelectorAll("tr[data-bench-slug]").forEach((tr) => {
      tr.addEventListener("click", () => {
        if (tr.dataset.benchSlug && tr.dataset.benchSlug !== state.activePilotId) {
          selectPilot(tr.dataset.benchSlug);
        }
      });
    });

    $("benchmark-tfoot").innerHTML = `
      <tr>
        <td><strong>Agregado 6 Biomas</strong><br /><span class="muted-sm">Micro (área) · Macro (média)</span></td>
        <td class="mono">${fmtNum(agg.prodes_ha, 1)} / ${fmtNum(agg.delta_v1_ha, 1)}</td>
        <td class="mono">${fmtNum(agg.micro_precision * 100, 1)}% / ${fmtNum(agg.micro_recall * 100, 1)}%</td>
        <td class="mono"><strong>${fmtNum(agg.micro_f1 * 100, 1)}%</strong> / ${fmtNum(agg.micro_iou * 100, 1)}%<br /><span class="muted-sm">Macro F1 ${fmtNum(agg.macro_f1 * 100, 1)}%</span></td>
        <td class="mono">Média ${fmtNum(agg.mean_coreg_rmse_radial_m, 2)} m (rel. S2)</td>
        <td><span class="chip chip-forest mono">6/6 · 100</span></td>
      </tr>
    `;

    $("benchmark-notes").innerHTML = `
      <strong>Rigidez Metrológica &amp; Papel da Máscara v0 Multi-Classe:</strong>
      ${esc(bench.positional_reference_note)} ${esc(bench.v0_multiclass_note)}
    `;

    const sarBox = $("cloudy-sar-panel");
    if (!sar) {
      sarBox.hidden = true;
      return;
    }
    sarBox.hidden = false;
    const opt = sar.cloudy_optical_scene || {};
    const scenes = sar.sar_bitemporal_scenes || {};
    const met = sar.sar_bitemporal_metrics || {};

    sarBox.innerHTML = `
      <div class="sar-assay-head">
        <div>
          <h3 class="sar-assay-title">Ensaio Amazônia · Nuvem &gt;70% &amp; SAR Δγ0</h3>
          <p class="sar-assay-sub">${esc(fmtCity(sar.property?.municipio))}/${esc(sar.property?.uf)} · Órbita ${esc(scenes.orbit_state)} #${esc(scenes.relative_orbit)}</p>
        </div>
        <span class="chip chip-amber mono">${esc(opt.optical_status_triggered)}</span>
      </div>

      <div class="kv-grid">
        <div class="kv-item">
          <span class="kv-label">Nuvem S2 (Cena / SCL)</span>
          <span class="kv-val is-alert">${fmtNum(opt.scene_cloud_cover_pct, 1)}% / ${fmtNum(opt.local_scl_cloud_pct, 0)}%</span>
        </div>
        <div class="kv-item">
          <span class="kv-label">Polígonos Ópticos</span>
          <span class="kv-val is-forest">${opt.fabricated_optical_polygons ?? 0} (0 inventados)</span>
        </div>
      </div>

      <div class="sar-delta-list">
        <div class="sar-delta-row">
          <span><strong>Sentinel-1A RTC Δγ0 VH</strong> (PRODES vs. fora)</span>
          <span class="mono"><strong>${fmtNum(met.vh_inside_prodes?.delta_gamma0_mean_db, 2)} dB</strong> vs ${fmtNum(met.vh_outside_prodes?.delta_gamma0_mean_db, 2)} dB</span>
        </div>
        <div class="sar-delta-row">
          <span><strong>Sentinel-1A RTC Δγ0 VV</strong> (PRODES vs. fora)</span>
          <span class="mono"><strong>${fmtNum(met.vv_inside_prodes?.delta_gamma0_mean_db, 2)} dB</strong> vs ${fmtNum(met.vv_outside_prodes?.delta_gamma0_mean_db, 2)} dB</span>
        </div>
        <div class="sar-delta-row">
          <span>Queda estrutural SAR (≤ ${fmtNum(met.sar_drop_threshold_db, 1)} dB)</span>
          <span class="mono">${fmtNum(met.sar_structural_drop_total_ha, 1)} ha (${fmtNum(met.sar_structural_drop_inside_prodes_ha, 1)} ha PRODES)</span>
        </div>
      </div>

      <p class="sar-assay-foot mono">
        Óptico: ${esc(opt.scene_id)} (${esc(opt.acquisition_date)})<br />
        SAR: ${esc(scenes.pre_cutoff?.acquisition_date)} → ${esc(scenes.recent_2026?.acquisition_date)} (Copernicus RTC)
      </p>
    `;
  }

  /* ------------------------------------------------------------------------
   * Tab 2: HITL Analyst Queue & Live SHA-256 Chain
   * ------------------------------------------------------------------------ */
  function renderHitlPolygons(detail) {
    const polys = detail.delta_polygons || [];
    $("hitl-v0-badge").textContent = detail.deltapack.ref_base_version_id;

    if (!state.selectedDeltaId || !polys.some((p) => p.delta_id === state.selectedDeltaId)) {
      state.selectedDeltaId = polys.length > 0 ? polys[0].delta_id : `${detail.property.cod_imovel}_D001`;
    }

    const selectEl = $("hitl-delta-id");
    selectEl.innerHTML = polys
      .map((p) => `<option value="${esc(p.delta_id)}">${esc(p.delta_id)} (${fmtNum(p.area_ha, 2)} ha)</option>`)
      .join("");
    selectEl.value = state.selectedDeltaId;

    const tbody = $("hitl-polygons-tbody");
    tbody.innerHTML = polys
      .map((p) => {
        const selected = p.delta_id === state.selectedDeltaId;
        const shortId = p.delta_id.split("_").slice(-1)[0];
        return `
          <tr class="is-selectable ${selected ? "is-selected" : ""}" data-delta-id="${esc(p.delta_id)}">
            <td class="mono"><strong>${esc(shortId)}</strong><br /><span class="muted-sm">${esc(p.classe_sicar_ad)}</span></td>
            <td class="mono">${fmtNum(p.area_ha, 2)}</td>
            <td class="mono">${fmtNum(p.spectral_dndvi_mean, 3)}</td>
            <td class="mono">${p.vhr_coreg_rmse_m !== null ? `${fmtNum(p.vhr_coreg_rmse_m, 2)} m` : "—"}</td>
            <td class="mono">${esc(p.vhr_pec_pcd_class)}</td>
            <td><span class="chip chip-neutral">${esc(p.hitl_status)}</span></td>
          </tr>
        `;
      })
      .join("");

    tbody.querySelectorAll("tr[data-delta-id]").forEach((tr) => {
      tr.addEventListener("click", () => {
        state.selectedDeltaId = tr.dataset.deltaId;
        selectEl.value = state.selectedDeltaId;
        renderHitlPolygons(detail);
      });
    });
  }

  async function refreshHitlLog() {
    const query =
      state.filterPilotOnly && state.activePilotId
        ? `?pilot_id=${encodeURIComponent(state.activePilotId)}`
        : "";
    const data = await fetchJson(`/api/v1/hitl/log${query}`);
    state.hitlEntries = data.entries || [];
    state.hitlChainValid = Boolean(data.chain_valid);

    const badge = $("chain-integrity-badge");
    badge.textContent = state.hitlChainValid
      ? `Cadeia Íntegra · ${data.total_entries} reg.`
      : "Falha de Integridade!";
    badge.className = `chip mono ${state.hitlChainValid ? "chip-forest" : "chip-alert"}`;

    $("chain-count-label").textContent = `${data.filtered_count} exibido(s) de ${data.total_entries}`;

    const list = $("audit-chain-list");
    if (state.hitlEntries.length === 0) {
      list.innerHTML = `
        <li class="empty-state">
          Nenhum parecer registrado na sessão web ainda.<br />
          Selecione um polígono Delta v1 ao lado e clique em <strong>Aprovar Delta v1</strong>,
          <strong>Rejeitar · Pedir VHR</strong> ou <strong>Anexar Protocolo Estadual</strong> para iniciar a cadeia SHA-256.
        </li>
      `;
      return;
    }

    // Show newest on top while preserving exact prev -> current hash linkage
    const reversed = [...state.hitlEntries].reverse();
    list.innerHTML = reversed
      .map((entry, idx) => {
        const isReject = entry.decision.includes("REJEIT");
        const isProto = entry.decision.includes("PROTOCOLO");
        const itemCls = isReject ? "is-reject" : isProto ? "is-proto" : "";
        const chipCls = isReject ? "chip-alert" : isProto ? "chip-amber" : "chip-forest";
        const seqNum = state.hitlEntries.length - idx;
        return `
          <li class="audit-item ${itemCls}">
            <div class="audit-item-top">
              <span class="chip ${chipCls} mono">#${seqNum} · ${esc(entry.decision)}</span>
              <span class="mono muted-sm">${esc(entry.timestamp_utc.replace("T", " ").slice(0, 19))} UTC</span>
            </div>
            <div>
              <strong>${esc(entry.analyst_id)}</strong> · Delta <code class="mono">${esc(entry.delta_id)}</code>
              ${entry.oema_protocol ? `<br />Protocolo OEMA: <code>${esc(entry.oema_protocol)}</code>` : ""}
              ${entry.technical_note ? `<br /><em>${esc(entry.technical_note)}</em>` : ""}
            </div>
            <div class="audit-hashes">
              <span>prev_sha256: ${esc(entry.prev_entry_sha256 === "GENESIS" ? "GENESIS" : `${entry.prev_entry_sha256.slice(0, 24)}…`)}</span>
              <span>entry_sha256: ${esc(entry.entry_sha256.slice(0, 32))}…</span>
            </div>
          </li>
        `;
      })
      .join("");
  }

  function initHitlForm() {
    $("hitl-delta-id").addEventListener("change", (e) => {
      state.selectedDeltaId = e.target.value;
      if (state.activePilotDetail) {
        renderHitlPolygons(state.activePilotDetail);
      }
    });

    $("chk-filter-pilot-only").addEventListener("change", (e) => {
      state.filterPilotOnly = e.target.checked;
      refreshHitlLog();
    });

    document.querySelectorAll(".decision-actions button[data-decision]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await submitHitlDecision(btn.dataset.decision);
      });
    });
  }

  async function submitHitlDecision(decision) {
    const feedback = $("hitl-feedback");
    const detail = state.activePilotDetail;
    if (!detail) return;

    const analystId = $("hitl-analyst-id").value.trim();
    const deltaId = $("hitl-delta-id").value.trim();
    const protocol = $("hitl-protocol").value.trim();
    const note = $("hitl-note").value.trim();

    if (!analystId) {
      feedback.textContent = "Informe a matrícula ou identificador do analista humano antes de registrar.";
      feedback.className = "form-feedback is-error";
      feedback.hidden = false;
      $("hitl-analyst-id").focus();
      return;
    }

    if (decision === "ANEXAR_PROTOCOLO_ESTADUAL" && !protocol) {
      feedback.textContent = "Informe o número do Protocolo Estadual / Processo SEI para anexar à cadeia HITL.";
      feedback.className = "form-feedback is-error";
      feedback.hidden = false;
      $("hitl-protocol").focus();
      return;
    }

    try {
      const res = await fetchJson("/api/v1/hitl/decision", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          pilot_id: detail.pilot_id,
          delta_id: deltaId,
          cod_imovel: detail.property.cod_imovel,
          ref_base_version_id: detail.deltapack.ref_base_version_id,
          decision,
          analyst_id: analystId,
          oema_protocol: protocol,
          technical_note: note,
        }),
      });

      feedback.innerHTML = `
        Decisão <strong>${esc(res.entry.decision)}</strong> gravada na cadeia SHA-256 ·
        Hash: <code>${esc(res.entry.entry_sha256.slice(0, 20))}…</code>
        (${res.total_entries} evento(s) íntegros).
      `;
      feedback.className = "form-feedback";
      feedback.hidden = false;
      $("hitl-note").value = "";
      await refreshHitlLog();
    } catch (err) {
      feedback.textContent = `Não foi possível registrar a decisão: ${err.message}`;
      feedback.className = "form-feedback is-error";
      feedback.hidden = false;
    }
  }

  /* ------------------------------------------------------------------------
   * Tab 3: Dossier 2m & Post-NICFI Cascade
   * ------------------------------------------------------------------------ */
  function renderDossierTab(detail) {
    const prop = detail.property;
    const sc = detail.stac_scenes;

    $("dossier-heading").textContent = `Dossiê Visual 2m · ${fmtCity(prop.municipio)}/${prop.uf} (${prop.bioma})`;
    $("dossier-subheading").textContent = `Imóvel ${prop.cod_imovel} · ${fmtNum(prop.area_ha, 2)} ha · ${detail.iso19157.quality_seal}`;
    $("link-open-dossier").href = detail.dossier_url;
    $("link-download-gpkg").href = detail.gpkg_url;
    $("link-download-gpkg").download = detail.gpkg_filename;
    $("dossier-sha-label").textContent = `SHA-256 Dossiê: ${detail.artifacts.dossier_sha256.slice(0, 28)}…`;
    $("gpkg-meta-label").textContent = `${detail.gpkg_filename} · ${fmtBytes(detail.gpkg_size_bytes)}`;

    const iframe = $("dossier-iframe");
    if (iframe.getAttribute("src") !== detail.dossier_url) {
      iframe.setAttribute("src", detail.dossier_url);
    }

    const tiers = [
      {
        tier: "Camada 1 · Triagem Change-First",
        name: "Sentinel-2 L2A (10 m)",
        active: true,
        desc: `Âncora ${sc.s2_anchor?.acquisition_date || "—"} (${sc.s2_anchor?.scene_id || "—"}) × Recente ${sc.s2_recent?.acquisition_date || "—"} (${sc.s2_recent?.scene_id || "—"}).`,
      },
      {
        tier: "Camada 2 · VHR Soberano Pós-NICFI",
        name: "CBERS-4A WPM L4 (2 m REAL)",
        active: Boolean(sc.cbers4a_l4_fused),
        desc: `INPE CC-BY · ${sc.cbers4a_l4_fused?.scene_id || "—"} · RMSE ${fmtNum(detail.coregistration.rmse_radial_m, 2)} m · Lançado 20/12/2019 (revisita 31d).`,
      },
      {
        tier: "Camada 3 · Fallback Nuvens",
        name: "Sentinel-1 RTC SAR (Banda C)",
        active: Boolean(sc.sentinel1_sar),
        desc: sc.sentinel1_sar
          ? `Ativo na Amazônia · ${sc.sentinel1_sar.scene_id} · VV ${fmtNum(detail.spectral_delta.sar_mean_vv_db, 2)} dB.`
          : "Em espera neste piloto (Cerrado com 0% de nuvem local em S2).",
      },
      {
        tier: "Camada 4 · Extensão Aberta",
        name: "Conector BYO-Key (STAC/COG/TMS)",
        active: true,
        desc: "Acopla Planet TFO, Brasil M.A.I.S./SCCON ou ortofotos estaduais via env var sem alterar o núcleo GPL-3.0.",
      },
    ];

    $("cascade-grid").innerHTML = tiers
      .map(
        (t) => `
        <div class="cascade-step ${t.active ? "" : "is-muted"}">
          <span class="cascade-tier">${esc(t.tier)}</span>
          <span class="cascade-name">${esc(t.name)}</span>
          <p class="cascade-desc">${esc(t.desc)}</p>
        </div>
      `
      )
      .join("");
  }

  function initDossierControls() {
    $("btn-print-dossier").addEventListener("click", () => {
      const iframe = $("dossier-iframe");
      if (iframe && iframe.contentWindow) {
        iframe.contentWindow.focus();
        iframe.contentWindow.print();
      }
    });
  }

  /* ------------------------------------------------------------------------
   * Tab 4: BYO-Key & Global UN DPGA
   * ------------------------------------------------------------------------ */
  async function loadByoConfig(cutoffDate = "2019-07-31", jurisdiction = "BR-SICAR") {
    const qs = `?cutoff_date=${encodeURIComponent(cutoffDate)}&jurisdiction_code=${encodeURIComponent(jurisdiction)}`;
    const data = await fetchJson(`/api/v1/config/byo-key${qs}`);
    state.byoConfig = data;

    $("byo-active-query").textContent = qs;
    $("runtime-config-json").textContent = JSON.stringify(data.runtime_config, null, 2);

    // Cutoff Presets
    const presetsEl = $("cutoff-presets");
    presetsEl.innerHTML = data.cutoff_presets
      .map((pr) => {
        const isCurrent =
          pr.id !== "CUSTOM_DPGA" &&
          pr.cutoff_date === cutoffDate &&
          pr.jurisdiction_code === jurisdiction;
        return `
          <button
            type="button"
            class="preset-btn ${isCurrent ? "is-active" : ""}"
            data-cutoff="${esc(pr.cutoff_date)}"
            data-jurisdiction="${esc(pr.jurisdiction_code)}"
          >
            ${esc(pr.label)}
          </button>
        `;
      })
      .join("");

    presetsEl.querySelectorAll("button").forEach((btn) => {
      btn.addEventListener("click", () => {
        $("input-cutoff-date").value = btn.dataset.cutoff;
        $("select-jurisdiction").value = btn.dataset.jurisdiction;
        loadByoConfig(btn.dataset.cutoff, btn.dataset.jurisdiction);
      });
    });

    // DPG Checklist
    const c = data.dpg_compliance;
    const checks = [
      ["Licença GPL-3.0-or-later", c.license === "GPL-3.0-or-later"],
      ["Alinhado UN DPGA", c.un_dpga_aligned],
      ["Zero Google Earth Engine", c.zero_google_earth_engine],
      ["Zero Pixels Sintéticos (SEN2SR)", c.zero_synthetic_pixels],
      ["Zero FABDEM (CC BY-NC-SA)", c.zero_fabdem],
      ["Zero Decisão Jurídica por OCR", c.zero_ocr_legal_decisions],
    ];
    $("dpg-checklist").innerHTML = checks
      .map(
        ([label, ok]) => `
        <div class="dpg-badge">
          <span class="dpg-check-icon" aria-hidden="true">${ok ? "✓" : "×"}</span>
          <span>${esc(label)}</span>
        </div>
      `
      )
      .join("");

    // Forbidden sources table
    $("forbidden-sources-tbody").innerHTML = Object.entries(data.forbidden_sources)
      .map(
        ([src, reason]) => `
        <tr>
          <td class="mono"><span class="chip chip-alert">${esc(src)}</span></td>
          <td>${esc(reason)}</td>
        </tr>
      `
      )
      .join("");

    // Provider templates + JSON Schema
    renderByoProviders(data);
  }

  function renderByoProviders(data) {
    const templates = data.provider_templates || [];
    const tabs = $("provider-tabs");
    const labels = {
      planet_tfo: "Planet TFO (TMS · 3m)",
      brasil_mais_sccon: "Brasil M.A.I.S. / SCCON (STAC · 3m)",
      ortofoto_estadual_oema: "Ortofoto Estadual OEMA (COG · 0,5m)",
      regional_stac_id_rdc: "Indonésia / RDC / Colômbia (STAC · DPGA)",
    };

    tabs.innerHTML = templates
      .map(
        (tpl, idx) => `
        <button
          type="button"
          class="preset-btn ${idx === state.activeProviderIndex ? "is-active" : ""}"
          data-provider-idx="${idx}"
        >
          ${esc(labels[tpl.provider_name] || tpl.provider_name)}
        </button>
      `
      )
      .join("");

    tabs.querySelectorAll("button").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.activeProviderIndex = Number(btn.dataset.providerIdx);
        renderByoProviders(data);
      });
    });

    const activeTpl = templates[state.activeProviderIndex] || templates[0];
    if (activeTpl) {
      $("provider-protocol-badge").textContent = activeTpl.protocol.toUpperCase();
      $("provider-template-json").textContent = JSON.stringify(activeTpl, null, 2);
    }
    $("provider-schema-json").textContent = JSON.stringify(data.provider_schema, null, 2);
  }

  function initByoControls() {
    const onChange = () => {
      const dt = $("input-cutoff-date").value;
      const jur = $("select-jurisdiction").value;
      if (dt) {
        loadByoConfig(dt, jur);
      }
    };
    $("input-cutoff-date").addEventListener("change", onChange);
    $("select-jurisdiction").addEventListener("change", onChange);
  }

  /* ------------------------------------------------------------------------
   * Bootstrap
   * ------------------------------------------------------------------------ */
  async function boot() {
    initTabs();
    initComparatorControls();
    initHitlForm();
    initDossierControls();
    initByoControls();
    await Promise.all([loadPilots(), loadByoConfig("2019-07-31", "BR-SICAR")]);
  }

  document.addEventListener("DOMContentLoaded", () => {
    boot().catch((err) => {
      console.error("OpenDelta-VHR boot error:", err);
    });
  });
})();
