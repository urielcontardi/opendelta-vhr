# Roteiro Final — Vídeo 2: Demonstração Técnica do Protótipo (`OpenDelta-VHR` · Desafio 2)

- **Evento:** InovaCAR · Ciclo 1 · Fase 1 · **Desafio 2** (*Agilizando a atualização das bases de referência geoespaciais do CAR* · 2ª inscrição independente Cláusula 4.4)
- **Marca única:** **OpenDelta-VHR** (`GPL-3.0-or-later`) · **Aplicação ao vivo:** **Web Workbench `:8502`** + **DeltaPack / Plugin PyQGIS HITL (`opendelta_hitl`)**
- **Formato alvo:** `1920×1080` · 30 fps · H.264 (`yuv420p`, `+faststart`) · AAC estéreo 48 kHz · Narração natural em PT-BR + legendas técnicas sincronizadas *(stems exportados em `video/stems/`: `OpenDelta-VHR_Prototipo_no_voice.mp4` + `OpenDelta-VHR_Prototipo_voice_only.wav` — §6.2 / prontidão opcional para troca por voz humana; ferramentas regulares §§6.2 e 13.1)*
- **Duração final medida:** **`2m39,1s` (`159,1s` · ~339 palavras faladas)** — **`20,9` segundos de folga** abaixo do teto de `3:00` (`180s`) do Edital Enap nº 299/2026
- **Princípio de direção:** **`91,3%` de tela cheia ao vivo do software funcionando de ponta a ponta** (`145,2s` de captura real do **Web Workbench `:8502`** e artefatos reais de `pilot_outputs/` + apenas `13,9s` de cartelas curtas de abertura/encerramento). Cursor suave visível, sliders interativos arrastados com fluidez e **0% de repetição** com os slides editoriais do Vídeo 1 ([`roteiro_video_pitch.md`](roteiro_video_pitch.md)).
- **Blindagem contra os 3 Juízes:** 0 menções a NICFI ativo; 0 `SEN2SR` / pixels sintéticos; 0 decisão jurídica automatizada por OCR; 100% números e hashes reais de [`pilot_metrics.json`](../pilot_outputs/pilot_metrics.json).

---

## Mapa de Cenas e Cronometragem Final (`159,1s` = `2m39,1s`)

| Cena ID | Janela | Duração | Captura / Tela Cheia ao Vivo (`:8502`) | Funcionalidades Demonstradas |
|---|---|---:|---|---|
| `V2_01_abertura` | `0:00–0:05` | `5s` | Cartela curta (`#0D1B16`) | **OpenDelta-VHR · Demonstração Técnica ao Vivo · Web Workbench `:8502`** |
| `V2_02_slider_ba_cerrado` | `0:05–0:35` | `30s` | **Aba Inspetor 2 m — São Desidério / BA** (ao vivo) | Slider interativo **`S2 2019` × `S2 2026` × `CBERS-4A WPM L4 2 m`** + painel real: `RMSE 2,99 m`, `Classe B 1:10.000 / Classe A 1:25.000`, `153,27 ha` (**`97,7%`** PRODES), **ISO 19157 `100/100`** |
| `V2_03_slider_pa_amazonia_sar` | `0:35–1:04` | `29s` | **Aba Inspetor 2 m — Moju / PA** (ao vivo) | Troca para Amazônia Legal: correção real **`+9,24 m` → `RMSE 2,17 m`** + slider **`CBERS-4A 2 m` × `Sentinel-1 RTC SAR`** revelando o solo sob a nuvem cúmulus (`VV = -7,42 dB`) · selo `APROVADO_COM_RESSALVA_NUVEM_SAR` |
| `V2_04_fila_hitl_sha256` | `1:04–1:32` | `28s` | **Aba Fila HITL** (ao vivo) | Analista seleciona polígono delta `v1`, anexa número de protocolo estadual, clica em **`PROTOCOLO_ESTADUAL_ANEXADO` / `APROVADO_HITL`** e gera ao vivo nova entrada encadeada **SHA-256** em `hitl_audit_log.jsonl` (**zero decisão jurídica por OCR**) |
| `V2_05_dossie_e_deltapack` | `1:32–1:57` | `25s` | **Dossiê Visual 2 m HTML/PDF + Inspetor DeltaPack `.gpkg`** (ao vivo) | Abertura do **Dossiê Visual 2 m** autocontido (recortes lado a lado + hash SHA-256 pronto para ART) + inspeção do **GeoPackage `v1`** (`base_ref_v0_immutable` SHA-256 intacta, `delta_polygons_v1`, `base_ref_v1_candidate` para PyQGIS) |
| `V2_06_byokey_e_dpg_global` | `1:57–2:19` | `22s` | **Aba BYO-Key & DPG Global** (ao vivo) | Configuração do conector **`BYO-Key` (STAC / COG / TMS)** via variável de ambiente + troca ao vivo de **`cutoff_date`** (`2019-07-31` CMN 5.303 → `2020-12-31` EUDR → customizado) + guard `FORBIDDEN_SOURCES` |
| `V2_07_encerramento` | `2:31,1–2:39,1` | `8s` | Cartela curta (`#0D1B16`) | `OpenDelta-VHR` · `GPL-3.0-or-later` · `21 testes` · `UN DPGA` · `InovaCAR · Desafio 2` |
| **TOTAL** | **`0:00–2:39,1`** | **`159,1s`** | — | **`91,3%` de tela real ao vivo (`20,9 s` abaixo do teto `3:00`)** |

