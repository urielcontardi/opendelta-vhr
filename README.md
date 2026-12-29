# OpenDelta-VHR

[![License: GPL-3.0-or-later](https://img.shields.io/badge/License-GPL--3.0--or--later-166534.svg)](LICENSE)
[![InovaCAR: Desafio 2](https://img.shields.io/badge/InovaCAR_Enap_299%2F2026-Desafio_2-111613.svg)](submissao/respostas_inscricao.md)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-1E40AF.svg)](pyproject.toml)
[![Tests: 23 passing](https://img.shields.io/badge/pytest-23_passing-166534.svg)](tests/)
[![UN DPGA Aligned](https://img.shields.io/badge/UN_DPGA-9_Indicadores-0F766E.svg)](submissao/fontes_e_checklist.md)
[![Demo ao vivo](https://img.shields.io/badge/Demo_24%2F7-opendelta.contardi.dev-166534.svg)](https://opendelta.contardi.dev/)

**Motor aberto, soberano pós-NICFI e auditável para atualização incremental de bases de referência geoespaciais do CAR em 2 metros (`CBERS-4A WPM L4` + `Sentinel-2 L2A` + `Sentinel-1 RTC SAR` + `PyQGIS HITL`).**

- **Programa:** InovaCAR — Edital Enap nº 299/2026 · **Desafio 2** (*Agilizando a atualização das bases de referência geoespaciais do CAR* · 2ª inscrição independente nos termos da **Cláusula 4.4**, 100% separada em desafio, arquitetura, motor, repositório e entregáveis)
- **Licença & Bem Público Digital:** [`GPL-3.0-or-later`](LICENSE) *(alinhado à **Cláusula 12 · §§12.1 e 12.5**, ao Briefing Oficial, a `Rural-Environmental-Registry/geo-dataset-readiness` e aos 9 indicadores **UN DPGA**)*
- **Repositório Público Oficial:** [https://github.com/urielcontardi/opendelta-vhr](https://github.com/urielcontardi/opendelta-vhr)
- **Demo ao Vivo (24/7 · Oracle Cloud Always Free `sa-saopaulo-1`):** [https://opendelta.contardi.dev/](https://opendelta.contardi.dev/) *(6 biomas reais, slider `CBERS-4A 2m × Sentinel-1 SAR`, Benchmark 6 Biomas & SAR >70%, Fila HITL SHA-256 e Dossiês 2m)*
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

## 3. Resultados Reais do Piloto nos 6 Biomas Brasileiros (`N = 6`, `pilot_outputs/`)

Executado ao vivo via `scripts/run_pilot_2m.py` sobre **6 imóveis CAR reais (1 por bioma brasileiro)** com alertas **PRODES pós-31/07/2019**, consumindo recortes COG reais via STAC aberto (Element84 Earth Search + INPE Brazil Data Cube + Copernicus Sentinel-1 RTC), com área equivalente global em **`EPSG:6933`** e matriz de confusão vetorial real contra o INPE PRODES:

| Bioma · Município/UF | Imóvel CAR (real) | Área / PRODES / Δv1 (`EPSG:6933`) | Precision / Recall / **F1 / IoU** | Corregistro (`ΔX/ΔY`) · **RMSE Rel. (S2 L2A)** · PEC-PCD Relativa | ISO 19157 & Selo |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Cerrado** · São Desidério/BA | `BA-2928901-5D6B5799...` | `499,6 ha` · `156,9` / `151,6 ha` | `98,6%` / `95,2%` · **`96,9%` / `93,9%`** | `-0,06 / -1,41 m` · **`2,99 m`** (`Classe B 1:10k` / `Classe A 1:25k`) | **`100,0/100`** (`FILA_HITL`) |
| **Amazônia Legal** · Moju/PA | `PA-1504703-23D241AE...` | `350,0 ha` · `111,4` / `278,5 ha` | `38,4%` / `95,9%` · **`54,8%` / `37,7%`** | `+0,12 / +9,24 m` · **`2,17 m`** (`Classe B 1:10k` / `Classe A 1:25k`) | **`100,0/100`** (`RESSALVA_SAR`) |
| **Mata Atlântica** · Encruzilhada/BA | `BA-2910404-193531C5...` | `379,9 ha` · `204,6` / `194,8 ha` | `73,5%` / `70,0%` · **`71,7%` / `55,9%`** | `-8,14 / +5,32 m` · **`4,12 m`** (`Classe C 1:10k` / `Classe A 1:25k`) | **`100,0/100`** (`FILA_HITL`) |
| **Caatinga** · Santa Quitéria/CE | `CE-2312205-6D414722...` | `387,9 ha` · `197,0` / `200,5 ha` | `58,7%` / `59,8%` · **`59,2%` / `42,1%`** | `-1,01 / +8,65 m` · **`2,62 m`** (`Classe B 1:10k` / `Classe A 1:25k`) | **`100,0/100`** (`FILA_HITL`) |
| **Pantanal** · Corumbá/MS | `MS-5003207-67B29E7D...` | `549,6 ha` · `316,2` / `108,4 ha` | `85,8%` / `29,4%` · **`43,8%` / `28,1%`** | `-0,16 / -10,97 m` · **`2,21 m`** (`Classe B 1:10k` / `Classe A 1:25k`) | **`100,0/100`** (`FILA_HITL`) |
| **Pampa** · São Gabriel/RS | `RS-4318309-62DCA11E...` | `456,5 ha` · `178,5` / `254,3 ha` | `22,2%` / `31,7%` · **`26,1%` / `15,0%`** | `+3,33 / +1,46 m` · **`5,70 m`** (`Classe D 1:10k` / `Classe B 1:25k`) | **`100,0/100`** (`FILA_HITL`) |
| **Agregado 6 Biomas (`N = 6`)** | `2.623,7 ha` totais | `1.164,7` / `1.188,1 ha` (`TP 666,7 ha`) | Micro `56,1% / 57,2%` · **`F1 56,7%` / `IoU 39,5%`** *(Macro `F1 58,8%` / `IoU 45,5%`)* | **RMSE rel. médio `3,30 m`** (`4/6` `Classe B 1:10k`; `5/6` `Classe A 1:25k`) | **`6/6 · 100,0/100`** (`0` inválidas, `0` overlaps) |

### Ensaio Empírico Real — Cena Amazônica Fortemente Nublada (`> 70%` Nuvem) + SAR Bitemporal (`Δγ0`)

Validado ao vivo sobre **Moju/PA (`PA-1504703-23D241AE20B94580974CF584DC9D2EA3`)** com a cena óptica real **`S2C_22MGC_20260524_0_L2A`** (`2026-05-24`, **`91,3%`** nuvem na cena / **`100,0%`** máscara `SCL` local):

- **Trava Anti-Alucinação sob Nuvem:** o motor disparou automaticamente **`pendente_janela_optica_vhr`** com **`0` polígonos ópticos fabricados (`0,0 ha`)**;
- **Análise Bitemporal `Sentinel-1A RTC SAR` (Copernicus Open Access · mesma órbita descendente relativa `#170` · `2019-07-23` → `2026-06-28`):**
  - **`Δγ0 VH`:** **`-1,93 dB`** dentro dos polígonos PRODES (`-12,97 → -14,90 dB`) vs. `-0,99 dB` fora (contraste `-0,94 dB`);
  - **`Δγ0 VV`:** **`-2,05 dB`** dentro dos polígonos PRODES (`-6,71 → -8,76 dB`) vs. `-0,86 dB` fora (contraste `-1,19 dB`);
  - **Triagem estrutural SAR (`Δγ0 ≤ -2,0 dB` simultâneo em VV/VH):** `67,9 ha` no imóvel (`30,9 ha` dentro do PRODES), comprovando sensibilidade estrutural independente de nuvens (sem modelar micro-hidrografia sob dossel).

Índice consolidado dos 6 dossiês: [`pilot_outputs/dossier_piloto.html`](pilot_outputs/dossier_piloto.html) · Métricas completas, matriz de confusão e ensaio SAR: [`pilot_outputs/pilot_metrics.json`](pilot_outputs/pilot_metrics.json).

> **Nota metrológica e papel da máscara estadual `v0` multi-classe:** (1) Todos os valores de RMSE/CE90 (`2,17 m` a `5,70 m`, média `3,30 m`) medem **aderência posicional relativa ao referencial `Sentinel-2 L2A`** (consistência multitemporal **PEC-PCD relativa**); a **certificação cartográfica absoluta ET-CQDG 1:10.000** requer pontos de controle **GNSS/IBGE (RBMC)** na etapa de homologação estadual (OEMA). (2) A matriz de confusão nos 6 biomas demonstra empiricamente a diferença entre formações lenhosas de alto contraste (**Cerrado `F1 96,9%`**, **Mata Atlântica `F1 71,7%`**, **Caatinga `F1 59,2%`**) e cenários com forte sinal fenológico/sazonal sob `v0` de envelope total (**Amazônia `Precision 38,4% / Recall 95,9%`**, **Pampa `F1 26,1%`**, **Pantanal `Precision 85,8% / Recall 29,4%`**) — evidenciando por que a **máscara estadual real `v0` multi-classe (vegetação nativa vs. área consolidada de 2008)** suprime falsos positivos em pastagem/agricultura em operação OEMA, antes da expansão para `50` cenas com GCPs GNSS/IBGE na Fase 2. (3) O cálculo métrico de área usa **`EPSG:6933`** (*WGS 84 / NSIDC EASE-Grid 2.0 Global*), assegurando exatidão em hectares no Brasil e replicação global UN DPGA.

---

## 4. Como Executar Localmente

```bash
# Instalar dependências (Python 3.11+ / uv)
uv sync --extra dev

# Executar suíte completa de testes (23 testes: 18 núcleo/benchmark + 5 API/Web Workbench)
uv run pytest -q

# Subir o Web Workbench interativo (porta isolada :8502)
uv run uvicorn opendelta_vhr.api.main:app --host 127.0.0.1 --port 8502

# Consultar cascata STAC ao vivo para qualquer bbox WGS84
uv run opendelta-vhr probe-stac --bbox -45.2846 -12.9526 -45.2397 -12.9319 --cutoff-date 2019-07-31

# Reexecutar o piloto real nos 6 biomas brasileiros + matriz de confusão + ensaio SAR >70% nuvem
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

## 5. Web Workbench Ao Vivo 24/7 (`opendelta.contardi.dev`), Vídeos Finais 1080p e Higiene de Submissão

- **Web Workbench Público 24/7 ([https://opendelta.contardi.dev/](https://opendelta.contardi.dev/) · Oracle Cloud Always Free `sa-saopaulo-1` · espelho local `:8502`):** interface editorial **Cartographic Monochrome** (skill `frontend-design`) com seletor dos **6 biomas reais** e 4 módulos: **Comparador 2 m** (slider interativo `CBERS-4A 2m × Sentinel-1 SAR` + `Sentinel-2 L2A` + vetores SVG + bloco **Benchmark 6 Biomas · Matriz de Confusão PRODES & Ensaio SAR Nuvem >70%**), **Fila HITL** (cadeia SHA-256 append-only ao vivo, zero OCR), **Dossiê 2 m & Escala** (HTML/PDF + `.gpkg`) e **BYO-Key & DPG Global** (`cutoff_date` configurável + fontes bloqueadas). Validado via Playwright em desktop (`1440×900` / `1920×1080`) e mobile (`390×844`) com 0 erros de console/página/HTTP e 0 px de overflow.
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
│   ├── benchmark.py                    # Matriz de confusão real vs PRODES (EPSG:6933) e ensaio SAR bitemporal Δγ0
│   ├── dossier.py                      # Gerador do Dossiê Visual 2m HTML/PDF autocontido + PNGs com vetores
│   ├── pipeline.py                     # Orquestrador ponta a ponta
│   ├── cli.py                          # CLI `opendelta-vhr`
│   ├── api/main.py                     # FastAPI Web Workbench (:8502) + /api/v1/benchmark
│   ├── web/                            # SPA Cartographic Monochrome (index.html, styles.css, app.js)
│   └── qgis_plugin/opendelta_hitl/     # Plugin PyQGIS HITL com trilha SHA-256 (zero decisão por OCR)
├── scripts/
│   └── run_pilot_2m.py                 # Piloto real nos 6 biomas brasileiros + ensaio SAR nuvem >70%
├── pilot_outputs/                      # Evidências leves (< 5 MB: metrics JSON, PNGs, GeoPackages, HTMLs, HITL JSONL)
├── submissao/                          # Dossiê InovaCAR Desafio 2 (respostas, TCO, ficha, checklist, roteiros)
├── video/                              # Estúdio Remotion 4 + captura Playwright + geração edge-tts/BGM
└── tests/
    ├── test_opendelta_core.py          # 18 testes (L4 guard, coreg, v0 imutável, ISO 19157, matriz PRODES, SAR Δγ0, 6 biomas)
    └── test_api_web.py                 # 5 testes (FastAPI Workbench :8502, 6 pilotos, benchmark, HITL SHA-256, BYO-Key/DPGA)
```
