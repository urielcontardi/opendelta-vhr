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

  function fmtBytes(bytes) {
    if (!bytes) return "—";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  function truncateCar(code) {
    if (!code) return "—";
    const s = String(code);
    if (s.length <= 24) return s;
    return `${s.slice(0, 16)}…${s.slice(-6)}`;
  }

  function shortBiomeName(bioma) {
    if (!bioma) return "—";
    return String(bioma).replace("Amazônia Legal", "Amazônia");
  }

  function pilotPillLabel(pilot) {
    const prop = pilot.property || {};
    const badges = pilot.summary_badges || {};
    const biome = shortBiomeName(prop.bioma);
    if (badges.sar_fallback_triggered) {
      return `${biome} · ${prop.uf} · Radar`;
    }
    if (pilot.pilot_id === "cerrado_ba_sao_desiderio") {
      return `${biome} · ${prop.uf} (${Math.round(prop.area_ha || 0)} ha)`;
    }
    return `${biome} · ${prop.uf}`;
  }

  function pilotMobileOptionLabel(pilot) {
    const prop = pilot.property || {};
    const badges = pilot.summary_badges || {};
    const biome = shortBiomeName(prop.bioma);
    const suffix = badges.sar_fallback_triggered
      ? "Radar sob nuvem"
      : `${Math.round(prop.area_ha || 0)} ha`;
    return `${biome} · ${fmtCity(prop.municipio)}/${prop.uf} (${suffix})`;
  }

  function humanQualityStatus(detail) {
    const seal = String(detail.iso19157?.quality_seal || "");
    if (seal.includes("SAR") || detail.stac_scenes?.sar_fallback_triggered) {
      return { text: "Nuvem alta · validado com radar", cls: "chip-amber" };
    }
    return { text: "Pronto para revisão", cls: "chip-forest" };
  }

  function humanHitlStatus(raw) {
    const map = {
      pendente_revisao_humana: { text: "Aguardando revisão", cls: "chip-neutral" },
      APROVADO_HITL: { text: "Mudança confirmada", cls: "chip-forest" },
      REJEITADO_HITL: { text: "Rejeitado", cls: "chip-alert" },
      PROTOCOLO_ESTADUAL_ANEXADO: { text: "Protocolo vinculado", cls: "chip-amber" },
    };
    return map[raw] || { text: String(raw || "Aguardando revisão").replaceAll("_", " "), cls: "chip-neutral" };
  }

  function humanDecisionLabel(decision) {
    const map = {
      APROVAR_DELTA_V1: "Mudança confirmada",
      REJEITAR_PEDIR_VHR: "Rejeitado (nova imagem)",
      ANEXAR_PROTOCOLO_ESTADUAL: "Protocolo vinculado",
    };
    return map[decision] || decision;
  }

  function humanOpticalStatus(raw) {
    if (raw === "pendente_janela_optica_vhr") {
      return "Aguardando janela sem nuvem";
    }
    return String(raw || "—").replaceAll("_", " ");
  }

  function humanPecShort(raw) {
    return String(raw || "—")
      .replace(" (1:10.000)", " 1:10k")
      .replace(" (1:25.000)", " 1:25k")
      .replace(" (1:50.000)", " 1:50k");
  }

  function humanStampCopy(layer, side) {
    const year = layer.acquisition_date ? String(layer.acquisition_date).slice(0, 4) : "";
    const gsd = layer.nominal_gsd_m ? `${layer.nominal_gsd_m} m` : "";
    const datePart = layer.acquisition_date || "";

    if (layer.key === "s2_anchor") {
      return {
        title: `Antes · ${year || "2019"} (${gsd || "10 m"})`,
        sub: `Sentinel-2 · ${datePart}`,
      };
    }
    if (layer.key === "cbers4a_2m") {
      return {
        title: `${side === "left" ? "Óptico" : "Depois"} · ${year || "2026"} (2 m)`,
        sub: `CBERS-4A WPM L4 · ${datePart}`,
      };
    }
    if (layer.key === "sentinel1_sar") {
      return {
        title: `Radar · ${year || "2026"} (sob nuvem)`,
        sub: `Sentinel-1 RTC SAR · ${datePart}`,
      };
    }
    if (layer.key === "s2_recent") {
      return {
        title: `Recente · ${year || "2026"} (${gsd || "10 m"})`,
        sub: `Sentinel-2 · ${datePart}`,
      };
    }
    if (layer.key === "dndvi") {
      return {
        title: "Mapa de mudança (ΔNDVI)",
        sub: `Triagem espectral · ${datePart}`,
      };
    }
    return {
      title: layer.label || "Imagem de satélite",
      sub: datePart,
    };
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
   * 3-Tab Navigation
   * ------------------------------------------------------------------------ */
  function initTabs() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        switchTab(btn.dataset.tab);
      });
    });

    $("btn-goto-review").addEventListener("click", () => {
      switchTab("review");
    });

    $("btn-goto-biomes").addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      switchTab("quality");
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
      review: "panel-review",
      quality: "panel-quality",
    };
    Object.entries(panelMap).forEach(([key, panelId]) => {
      const panel = $(panelId);
      const isActive = key === tabName;
      panel.hidden = !isActive;
      panel.classList.toggle("is-active", isActive);
    });

    window.scrollTo({ top: 0, behavior: "instant" });

    if (tabName === "review") {
      refreshHitlLog();
    }
    if (tabName === "quality" && state.activePilotDetail) {
      renderQualityDossier(state.activePilotDetail);
    }
  }

  /* ------------------------------------------------------------------------
   * Step 1: Pilot Loading & Switcher (Desktop 1-Row Pills + Mobile Select)
   * ------------------------------------------------------------------------ */
  async function loadPilots() {
    const data = await fetchJson("/api/v1/pilots");
    state.pilots = data.pilots || [];
    state.benchmark = data.benchmark_6_biomas || null;
    state.cloudySar = data.cloudy_sar_validation || null;
    $("post-nicfi-caption").textContent =
      "Sem depender de programas comerciais encerrados: quatro camadas abertas de triagem, evidência em 2 m, radar sob nuvem e integração opcional.";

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
        const isActive = p.pilot_id === state.activePilotId;
        const isSar = Boolean(p.summary_badges?.sar_fallback_triggered);
        return `
          <button
            type="button"
            class="pilot-pill ${isActive ? "is-active" : ""}"
            data-pilot-id="${esc(p.pilot_id)}"
            aria-pressed="${isActive ? "true" : "false"}"
          >
            ${isSar ? '<span class="pilot-pill-dot" aria-hidden="true"></span>' : ""}
            <span>${esc(pilotPillLabel(p))}</span>
          </button>
        `;
      })
      .join("");

    container.querySelectorAll(".pilot-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectPilot(btn.dataset.pilotId);
      });
    });

    const mobileSel = $("pilot-select-mobile");
    mobileSel.innerHTML = state.pilots
      .map((p) => `<option value="${esc(p.pilot_id)}">${esc(pilotMobileOptionLabel(p))}</option>`)
      .join("");
    if (state.activePilotId) {
      mobileSel.value = state.activePilotId;
    }
  }

  async function selectPilot(pilotId, options = {}) {
    state.activePilotId = pilotId;
    renderPilotSwitcher();

    const detail = await fetchJson(`/api/v1/pilots/${encodeURIComponent(pilotId)}`);
    state.activePilotDetail = detail;

    const availableKeys = detail.layers.map((l) => l.key);
    if (options.mode === "radar" && availableKeys.includes("sentinel1_sar")) {
      state.leftLayerKey = availableKeys.includes("cbers4a_2m") ? "cbers4a_2m" : availableKeys[0];
      state.rightLayerKey = "sentinel1_sar";
    } else {
      state.leftLayerKey = availableKeys.includes("s2_anchor") ? "s2_anchor" : availableKeys[0];
      state.rightLayerKey = availableKeys.includes("cbers4a_2m")
        ? "cbers4a_2m"
        : availableKeys[availableKeys.length - 1];
    }

    const analystInput = $("hitl-analyst-id");
    if (analystInput && (!analystInput.value || analystInput.value.startsWith("OEMA-"))) {
      analystInput.value = `OEMA-${detail.property.uf}-LUANA-1042`;
    }

    renderComparator(detail);
    renderSummaryPanel(detail);
    renderTechnicalDetails(detail);
    renderBenchmarkSection();
    renderHitlPolygons(detail);
    if (state.activeTab === "quality") {
      renderQualityDossier(detail);
    }
    await refreshHitlLog();
  }

  /* ------------------------------------------------------------------------
   * Step 2: Interactive 2m Split-Curtain Comparator & Vector Overlays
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

    const ratio = detail.vector_overlays?.aspect_ratio || 1.78;
    $("compare-frame").style.aspectRatio = `${ratio} / 1`;

    updateModeButtons(detail);
    renderAdvancedPresets(detail);
    updateComparatorImages(detail);
    renderVectorOverlays(detail);
    applySplitPosition(state.splitPct);
  }

  function updateModeButtons(detail) {
    const keys = new Set((detail?.layers || []).map((l) => l.key));
    const hasSar = keys.has("sentinel1_sar");
    const optBtn = $("btn-mode-optical");
    const radarBtn = $("btn-mode-radar");

    const isOpticalMode = state.leftLayerKey === "s2_anchor" && state.rightLayerKey === "cbers4a_2m";
    const isRadarMode = hasSar && state.rightLayerKey === "sentinel1_sar";

    optBtn.classList.toggle("is-active", isOpticalMode);
    optBtn.setAttribute("aria-pressed", isOpticalMode ? "true" : "false");

    if (hasSar) {
      radarBtn.textContent = "Radar sob nuvem";
      radarBtn.classList.remove("is-radar-cta");
      radarBtn.classList.toggle("is-active", isRadarMode);
      radarBtn.setAttribute("aria-pressed", isRadarMode ? "true" : "false");
    } else {
      radarBtn.innerHTML =
        '<span class="label-full">Ver exemplo com radar (Amazônia · PA)</span><span class="label-short">Radar (Amazônia · PA)</span>';
      radarBtn.classList.remove("is-active");
      radarBtn.classList.add("is-radar-cta");
      radarBtn.setAttribute("aria-pressed", "false");
    }
  }

  function renderAdvancedPresets(detail) {
    const keys = new Set(detail.layers.map((l) => l.key));
    const presets = [
      { label: "Antes 2019 × Óptico 2 m", left: "s2_anchor", right: "cbers4a_2m" },
      { label: "Sentinel-2 2026 × Óptico 2 m", left: "s2_recent", right: "cbers4a_2m" },
      { label: "Mapa ΔNDVI × Óptico 2 m", left: "dndvi", right: "cbers4a_2m" },
    ];
    if (keys.has("sentinel1_sar")) {
      presets.push({ label: "Óptico 2 m × Radar SAR", left: "cbers4a_2m", right: "sentinel1_sar" });
      presets.push({ label: "Antes 2019 × Radar SAR", left: "s2_anchor", right: "sentinel1_sar" });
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
        updateModeButtons(state.activePilotDetail);
        updateComparatorImages(state.activePilotDetail);
        renderAdvancedPresets(state.activePilotDetail);
      });
    });
  }

  function updateComparatorImages(detail) {
    if (!detail) return;
    const findLayer = (k) => detail.layers.find((l) => l.key === k) || detail.layers[0];
    const left = findLayer(state.leftLayerKey);
    const right = findLayer(state.rightLayerKey);

    $("img-left").src = left.url;
    $("img-left").alt = `${left.label} — ${fmtCity(detail.property.municipio)}/${detail.property.uf}`;
    $("img-right").src = right.url;
    $("img-right").alt = `${right.label} — ${fmtCity(detail.property.municipio)}/${detail.property.uf}`;

    const leftStamp = humanStampCopy(left, "left");
    const rightStamp = humanStampCopy(right, "right");

    $("stamp-left").innerHTML = `
      <strong>${esc(leftStamp.title)}</strong>
      <span>${esc(leftStamp.sub)}</span>
    `;
    $("stamp-right").innerHTML = `
      <strong>${esc(rightStamp.title)}</strong>
      <span>${esc(rightStamp.sub)}</span>
    `;

    $("advanced-scenes-hint").textContent = `${left.acquisition_date || ""} × ${right.acquisition_date || ""}`;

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
          `<path class="vec-car" d="${esc(item.d)}" data-label="Limite do imóvel (base 2008 preservada · ${fmtNum(item.area_ha, 1)} ha)" />`
        );
      }
    }
    if (state.overlays.prodes) {
      for (const item of vec.prodes || []) {
        parts.push(
          `<path class="vec-prodes" d="${esc(item.d)}" data-label="Alerta oficial PRODES ${item.prodes_year || ""}" />`
        );
      }
    }
    if (state.overlays.delta_v1) {
      for (const item of vec.delta_v1 || []) {
        const shortId = String(item.id || "").split("_").slice(-1)[0];
        parts.push(
          `<path class="vec-delta" d="${esc(item.d)}" data-label="Área alterada ${esc(shortId)} · ${fmtNum(item.area_ha, 1)} ha" />`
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
    $("pilot-select-mobile").addEventListener("change", (e) => {
      if (e.target.value && e.target.value !== state.activePilotId) {
        selectPilot(e.target.value);
      }
    });

    $("btn-mode-optical").addEventListener("click", () => {
      const detail = state.activePilotDetail;
      if (!detail) return;
      const keys = new Set(detail.layers.map((l) => l.key));
      state.leftLayerKey = keys.has("s2_anchor") ? "s2_anchor" : detail.layers[0].key;
      state.rightLayerKey = keys.has("cbers4a_2m") ? "cbers4a_2m" : detail.layers[detail.layers.length - 1].key;
      $("select-left-layer").value = state.leftLayerKey;
      $("select-right-layer").value = state.rightLayerKey;
      updateModeButtons(detail);
      updateComparatorImages(detail);
      renderAdvancedPresets(detail);
    });

    $("btn-mode-radar").addEventListener("click", () => {
      const detail = state.activePilotDetail;
      if (!detail) return;
      const keys = new Set(detail.layers.map((l) => l.key));
      if (keys.has("sentinel1_sar")) {
        state.leftLayerKey = keys.has("cbers4a_2m") ? "cbers4a_2m" : detail.layers[0].key;
        state.rightLayerKey = "sentinel1_sar";
        $("select-left-layer").value = state.leftLayerKey;
        $("select-right-layer").value = state.rightLayerKey;
        updateModeButtons(detail);
        updateComparatorImages(detail);
        renderAdvancedPresets(detail);
      } else {
        // Automatically switch to the Amazon/PA radar pilot in Radar mode
        const sarPilot = state.pilots.find((p) => p.summary_badges?.sar_fallback_triggered);
        const targetId = sarPilot ? sarPilot.pilot_id : "amazonia_pa_moju";
        selectPilot(targetId, { mode: "radar" });
      }
    });

    $("select-left-layer").addEventListener("change", (e) => {
      state.leftLayerKey = e.target.value;
      updateModeButtons(state.activePilotDetail);
      updateComparatorImages(state.activePilotDetail);
      renderAdvancedPresets(state.activePilotDetail);
    });

    $("select-right-layer").addEventListener("change", (e) => {
      state.rightLayerKey = e.target.value;
      updateModeButtons(state.activePilotDetail);
      updateComparatorImages(state.activePilotDetail);
      renderAdvancedPresets(state.activePilotDetail);
    });

    $("btn-swap-layers").addEventListener("click", () => {
      const tmp = state.leftLayerKey;
      state.leftLayerKey = state.rightLayerKey;
      state.rightLayerKey = tmp;
      $("select-left-layer").value = state.leftLayerKey;
      $("select-right-layer").value = state.rightLayerKey;
      updateModeButtons(state.activePilotDetail);
      updateComparatorImages(state.activePilotDetail);
      renderAdvancedPresets(state.activePilotDetail);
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

    $("btn-copy-car").addEventListener("click", async () => {
      const code = state.activePilotDetail?.property?.cod_imovel;
      if (!code) return;
      const btn = $("btn-copy-car");
      try {
        await navigator.clipboard.writeText(code);
        btn.textContent = "Copiado!";
      } catch {
        btn.textContent = "CAR pronto";
      }
      setTimeout(() => {
        btn.textContent = "Copiar";
      }, 1800);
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
   * Step 3: Clean Human Change Summary & Collapsed Technical Details
   * ------------------------------------------------------------------------ */
  function renderSummaryPanel(detail) {
    const prop = detail.property;
    const spec = detail.spectral_delta;
    const coreg = detail.coregistration;
    const statusBadge = humanQualityStatus(detail);

    $("summary-location").textContent = `${fmtCity(prop.municipio)} · ${prop.uf}`;
    $("summary-biome-chip").textContent = `${shortBiomeName(prop.bioma)} · ${fmtNum(prop.area_ha, 0)} ha`;

    const carEl = $("summary-car-code");
    carEl.textContent = truncateCar(prop.cod_imovel);
    carEl.title = prop.cod_imovel;

    $("cta-open-dossier").href = detail.dossier_url;
    $("cta-download-gpkg").href = detail.gpkg_url;
    $("cta-download-gpkg").download = detail.gpkg_filename;

    $("summary-metrics").innerHTML = `
      <div class="metric-row">
        <div class="metric-row-top">
          <span class="metric-label">Mudança detectada</span>
          <span class="metric-value is-alert">${fmtNum(spec.changed_area_ha, 1)} ha</span>
        </div>
        <span class="metric-sub">Ref. PRODES: ${fmtNum(prop.prodes_2019_area_ha, 1)} ha · ${spec.changed_polygon_count} área(s)</span>
      </div>

      <div class="metric-row">
        <div class="metric-row-top">
          <span class="metric-label">Precisão do alinhamento</span>
          <span class="metric-value is-forest">${fmtNum(coreg.rmse_radial_m, 2)} m</span>
        </div>
        <span class="metric-sub">rel. Sentinel-2 · ${esc(humanPecShort(coreg.pec_pcd_10k))}</span>
      </div>

      <div class="metric-row">
        <div class="metric-row-top">
          <span class="metric-label">Situação</span>
          <span class="chip ${statusBadge.cls}">${esc(statusBadge.text)}</span>
        </div>
        <span class="metric-sub">Selo ISO 19157: ${fmtNum(detail.iso19157.quality_score, 0)}/100 · ${detail.iso19157.invalid_geometry_count} erros geométricos</span>
      </div>

      <div class="metric-row">
        <div class="metric-row-top">
          <span class="metric-label">Base original de 2008</span>
          <span class="metric-value is-forest">Preservada (intacta)</span>
        </div>
        <span class="metric-sub">Atualização incremental com trilha auditável</span>
      </div>
    `;
  }

  function renderTechnicalDetails(detail) {
    const iso = detail.iso19157;
    const coreg = detail.coregistration;
    const spec = detail.spectral_delta;
    const dp = detail.deltapack;
    const prop = detail.property;
    const bbox = prop.bbox_wgs84 || [];
    const bboxStr =
      bbox.length === 4
        ? `${bbox[0].toFixed(4)}, ${bbox[1].toFixed(4)} → ${bbox[2].toFixed(4)}, ${bbox[3].toFixed(4)}`
        : "—";

    $("card-iso19157").innerHTML = `
      <div class="card-head">
        <div>
          <h3 class="card-title">ISO 19157:2013</h3>
          <p class="card-sub">Qualidade topológica e área equivalente EPSG:6933</p>
        </div>
        <span class="chip chip-forest mono">${fmtNum(iso.quality_score, 0)}/100</span>
      </div>
      <div class="kv-grid">
        <div class="kv-item">
          <span class="kv-label">Geometrias inválidas</span>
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
          <span class="kv-label">Pixels ópticos válidos</span>
          <span class="kv-val">${fmtNum(iso.optical_valid_pixel_pct, 1)}%</span>
        </div>
      </div>
      <div class="hash-box">
        <strong>WGS84:</strong> <code>${esc(bboxStr)}</code>
      </div>
    `;

    $("card-coreg").innerHTML = `
      <div class="card-head">
        <div>
          <h3 class="card-title">Alinhamento &amp; PEC-PCD Relativo</h3>
          <p class="card-sub">Referência Sentinel-2 L2A (ET-CQDG absoluto exige GNSS/IBGE)</p>
        </div>
        <span class="chip chip-neutral mono">${coreg.tie_points_valid}/${coreg.tie_points_total} pts</span>
      </div>
      <div class="kv-grid">
        <div class="kv-item">
          <span class="kv-label">Deslocamento ΔX / ΔY</span>
          <span class="kv-val">${coreg.shift_x_m >= 0 ? "+" : ""}${fmtNum(coreg.shift_x_m, 2)} / ${coreg.shift_y_m >= 0 ? "+" : ""}${fmtNum(coreg.shift_y_m, 2)} m</span>
        </div>
        <div class="kv-item">
          <span class="kv-label">RMSE / CE90 rel.</span>
          <span class="kv-val is-forest">${fmtNum(coreg.rmse_radial_m, 2)} / ${fmtNum(coreg.ce90_m, 2)} m</span>
        </div>
      </div>
      <div class="pec-scale-row">
        <span class="chip chip-neutral mono">1:10k · ${esc(humanPecShort(coreg.pec_pcd_10k).replace(" 1:10k", ""))}</span>
        <span class="chip chip-forest mono">1:25k · ${esc(humanPecShort(coreg.pec_pcd_25k).replace(" 1:25k", ""))}</span>
        <span class="chip chip-forest mono">1:50k · ${esc(humanPecShort(coreg.pec_pcd_50k).replace(" 1:50k", ""))}</span>
      </div>
    `;

    const cm = detail.confusion_matrix_prodes;
    const fourthCell = detail.stac_scenes.sar_fallback_triggered
      ? `<div class="kv-item">
           <span class="kv-label">Radar SAR (VV / VH)</span>
           <span class="kv-val">${fmtNum(spec.sar_mean_vv_db, 2)} / ${fmtNum(spec.sar_mean_vh_db, 2)} dB</span>
         </div>`
      : cm
      ? `<div class="kv-item">
           <span class="kv-label">Aderência PRODES (F1 / IoU)</span>
           <span class="kv-val is-forest">${fmtNum(cm.f1 * 100, 1)}% / ${fmtNum(cm.iou * 100, 1)}%</span>
         </div>`
      : `<div class="kv-item">
           <span class="kv-label">Aderência PRODES</span>
           <span class="kv-val is-forest">${fmtNum(detail.summary_badges.prodes_adherence_pct, 1)}%</span>
         </div>`;

    $("card-topology").innerHTML = `
      <div class="card-head">
        <div>
          <h3 class="card-title">Integridade v0 → v1 &amp; SHA-256</h3>
          <p class="card-sub">Base 2008 congelada com assinatura criptográfica</p>
        </div>
        <span class="chip chip-neutral mono">${fmtNum(prop.m_fiscal, 1)} MF</span>
      </div>
      <div class="kv-grid">
        <div class="kv-item">
          <span class="kv-label">ΔNDVI / ΔNBR Médio</span>
          <span class="kv-val">${fmtNum(spec.mean_dndvi, 3)} / ${fmtNum(spec.mean_dnbr, 3)}</span>
        </div>
        ${fourthCell}
      </div>
      <div class="hash-box">
        <strong>v0:</strong> <code>${esc(dp.v0_sha256.slice(0, 24))}…</code><br />
        <strong>v1 .gpkg:</strong> <code>${esc(dp.gpkg_sha256.slice(0, 24))}…</code>
      </div>
    `;
  }

  /* ------------------------------------------------------------------------
   * Tab 2: Revisão & Parecer (Human HITL Queue & Audit Log)
   * ------------------------------------------------------------------------ */
  function renderHitlPolygons(detail) {
    const polys = detail.delta_polygons || [];
    $("hitl-area-count").textContent = `${polys.length} área(s)`;

    if (!state.selectedDeltaId || !polys.some((p) => p.delta_id === state.selectedDeltaId)) {
      state.selectedDeltaId = polys.length > 0 ? polys[0].delta_id : `${detail.property.cod_imovel}_D001`;
    }

    const selectEl = $("hitl-delta-id");
    selectEl.innerHTML = polys
      .map((p) => {
        const shortId = p.delta_id.split("_").slice(-1)[0];
        return `<option value="${esc(p.delta_id)}">${esc(shortId)} · ${fmtNum(p.area_ha, 2)} ha</option>`;
      })
      .join("");
    selectEl.value = state.selectedDeltaId;

    const tbody = $("hitl-polygons-tbody");
    tbody.innerHTML = polys
      .map((p) => {
        const selected = p.delta_id === state.selectedDeltaId;
        const shortId = p.delta_id.split("_").slice(-1)[0];
        const statusInfo = humanHitlStatus(p.hitl_status);
        const rmseText = p.vhr_coreg_rmse_m !== null ? `${fmtNum(p.vhr_coreg_rmse_m, 2)} m` : "—";
        const pecShort = humanPecShort(p.vhr_pec_pcd_class);
        return `
          <tr class="is-selectable ${selected ? "is-selected" : ""}" data-delta-id="${esc(p.delta_id)}">
            <td data-label="Área"><strong class="mono">${esc(shortId)}</strong></td>
            <td data-label="Tamanho" class="mono">${fmtNum(p.area_ha, 2)} ha</td>
            <td data-label="Mudança (ΔNDVI)" class="mono">${fmtNum(p.spectral_dndvi_mean, 3)}</td>
            <td data-label="Alinhamento" class="mono">${esc(rmseText)} · ${esc(pecShort)}</td>
            <td data-label="Situação"><span class="chip ${statusInfo.cls}">${esc(statusInfo.text)}</span></td>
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
      ? `Cadeia íntegra · ${data.total_entries} reg.`
      : "Falha de integridade";
    badge.className = `chip ${state.hitlChainValid ? "chip-forest" : "chip-alert"}`;

    $("chain-count-label").textContent = `${data.filtered_count} de ${data.total_entries} registro(s)`;

    const list = $("audit-chain-list");
    if (state.hitlEntries.length === 0) {
      list.innerHTML = `
        <li class="empty-state">
          Nenhum parecer registrado nesta sessão ainda.<br />
          Escolha uma área ao lado e clique em <strong>Confirmar mudança</strong>,
          <strong>Rejeitar · Pedir nova imagem</strong> ou <strong>Vincular protocolo SEI</strong>.
        </li>
      `;
      return;
    }

    const reversed = [...state.hitlEntries].reverse();
    list.innerHTML = reversed
      .map((entry, idx) => {
        const isReject = entry.decision.includes("REJEIT");
        const isProto = entry.decision.includes("PROTOCOLO");
        const itemCls = isReject ? "is-reject" : isProto ? "is-proto" : "";
        const chipCls = isReject ? "chip-alert" : isProto ? "chip-amber" : "chip-forest";
        const seqNum = state.hitlEntries.length - idx;
        const shortDelta = String(entry.delta_id || "").split("_").slice(-1)[0];
        return `
          <li class="audit-item ${itemCls}">
            <div class="audit-item-top">
              <span class="chip ${chipCls}">#${seqNum} · ${esc(humanDecisionLabel(entry.decision))}</span>
              <span class="mono muted-sm">${esc(entry.timestamp_utc.replace("T", " ").slice(0, 19))} UTC</span>
            </div>
            <div>
              <strong>${esc(entry.analyst_id)}</strong> · Área <code class="mono">${esc(shortDelta)}</code>
              ${entry.oema_protocol ? `<br />Protocolo SEI: <code>${esc(entry.oema_protocol)}</code>` : ""}
              ${entry.technical_note ? `<br /><em>${esc(entry.technical_note)}</em>` : ""}
            </div>
            <details class="audit-hash-details">
              <summary>Ver assinatura SHA-256</summary>
              <div class="audit-hashes">
                <span>ID completo: ${esc(entry.delta_id)}</span>
                <span>Anterior: ${esc(entry.prev_entry_sha256)}</span>
                <span>Atual: ${esc(entry.entry_sha256)}</span>
              </div>
            </details>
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
      feedback.textContent = "Informe o identificador ou matrícula do analista responsável antes de registrar.";
      feedback.className = "form-feedback is-error";
      feedback.hidden = false;
      $("hitl-analyst-id").focus();
      return;
    }

    if (decision === "ANEXAR_PROTOCOLO_ESTADUAL" && !protocol) {
      feedback.textContent = "Informe o número do protocolo estadual ou processo SEI para vincular.";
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
        Parecer <strong>${esc(humanDecisionLabel(res.entry.decision))}</strong> salvo com sucesso na trilha auditável
        (${res.total_entries} registro(s) íntegros).
      `;
      feedback.className = "form-feedback";
      feedback.hidden = false;
      $("hitl-note").value = "";
      await refreshHitlLog();
    } catch (err) {
      feedback.textContent = `Não foi possível registrar o parecer: ${err.message}`;
      feedback.className = "form-feedback is-error";
      feedback.hidden = false;
    }
  }

  /* ------------------------------------------------------------------------
   * Tab 3: Qualidade & Integração (Benchmark + Cascade + Dossier + BYO-Key)
   * ------------------------------------------------------------------------ */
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
    $("bench-n-biomes").textContent = `${bench.n_biomes} biomas · ${bench.equal_area_crs}`;
    $("bench-mean-rmse").textContent = `Alinhamento médio ${fmtNum(agg.mean_coreg_rmse_radial_m, 2)} m`;

    const tbody = $("benchmark-tbody");
    tbody.innerHTML = (bench.per_biome || [])
      .map((r) => {
        const active = r.slug === state.activePilotId;
        const isoChip = String(r.iso19157_seal || "").includes("SAR") ? "chip-amber" : "chip-forest";
        const shortPec = humanPecShort(r.best_achieved_pec_relative || "—");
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
        if (tr.dataset.benchSlug) {
          selectPilot(tr.dataset.benchSlug);
          switchTab("comparator");
        }
      });
    });

    $("benchmark-tfoot").innerHTML = `
      <tr>
        <td><strong>Total 6 Biomas</strong><br /><span class="muted-sm">Micro (por área) · Macro (média)</span></td>
        <td class="mono">${fmtNum(agg.prodes_ha, 1)} / ${fmtNum(agg.delta_v1_ha, 1)}</td>
        <td class="mono">${fmtNum(agg.micro_precision * 100, 1)}% / ${fmtNum(agg.micro_recall * 100, 1)}%</td>
        <td class="mono"><strong>${fmtNum(agg.micro_f1 * 100, 1)}%</strong> / ${fmtNum(agg.micro_iou * 100, 1)}%<br /><span class="muted-sm">Macro F1 ${fmtNum(agg.macro_f1 * 100, 1)}%</span></td>
        <td class="mono">Média ${fmtNum(agg.mean_coreg_rmse_radial_m, 2)} m (rel. S2)</td>
        <td><span class="chip chip-forest mono">6/6 · 100</span></td>
      </tr>
    `;

    $("benchmark-notes").innerHTML = `
      <strong>Nota técnica:</strong>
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
          <h3 class="sar-assay-title">Ensaio Amazônia sob nuvem (&gt;70%)</h3>
          <p class="sar-assay-sub">${esc(fmtCity(sar.property?.municipio))}/${esc(sar.property?.uf)} · Radar Sentinel-1 órbita #${esc(scenes.relative_orbit)}</p>
        </div>
        <span class="chip chip-amber">${esc(humanOpticalStatus(opt.optical_status_triggered))}</span>
      </div>

      <div class="kv-grid">
        <div class="kv-item">
          <span class="kv-label">Nuvem na cena / local</span>
          <span class="kv-val is-alert">${fmtNum(opt.scene_cloud_cover_pct, 1)}% / ${fmtNum(opt.local_scl_cloud_pct, 0)}%</span>
        </div>
        <div class="kv-item">
          <span class="kv-label">Polígonos fabricados</span>
          <span class="kv-val is-forest">${opt.fabricated_optical_polygons ?? 0} (bloqueado)</span>
        </div>
      </div>

      <div class="sar-delta-list">
        <div class="sar-delta-row">
          <span><strong>Radar Δγ0 VH</strong> (PRODES vs. fora)</span>
          <span class="mono"><strong>${fmtNum(met.vh_inside_prodes?.delta_gamma0_mean_db, 2)} dB</strong> vs ${fmtNum(met.vh_outside_prodes?.delta_gamma0_mean_db, 2)} dB</span>
        </div>
        <div class="sar-delta-row">
          <span><strong>Radar Δγ0 VV</strong> (PRODES vs. fora)</span>
          <span class="mono"><strong>${fmtNum(met.vv_inside_prodes?.delta_gamma0_mean_db, 2)} dB</strong> vs ${fmtNum(met.vv_outside_prodes?.delta_gamma0_mean_db, 2)} dB</span>
        </div>
        <div class="sar-delta-row">
          <span>Queda estrutural (≤ ${fmtNum(met.sar_drop_threshold_db, 1)} dB)</span>
          <span class="mono">${fmtNum(met.sar_structural_drop_total_ha, 1)} ha (${fmtNum(met.sar_structural_drop_inside_prodes_ha, 1)} ha PRODES)</span>
        </div>
      </div>

      <p class="sar-assay-foot mono">
        Óptico bloqueado: ${esc(opt.acquisition_date)} · Radar: ${esc(scenes.pre_cutoff?.acquisition_date)} → ${esc(scenes.recent_2026?.acquisition_date)}
      </p>
    `;
  }

  function renderQualityDossier(detail) {
    const prop = detail.property;
    const sc = detail.stac_scenes;

    $("dossier-heading").textContent = `Prévia do Relatório 2 m · ${fmtCity(prop.municipio)}/${prop.uf}`;
    $("dossier-subheading").textContent = `${shortBiomeName(prop.bioma)} · ${fmtNum(prop.area_ha, 1)} ha · ${humanQualityStatus(detail).text}`;
    $("link-open-dossier").href = detail.dossier_url;
    $("link-download-gpkg").href = detail.gpkg_url;
    $("link-download-gpkg").download = detail.gpkg_filename;
    $("dossier-sha-label").textContent = `SHA-256 do relatório: ${detail.artifacts.dossier_sha256.slice(0, 24)}…`;
    $("gpkg-meta-label").textContent = `${detail.gpkg_filename} · ${fmtBytes(detail.gpkg_size_bytes)}`;

    const iframe = $("dossier-iframe");
    if (iframe.getAttribute("src") !== detail.dossier_url) {
      iframe.setAttribute("src", detail.dossier_url);
    }

    const tiers = [
      {
        tier: "Passo 1 · Triagem contínua",
        name: "Sentinel-2 (10 m)",
        active: true,
        desc: `Compara a imagem pré-corte (${sc.s2_anchor?.acquisition_date || "—"}) com a mais recente (${sc.s2_recent?.acquisition_date || "—"}) para localizar só o que mudou.`,
      },
      {
        tier: "Passo 2 · Evidência em 2 metros",
        name: "CBERS-4A WPM L4 (2 m)",
        active: Boolean(sc.cbers4a_l4_fused),
        desc: `Imagem aberta do INPE realinhada automaticamente (${fmtNum(detail.coregistration.rmse_radial_m, 2)} m rel. S2) para conferência visual nítida.`,
      },
      {
        tier: "Passo 3 · Radar sob nuvens",
        name: "Sentinel-1 SAR",
        active: Boolean(sc.sentinel1_sar),
        desc: sc.sentinel1_sar
          ? `Ativo neste imóvel amazônico (VV ${fmtNum(detail.spectral_delta.sar_mean_vv_db, 2)} dB) para validar mudanças mesmo sob nuvem persistente.`
          : "Acionado automaticamente quando há nuvem persistente; neste imóvel o céu estava limpo.",
      },
      {
        tier: "Passo 4 · Fontes extras (opcional)",
        name: "Conector BYO-Key",
        active: true,
        desc: "Permite plugar imagens próprias (Planet, Brasil M.A.I.S. ou ortofotos estaduais) via chave de ambiente sem alterar o sistema.",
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
   * Block C (Collapsed): BYO-Key & Cutoff Date Configuration
   * ------------------------------------------------------------------------ */
  async function loadByoConfig(cutoffDate = "2019-07-31", jurisdiction = "BR-SICAR") {
    const qs = `?cutoff_date=${encodeURIComponent(cutoffDate)}&jurisdiction_code=${encodeURIComponent(jurisdiction)}`;
    const data = await fetchJson(`/api/v1/config/byo-key${qs}`);
    state.byoConfig = data;

    $("byo-active-query").textContent = qs;
    $("runtime-config-json").textContent = JSON.stringify(data.runtime_config, null, 2);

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

    const c = data.dpg_compliance;
    const checks = [
      ["Licença GPL-3.0-or-later", c.license === "GPL-3.0-or-later"],
      ["Bem Público Digital (UN DPGA)", c.un_dpga_aligned],
      ["Sem Google Earth Engine", c.zero_google_earth_engine],
      ["Sem pixels sintéticos (SEN2SR)", c.zero_synthetic_pixels],
      ["Sem bases não-comerciais (FABDEM)", c.zero_fabdem],
      ["Sem decisão jurídica por OCR", c.zero_ocr_legal_decisions],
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

    renderByoProviders(data);
  }

  function renderByoProviders(data) {
    const templates = data.provider_templates || [];
    const tabs = $("provider-tabs");
    const labels = {
      planet_tfo: "Planet TFO (TMS · 3 m)",
      brasil_mais_sccon: "Brasil M.A.I.S. / SCCON (STAC · 3 m)",
      ortofoto_estadual_oema: "Ortofoto Estadual (COG · 0,5 m)",
      regional_stac_id_rdc: "STAC Regional (Indonésia / RDC / Colômbia)",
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