---

## Roteiro Detalhado por Cena (`spoken_text` + `caption_text` + Cues de Gravação)

### `V2_01_abertura` (`0:00–0:05` · `5s`)
- **Direção visual:** Cartela limpa de 5 segundos cortando imediatamente para a tela cheia real em `1920×1080` do **Web Workbench `:8502`**: **OpenDelta-VHR · Demonstração Técnica ao Vivo · Desafio 2**.
- **`spoken_text`:**
  > Esta é a demonstração ao vivo do OpenDelta V-H-R no Web Workbench.
- **`caption_text`:**
  > Demonstração técnica ao vivo do OpenDelta-VHR (Web Workbench :8502 · Desafio 2).

---

### `V2_02_slider_ba_cerrado` (`0:05–0:35` · `30s`)
- **Cues de gravação (Playwright na aba `Inspetor 2 m` com Piloto 1 `São Desidério / BA` selecionado):**
  1. `0:05–0:14`: Exibe o imóvel **`BA-2928901-5D6B5799F9B24475A042F72CC799EC03`** (`499,60 ha` · `7,69 MF` · Cerrado). Arrasta suavemente o **slider comparador** entre **`Sentinel-2 2019-07-04`** (âncora pré-`31/07/2019`) e **`Sentinel-2 2026-09-30`**, revelando a supressão pós-corte.
  2. `0:14–0:24`: Alterna a camada direita do slider para **`CBERS-4A WPM L4 (2 m real · INPE)`** (`CBERS4A_WPM_PCA_RGB321_20260903_204_129`) e dá zoom nos contornos vetoriais do delta `v1` (`4` polígonos, nitidez real de 2 metros sem pixels sintéticos).
  3. `0:24–0:35`: Destaca os cards de auditoria ao vivo no painel lateral: `ΔX = -0,06 m`, `ΔY = -1,41 m` (`8/9` tie-points), **RMSE `2,99 m`**, **CE90 `4,53 m`**, **`Classe B (1:10.000)` / `Classe A (1:25.000)`**, **`153,27 ha` (`97,7%` de aderência ao PRODES `156,87 ha`)** e **ISO 19157 `100/100` (`APROVADO_PARA_FILA_HITL`)**.
- **`spoken_text`:**
  > Começamos em São Desidério, no Cerrado baiano, num imóvel real de quatrocentos e noventa e nove hectares. Arrastando o slider entre Sentinel Dois de julho de dois mil e dezenove e dois mil e vinte e seis, surge a abertura pós-corte. Trocando para o CBERS Quatro A L-Quatro de dois metros reais do INPE, vemos bordas nítidas sem pixels sintéticos: erro de dois vírgula noventa e nove metros, Classe B um para dez mil, cento e cinquenta e três hectares — noventa e sete vírgula sete por cento de aderência ao PRODES — e ISO cem em cem.
- **`caption_text`:**
  > São Desidério/BA (499,60 ha · 7,69 MF): slider S2 2019 × S2 2026 × CBERS-4A WPM L4 2 m real · RMSE 2,99 m · Classe B 1:10.000 / Classe A 1:25.000 · 153,27 ha (97,7% aderência PRODES) · ISO 19157 100/100.

---

### `V2_03_slider_pa_amazonia_sar` (`0:35–1:04` · `29s`)
- **Cues de gravação (Playwright trocando o seletor de piloto para `Moju / PA — Amazônia Legal`):**
  1. `0:35–0:44`: Clica no seletor **`Amazônia Legal — Moju / PA`** (`PA-1504703-23D241AE20B94580974CF584DC9D2EA3`, `350,02 ha`, `5,00 MF`). Destaca o card de corregistro sub-pixel: **deslocamento corrigido de `+9,24 m`** (`ΔX = +0,12 m`, `ΔY = +9,24 m`, `9/9` tie-points) → **RMSE `2,17 m`**, **CE90 `3,29 m`**, **`Classe B (1:10.000)` / `Classe A (1:25.000)`**.
  2. `0:44–0:57`: Seleciona o modo **Slider `CBERS-4A 2 m` × `Sentinel-1 RTC SAR`** (`S1D_IW_RTCH_1SDV_20260729_003886_007049_3923`, INPE BDC) e arrasta o divisor diretamente sobre a nuvem cúmulus visível no óptico, revelando a textura real do solo abaixo dela no radar (`Gamma0_VV = -7,42 dB`, `Gamma0_VH = -13,51 dB`).
  3. `0:57–1:04`: Aponta para o selo **`ISO 19157: 100/100 · APROVADO_COM_RESSALVA_NUVEM_SAR`** (`0` inválidas, `0` overlaps, `279,53 ha` em `3` polígonos).
