# OpenDelta-VHR

[![License: GPL-3.0-or-later](https://img.shields.io/badge/License-GPL--3.0--or--later-166534.svg)](LICENSE)
[![InovaCAR: Desafio 2](https://img.shields.io/badge/InovaCAR_Enap_299%2F2026-Desafio_2-111613.svg)](submissao/respostas_inscricao.md)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-1E40AF.svg)](pyproject.toml)
[![Tests: 21 passing](https://img.shields.io/badge/pytest-21_passing-166534.svg)](tests/)
[![UN DPGA Aligned](https://img.shields.io/badge/UN_DPGA-9_Indicadores-0F766E.svg)](submissao/fontes_e_checklist.md)

**Motor aberto, soberano pós-NICFI e auditável para atualização incremental de bases de referência geoespaciais do CAR em 2 metros (`CBERS-4A WPM L4` + `Sentinel-2 L2A` + `Sentinel-1 RTC SAR` + `PyQGIS HITL`).**

- **Programa:** InovaCAR — Edital Enap nº 299/2026 · **Desafio 2** (*Agilizando a atualização das bases de referência geoespaciais do CAR* · 2ª inscrição independente nos termos da **Cláusula 4.4**, 100% separada em desafio, arquitetura, motor, repositório e entregáveis)
- **Licença & Bem Público Digital:** [`GPL-3.0-or-later`](LICENSE) *(alinhado à **Cláusula 12 · §§12.1 e 12.5**, ao Briefing Oficial, a `Rural-Environmental-Registry/geo-dataset-readiness` e aos 9 indicadores **UN DPGA**)*
- **Repositório Público Oficial:** [https://github.com/urielcontardi/opendelta-vhr](https://github.com/urielcontardi/opendelta-vhr)
- **Zero Lock-In & Rigor Científico:** proibido Google Earth Engine / AlphaEarth, proibido `SEN2SR` (pixels sintéticos em evidência PEC-PCD), proibido `FABDEM` (`CC BY-NC-SA`), proibido `OmniCloudMask V1` (`CC BY-NC`) e zero decisão jurídica automatizada por OCR.

---

## 1. Posicionamento Soberano Pós-NICFI

O programa gratuito **NICFI / PlanetScope** foi encerrado em **janeiro de 2025** e a licitação da nova fase foi cancelada pela Noruega em **setembro de 2025**. Em vez de depender de uma fonte extinta ou de caixas-pretas proprietárias, o `OpenDelta-VHR` opera uma **cascata multissensor honesta em 4 camadas**:

| Camada | Sensor / Fonte Aberta | Papel na Cascata | Limite Físico Declarado |
| :--- | :--- | :--- | :--- |
| **1. Âncora & Triagem Contínua** | **`Sentinel-2 L2A (10 m)`** *(Element84 Earth Search STAC / INPE BDC)* | Âncora pré-corte (`31/07/2019` CMN 5.303, `31/12/2020` EUDR ou `cutoff_date` customizável) + triagem espectral *Change-First* (`ΔNDVI` / `ΔNBR` + máscara `SCL`). | Resolução espacial 10 m; sujeita a nuvens tropicais. |
| **2. Refinamento VHR Real (2 m)** | **`CBERS-4A WPM L4 (2 m)`** *(INPE BDC STAC `CB4A-WPM-L4-DN-1` / `CB4A-WPM-PCA-FUSED-1`, CC-BY)* | Evidência cartográfica de alta resolução **real** pós-2020 com **validação estrita de nível `L4` ortorretificado** (rejeita `L2`/`L2B`) e **corregistro sub-pixel físico** por correlação de fase FFT multi-tile (princípio AROSICS). | Lançado em `20/12/2019` (não cobre 2008 nem jul/2019) e revisita nominal de 31 dias. |
| **3. Fallback de Nuvens Persistentes** | **`Sentinel-1 RTC SAR`** *(INPE BDC STAC `sentinel-1-rtc-1` — `Gamma0_VV` / `Gamma0_VH`)* | Cobertura ativa banda-C independente de nuvens na Amazônia Legal. Sob cobertura óptica bloqueada, marca transparentemente `"pendente_janela_optica_vhr"` (nunca inventa geometria sob nuvem). | Banda-C não modela micro-hidrografia sob dossel fechado. |
| **4. Conector `BYO-Key` Agnóstico** | **STAC / COG / TMS** *(Planet TFO, Brasil MAIS, SCCON, ortofotos estaduais)* | Interface plugável via variável de ambiente (`BYOKeyProviderConfig`) para OEMAs/cooperativas plugarem licenças próprias sem *vendor lock-in* no núcleo `GPL-3.0`. | Credencial externa sob governança do contratante. |

---

## 2. Arquitetura & Imutabilidade da Base 2008 (`v0`)

1. **Base `v0` (2008) Imutável com SHA-256:** o `OpenDelta-VHR` **nunca** tenta reconstruir artificialmente julho/2008 com Landsat 30 m e **nunca** reescreve análises estaduais homologadas. A base de referência `v0` é congelada (`ref_base_version_id` + `v0_sha256`).
2. **Cirurgia Topológica Versionada (`v0 → v1`):** gera um **DeltaPack** (`.gpkg` + `.parquet` + manifesto SHA-256) contendo:
   - `base_ref_v0_immutable` (intacta),
   - `delta_polygons_v1` (apenas os polígonos alterados pós-`cutoff_date`),
   - `base_ref_v1_candidate` (`(v0 \ delta) ∪ delta`, sem sobreposições nem slivers, marcado `pendente_revisao_humana`).
3. **Validador ISO 19157:2013 + PEC-PCD (ET-CQDG):** audita completude, validade OGC, sobreposições, slivers, conservação de área em projeção equivalente global **`EPSG:6933`** (*WGS 84 / NSIDC EASE-Grid 2.0 Global*), domínio `SICAR AD` e **RMSE / CE90 / classe PEC-PCD relativa ao referencial `Sentinel-2 L2A`** (consistência multitemporal, sem jamais prometer Classe A 1:10.000 sem comprovação; a certificação cartográfica absoluta ET-CQDG 1:10.000 requer pontos de controle **GNSS/IBGE — RBMC** na etapa de homologação estadual pela OEMA). Compatível com o modelo conceitual de `Rural-Environmental-Registry/geo-dataset-readiness`.
4. **Dossiê Visual 2m + Plugin PyQGIS HITL (`opendelta_hitl`):** gera dossiê HTML autocontido com recortes reais de satélite lado a lado e entrega o DeltaPack + GeoTIFF 2m corregistrado para revisão humana no QGIS com trilha de auditoria encadeada por SHA-256 (`hitl_audit_log.jsonl`) e **zero decisão jurídica automatizada por OCR**.

---

## 3. Resultados Reais do Piloto em 2 Biomas Contrastantes (`pilot_outputs/`)

Executado ao vivo via `scripts/run_pilot_2m.py` sobre **2 imóveis CAR reais** com alertas **PRODES pós-31/07/2019**, consumindo recortes COG reais via STAC aberto (Element84 Earth Search + INPE Brazil Data Cube):

| Métrica Medida (Real) | Piloto 1 — **Cerrado (São Desidério / BA)** | Piloto 2 — **Amazônia Legal (Moju / PA)** |
| :--- | :--- | :--- |
| **Imóvel CAR** | `BA-2928901-5D6B5799F9B24475A042F72CC799EC03` | `PA-1504703-23D241AE20B94580974CF584DC9D2EA3` |
| **Área CAR / Módulos Fiscais** | `499,60 ha` (`7,69 MF` · CMN 5.267 + 5.303) | `350,02 ha` (`5,00 MF` · CMN 5.267 + 5.303) |
| **Alerta PRODES pós-31/07/2019** | `156,87 ha` (`31,37%`) | `159,33 ha` (`45,53%`) |
| **Âncora Sentinel-2 (`≤ 31/07/2019`)** | `S2A_23LMF_20190704_1_L2A` (`2019-07-04`) | `S2A_22MGC_20190720_0_L2A` (`2019-07-20`) |
| **Triagem Sentinel-2 Recente** | `S2B_23LMF_20260930_0_L2A` (`2026-09-30`, `0,0%` nuvem) | `S2C_22MGC_20261031_0_L2A` (`2026-10-31`, `2,59%` nuvem) |
| **VHR Real `CBERS-4A WPM L4 (2 m)`** | `CBERS4A_WPM_PCA_RGB321_20260903_204_129` (`L4-PCA-FUSED`) + `CBERS_4A_WPM_20261009_203_129_L4` | `CBERS4A_WPM_PCA_RGB321_20261031_211_116` (`L4-PCA-FUSED`) + `CBERS_4A_WPM_20261031_211_116_L4` |
| **Fallback `Sentinel-1 RTC SAR`** | Não necessário (céu limpo) | `S1D_IW_RTCH_1SDV_20260729_003886_007049_3923` (`VV=-7,42 dB`, `VH=-13,51 dB`) |
| **Corregistro Sub-Pixel (ΔX / ΔY)** | `-0,06 m` / `-1,41 m` (`8/9` tie-points · conf. `1,00`) | `+0,12 m` / `+9,24 m` (`9/9` tie-points · conf. `1,00`) |
| **RMSE Radial / CE90 / PEC-PCD Relativa (`S2 L2A`)** | **`2,99 m` / `4,53 m` · `Classe B (1:10.000)` · `Classe A (1:25.000)` *(relativa ao S2 L2A)*** | **`2,17 m` / `3,29 m` · `Classe B (1:10.000)` · `Classe A (1:25.000)` *(relativa ao S2 L2A)*** |
| **Delta Espectral `v1` Detectado** | **`153,27 ha`** (`4` pol. — 97,7% aderência ao PRODES) | **`279,53 ha`** (`3` pol. — inclui variação fenológica/pastagem sob `v0` envelope total; ver nota abaixo) |
| **ISO 19157:2013 & Selo** | **`100,0/100` · `APROVADO_PARA_FILA_HITL`** (`0` inválidas, `0` overlaps) | **`100,0/100` · `APROVADO_COM_RESSALVA_NUVEM_SAR`** (`0` inválidas, `0` overlaps) |
| **Dossiê Visual 2m** | `pilot_outputs/cerrado_ba_sao_desiderio/dossier_BA-2928901-5D6B5799F9B24475A042F72CC799EC03.html` | `pilot_outputs/amazonia_pa_moju/dossier_PA-1504703-23D241AE20B94580974CF584DC9D2EA3.html` |

Índice consolidado dos dossiês: [`pilot_outputs/dossier_piloto.html`](pilot_outputs/dossier_piloto.html) · Métricas completas: [`pilot_outputs/pilot_metrics.json`](pilot_outputs/pilot_metrics.json).

> **Nota metrológica e fenológica:** (1) Os valores de RMSE/CE90 (`2,99 m` BA / `2,17 m` PA) medem **aderência posicional relativa ao referencial `Sentinel-2 L2A`** (consistência multitemporal **PEC-PCD Classe B 1:10.000 / Classe A 1:25.000 relativa**); a **certificação cartográfica absoluta ET-CQDG 1:10.000** requer pontos de controle **GNSS/IBGE (RBMC)** na etapa de homologação estadual (OEMA). (2) Em Moju/PA (onde o `v0` de teste usa o envelope total do imóvel), a diferença entre o delta espectral (`279,53 ha`, julho vs. outubro seco) e o PRODES (`159,33 ha`) inclui variação fenológica/pastagem já aberta dentro do perímetro — evidenciando o ganho da máscara multi-classe `v0` estadual (vegetação nativa vs. área consolidada) em produção e motivando a matriz de confusão completa (`Precision/Recall/F1/IoU` em 50 cenas nos 6 biomas + cena amazônica `> 70%` nuvem para `Δγ0` SAR bitemporal) na Fase 2. (3) O cálculo métrico de área usa a projeção global equivalente em área **`EPSG:6933`** (*WGS 84 / NSIDC EASE-Grid 2.0 Global*), assegurando exatidão em hectares no Brasil e replicação global UN DPGA.

---

## 4. Como Executar Localmente

```bash
# Instalar dependências (Python 3.11+ / uv)
uv sync --extra dev

# Executar suíte completa de testes (21 testes: 16 núcleo + 5 API/Web Workbench)
uv run pytest -q

# Subir o Web Workbench interativo (porta isolada :8502)
uv run uvicorn opendelta_vhr.api.main:app --host 127.0.0.1 --port 8502

# Consultar cascata STAC ao vivo para qualquer bbox WGS84
uv run opendelta-vhr probe-stac --bbox -45.2846 -12.9526 -45.2397 -12.9319 --cutoff-date 2019-07-31

# Reexecutar o piloto real nos 2 biomas (Cerrado + Amazônia Legal)
uv run python scripts/run_pilot_2m.py
```

### Instalação do Plugin PyQGIS HITL (`opendelta_hitl`)

Copie ou crie link simbólico de `src/opendelta_vhr/qgis_plugin/opendelta_hitl` para a pasta de plugins do QGIS 3.28+:

```bash
ln -s "$(pwd)/src/opendelta_vhr/qgis_plugin/opendelta_hitl" \
  ~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/opendelta_hitl
```

No QGIS, ative **OpenDelta-VHR HITL Reviewer**, carregue qualquer `deltapack_*_v1.gpkg` (os GeoTIFFs `cbers4a_2m_coreg_*.tif` da mesma pasta são carregados automaticamente) e registre decisões humanas auditáveis (`APROVADO_HITL`, `REJEITADO_HITL`, `PROTOCOLO_ESTADUAL_ANEXADO`) com cadeia SHA-256 em `hitl_audit_log.jsonl`.

---

## 5. Web Workbench `:8502`, Vídeos Finais 1080p e Higiene de Submissão

- **Web Workbench (`http://127.0.0.1:8502/`):** interface editorial **Cartographic Monochrome** (skill `frontend-design`) com 4 módulos: **Comparador 2 m** (slider interativo S2/CBERS-4A/SAR + vetores SVG), **Fila HITL** (cadeia SHA-256 append-only ao vivo, zero OCR), **Dossiê 2 m & Escala** (HTML/PDF + `.gpkg`) e **BYO-Key & DPG Global** (`cutoff_date` configurável + fontes bloqueadas). Validado via Playwright em desktop (`1440×900` / `1920×1080`) e mobile (`390×844`).
- **Vídeos Oficiais 1080p (`1920×1080`, 30 fps, H.264/AAC 48 kHz estéreo, 0% repetição, ignorados no Git `> 5 MB`):**
  - **Pitch Executivo:** `submissao/OpenDelta-VHR_Pitch_Final_3min.mp4` — `161,69 s` (`2m41,7s`), `14,88 MiB`, SHA-256 `542a84f6cc31903a4212d243f5bd9b9a3bd50905f8ab7ebf2c8a3c4736380608`.
  - **Protótipo ao Vivo:** `submissao/OpenDelta-VHR_Prototipo_Final_3min.mp4` — `159,08 s` (`2m39,1s`, `91,3%` tela `:8502`), `30,99 MiB`, SHA-256 `fad219fbd1cfbeed9f3184b9cf8052b5a32aae60746386e2a4835788a7f92afc`.
  - **Stems (§6.2 / prontidão opcional para troca por voz humana):** `video/stems/OpenDelta-VHR_{Pitch,Prototipo}_no_voice.mp4` e `video/stems/OpenDelta-VHR_{Pitch,Prototipo}_voice_only.wav`.

---

## 6. Estrutura do Repositório

```text
opendelta-vhr/
├── LICENSE                             # GNU GPL-3.0-or-later integral
├── pyproject.toml                      # Dependências e configuração uv/pytest
├── README.md
├── src/opendelta_vhr/
│   ├── config.py                       # cutoff_date DPG, política anti-lock-in e contrato BYO-Key
│   ├── stac.py                         # Cliente STAC (Element84 + INPE BDC), trava estrita CBERS-4A L4 e COG windowing
│   ├── coregister.py                   # Corregistro sub-pixel FFT multi-tile (AROSICS) + PEC-PCD (ET-CQDG)
│   ├── delta_engine.py                 # Change-First (dNDVI/dNBR/SCL), v0 imutável SHA-256 e cirurgia topológica v1
│   ├── iso19157.py                     # Validador ISO 19157:2013 + PEC-PCD (geo-dataset-readiness)
│   ├── dossier.py                      # Gerador do Dossiê Visual 2m HTML/PDF autocontido + PNGs com vetores
│   ├── pipeline.py                     # Orquestrador ponta a ponta
│   ├── cli.py                          # CLI `opendelta-vhr`
│   ├── api/main.py                     # FastAPI Web Workbench (:8502)
│   ├── web/                            # SPA Cartographic Monochrome (index.html, styles.css, app.js)
│   └── qgis_plugin/opendelta_hitl/     # Plugin PyQGIS HITL com trilha SHA-256 (zero decisão por OCR)
├── scripts/
│   └── run_pilot_2m.py                 # Piloto real Cerrado (BA) × Amazônia Legal (PA)
├── pilot_outputs/                      # Evidências leves (< 5 MB: metrics JSON, PNGs, GeoPackages, HTMLs, HITL JSONL)
├── submissao/                          # Dossiê InovaCAR Desafio 2 (respostas, TCO, ficha, checklist, roteiros)
├── video/                              # Estúdio Remotion 4 + captura Playwright + geração edge-tts/BGM
└── tests/
    ├── test_opendelta_core.py          # 16 testes (L4 guard, coreg, v0 imutável, ISO 19157, HITL, piloto real)
    └── test_api_web.py                 # 5 testes (FastAPI Workbench :8502, mídia, HITL SHA-256, BYO-Key/DPGA)
```