- **`spoken_text`:**
  > Trocamos para Moju, na Amazônia paraense. Aqui o corregistro corrigiu nove vírgula vinte e quatro metros reais, derrubando o erro para dois vírgula dezessete metros. Sob nuvem cúmulus, o fallback Sentinel Um S-A-R entra automaticamente: arrastando o slider entre o CBERS dois metros e o radar banda C, vemos o solo abaixo da nuvem, com ISO cem em cem e ressalva transparente.
- **`caption_text`:**
  > Moju/PA (350,02 ha · 5,00 MF · Amazônia Legal): correção real +9,24 m → RMSE 2,17 m · slider CBERS-4A 2 m × Sentinel-1 RTC SAR (VV = -7,42 dB) revelando solo sob nuvem cúmulus · ISO 19157 100/100 (APROVADO_COM_RESSALVA_NUVEM_SAR).

---

### `V2_04_fila_hitl_sha256` (`1:04–1:32` · `28s`)
- **Cues de gravação (Playwright clicando na aba `Fila HITL — Revisão Humana`):**
  1. `1:04–1:12`: Mostra a fila de polígonos candidatos `v1` aguardando revisão da analista estadual (`pendente_revisao_humana`) com aviso destacado no topo: **`Revisão Humana Obrigatória · ZERO Decisão Jurídica por OCR`**.
  2. `1:12–1:23`: Seleciona o polígono delta `BA-..._D001`, preenche o ID da analista (`OEMA-BA-1042`), informa o protocolo estadual (`INEMA-2026/00142`), seleciona **`PROTOCOLO_ESTADUAL_ANEXADO`** (ou `APROVADO_HITL`), escreve justificativa técnica curta e clica em **`Registrar Decisão Auditada`**.
  3. `1:23–1:32`: A tabela `hitl_audit_log.jsonl` atualiza instantaneamente na tela exibindo `prev_entry_sha256 → entry_sha256` + selo verde **`Cadeia SHA-256 Íntegra Verificada`** (mesmo formato lido e gravado pelo plugin **PyQGIS `opendelta_hitl`** no desktop QGIS).
- **`spoken_text`:**
  > Na aba Fila H-I-T-L, quem decide é sempre a analista — zero decisão jurídica por O-C-R. Selecionamos o polígono candidato, anexamos o protocolo estadual e registramos a decisão. Na hora, o sistema grava a entrada encadeada com hash SHA duzentos e cinquenta e seis no mesmo formato do plugin PyQGIS.
- **`caption_text`:**
  > Aba Fila HITL (ZERO decisão jurídica por OCR): analista registra decisão + protocolo estadual → nova entrada encadeada SHA-256 em hitl_audit_log.jsonl verificada ao vivo (100% compatível com o Plugin PyQGIS opendelta_hitl).

---

### `V2_05_dossie_e_deltapack` (`1:32–1:57` · `25s`)
- **Cues de gravação (Playwright abrindo a visualização do `Dossiê Visual 2 m` e o inspetor do `DeltaPack .gpkg`):**
  1. `1:32–1:44`: Clica em **`Abrir Dossiê Visual 2 m (HTML / PDF)`**: rola o relatório autocontido (`dossier_BA-...html`, SHA-256 `c3d7a350...`) mostrando os 4 painéis reais lado a lado (`S2 2019`, `S2 2026`, `ΔNDVI`, `CBERS-4A 2 m`), tabela PEC-PCD/ISO 19157 e bloco de enquadramento neutro pronto para **ART do engenheiro florestal** e protocolo CMN 5.303 / EUDR.
  2. `1:44–1:57`: Volta à aba/seção **`DeltaPack v1 (.gpkg + .parquet)`** e expande o manifesto (`v0_sha256: 04cdd138...`, `gpkg_sha256: a04cb580...`) exibindo as 4 camadas OGC distintas: **`base_ref_v0_immutable`** (2008 congelada e intacta), **`delta_polygons_v1`**, **`base_ref_v1_candidate`** e **`prodes_alert_reference`** + botão de download `.gpkg` pronto para abrir no QGIS.
- **`spoken_text`:**
  > Com um clique, abrimos o Dossiê Visual dois metros em HTML e PDF com recortes embutidos, PEC-P-C-D, selo ISO e hash — pronto para a A-R-T do engenheiro florestal ou análise da OEMA. Ao lado, o GeoPackage versão um mantém a base de dois mil e oito intacta e separada dos deltas para o QGIS.
- **`caption_text`:**
  > Dossiê Visual 2 m HTML/PDF autocontido (SHA-256 · pronto para ART / OEMA) + GeoPackage DeltaPack v1: base_ref_v0_immutable (2008 congelada SHA-256) + delta_polygons_v1 + base_ref_v1_candidate (pronto para QGIS).

---

### `V2_06_byokey_e_dpg_global` (`1:57–2:19` · `22s`)
- **Cues de gravação (Playwright clicando na aba `BYO-Key & DPG Global`):**
  1. `1:57–2:07`: Mostra o formulário do conector **`BYO-Key` Agnóstico (STAC / COG / TMS)** com provedores pré-modelados (`Planet TFO`, `Brasil MAIS`, `SCCON`, `Ortofoto Estadual`) lendo chaves exclusivamente de variáveis de ambiente (nunca salvas no código) + painel de **fontes bloqueadas (`FORBIDDEN_SOURCES`: GEE, AlphaEarth, `SEN2SR`, `FABDEM`, `OmniCloudMask V1`, NICFI extinto)**.
  2. `2:07–2:19`: Alterna o seletor **`cutoff_date` & `jurisdiction_code`** ao vivo de **`2019-07-31` (`BR-SICAR` · CMN 5.303)** para **`2020-12-31` (`EUDR` · Reg. UE 2025/2650)** e para data customizada (`CO-RURAL`), exibindo a checklist verde dos **9 indicadores UN DPGA** (`GPL-3.0-or-later`).
- **`spoken_text`:**
  > Na aba B-Y-O Key e D-P-G Global, órgãos plugam licenças via STAC, COG ou T-M-S por variável de ambiente, enquanto o núcleo bloqueia lock-in e pixels sintéticos. Alternando a data de corte — C-M-N, E-U-D-R ou customizada — o motor escala nos nove indicadores da U-N D-P-G-A.
- **`caption_text`:**
  > Aba BYO-Key & DPG Global: conector STAC/COG/TMS por variável de ambiente + bloqueio programático de GEE/SEN2SR/FABDEM + cutoff_date configurável (2019-07-31 CMN · 2020-12-31 EUDR · customizado) · 9 indicadores UN DPGA.

---

### `V2_07_encerramento` (`2:19–2:25` · `6s`)
- **Direção visual:** Cartela limpa de encerramento: **OpenDelta-VHR · `GPL-3.0-or-later` · Pós-NICFI Soberano · `21 Testes` · `UN DPGA` · InovaCAR · Desafio 2**.
- **`spoken_text`:**
  > OpenDelta V-H-R: código aberto Gê Pê Éle três, pronto para a atualização cartográfica do CAR.
- **`caption_text`:**
  > OpenDelta-VHR · GPL-3.0-or-later · Pós-NICFI Soberano · 21 testes · UN DPGA · InovaCAR · Desafio 2.

---

## Checklist Técnico de Gravação (Onda 2C)
1. **Servidor ao vivo do Web Workbench (`:8502`):** subir o servidor local apontando para `pilot_outputs/` real (`pilot_metrics.json`, PNGs reais de BA/PA, GeoPackages `v1`, Dossiês HTML e log `hitl_audit_log.jsonl` limpo para gravação reprodutível).
2. **Qualidade visual:** Playwright em `1920×1080`, `device_scale_factor=1`, 30 fps, cursor suave com ripple visível, arraste lento e linear nos sliders 2 m (`BA`) e `CBERS-4A × Sentinel-1 SAR` (`PA`), pausa de `0,8 s` antes de clicar em `Registrar Decisão Auditada` para o avaliador acompanhar a criação do hash SHA-256.
3. **Orçamento de fala calibrado e duração final medida:** ~339 palavras → **`159,1s` (`2m39,1s`)** (incluindo pausas visuais nos sliders), com **`91,3%` de tela cheia ao vivo** e **`20,9 s` de folga** abaixo do limite oficial de `3:00`.
4. **Stems (§6.2 / prontidão opcional para troca por voz humana — `video/stems/`):** `OpenDelta-VHR_Prototipo_no_voice.mp4` e `OpenDelta-VHR_Prototipo_voice_only.wav` para opção de narração humana do proponente.
5. **Higiene editorial e científica:** 0 menções a NICFI ativo; 0 `SEN2SR` em PEC-PCD; 0 decisão jurídica por OCR; 0% repetição de cenas do Vídeo 1.
