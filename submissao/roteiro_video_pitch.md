# Roteiro Final — Vídeo 1: Pitch Executivo (`OpenDelta-VHR` · Desafio 2)

- **Evento:** InovaCAR · Ciclo 1 · Fase 1 · **Desafio 2** (*Agilizando a atualização das bases de referência geoespaciais do CAR* · 2ª inscrição independente Cláusula 4.4)
- **Marca única:** **OpenDelta-VHR** (`GPL-3.0-or-later`)
- **Formato alvo:** `1920×1080` · 30 fps · H.264 (`yuv420p`, `+faststart`) · AAC estéreo 48 kHz · Narração natural em PT-BR + legendas técnicas sincronizadas *(stems exportados em `video/stems/`: `OpenDelta-VHR_Pitch_no_voice.mp4` + `OpenDelta-VHR_Pitch_voice_only.wav` — §6.2 / prontidão opcional para troca por voz humana; ferramentas regulares §§6.2 e 13.1)*
- **Duração final medida:** **`2m41,7s` (`161,7s` · `403` palavras faladas)** — **`18,3` segundos de folga** abaixo do teto de `3:00` (`180s`) do Edital Enap nº 299/2026
- **Complementaridade 100% (0% repetição com o Vídeo 2):** composto exclusivamente por **6 cenas editoriais/SVG + recortes reais de satélite (`PNGs` de `pilot_outputs/`)** dos 2 pilotos em São Desidério/BA e Moju/PA, com **0 segundos de captura da interface do Web Workbench `:8502`** (reservada integralmente ao Vídeo 2 — [`roteiro_video_prototipo.md`](roteiro_video_prototipo.md)).
- **Blindagem contra os 3 Juízes:** 0 menções a NICFI ativo (encerrou jan/2025, licitação cancelada set/2025); 0 `SEN2SR` / pixels sintéticos em PEC-PCD; 0 GEE / AlphaEarth / `FABDEM` / `OmniCloudMask V1`; 0 decisão jurídica por OCR; 100% métricas reais de [`pilot_metrics.json`](../pilot_outputs/pilot_metrics.json); honestidade total sobre `Classe B (1:10.000)` / `Classe A (1:25.000)`, lançamento `CBERS-4A` em `20/12/2019` e revisita de `31 dias`.

---

## Mapa de Cenas e Cronometragem Final (`161,7s` = `2m41,7s`)

| Cena ID | Janela | Duração | Tipo Visual (0% Tela do Workbench) | Objetivo Estratégico |
|---|---|---:|---|---|
| `V1_01_apagao_pos_nicfi` | `0:00–0:23` | `23s` | Motion Editorial Escuro (`#0D1B16`) | **Gancho explosivo:** fim do NICFI gratuito (jan/set 2025) + **5,4 milhões de imóveis** parados em bases estaduais que levam **`> 2 anos` e milhões de reais** |
| `V1_02_cascata_4_sensores` | `0:23–0:51` | `28s` | **Slide A SVG Full-Screen (`Cascata 4 Sensores Honesta`)** | `Sentinel-2 L2A 10 m` (âncora `31/07/2019`) → **`CBERS-4A WPM L4 2 m`** (INPE, pós-`20/12/2019`, `31 dias`) + corregistro FFT → `Sentinel-1 RTC SAR` → `BYO-Key` · selo **0 GEE · 0 `SEN2SR` · 0 lock-in** |
| `V1_03_resultados_ba_pa` | `0:51–1:21` | `30s` | **Split Editorial com Imagens Reais de Satélite (`pilot_outputs/*.png`)** | **São Desidério/BA:** `153,27 ha` (**`97,7%`** aderência PRODES), **RMSE `2,99 m`** + **Moju/PA:** correção **`+9,24 m`** → **RMSE `2,17 m`** + **`Sentinel-1 SAR`** sob nuvem · ambos **`Classe B 1:10.000` / `Classe A 1:25.000`** e **ISO 19157 `100/100`** |
| `V1_04_cirurgia_v0_hitl` | `1:21–1:46` | `25s` | **Slide B SVG Full-Screen (`v0 Imutável + PyQGIS HITL + DPG`)** | Base 2008 congelada como **`v0` SHA-256** (zero retrabalho estadual) + cirurgia `(v0 \ delta) ∪ delta` + **Plugin PyQGIS HITL** (cadeia SHA-256, **zero decisão jurídica por OCR**) + `cutoff_date` configurável (**UN DPGA**) |
| `V1_05_land_expand_tco` | `1:46–2:15` | `29s` | **Slide C Editorial (`D-21 CMN 5.303 · Land-and-Expand + TCO OEMA`)** | Demoday `10/06/2027` → **D-20 EUDR (`30/06`)** + **D-21 CMN 5.303 (`01/07`)**: bloqueadores acendem luz vermelha → **`R$ 299` PIX** (Dossiê Visual 2 m pronto para ART) → **`R$ 1.290/mês`** *"Escudo Carteira 01/07"* (breakeven `24` escritórios) + **TCO OEMA `R$ 66,8 mil`** (`> 85%` economia) |
| `V1_06_cta_ponte_prototipo` | `2:15–2:41,7` | `26,7s` | Motion Editorial Escuro (`#0D1B16`) | `GPL-3.0-or-later` (alinhado à Cláusula 12 §§12.1/12.5 e Briefing Oficial DPG) · 21 testes · Plano 90 Dias (1 ACT OEMA + tração D-21 + UN DPGA) · **ponte direta para o Vídeo do Protótipo** |
| **TOTAL** | **`0:00–2:41,7`** | **`161,7s`** | **0% repetição c/ Vídeo 2** | **`18,3 s` de folga abaixo do teto de `3:00` (`180s`)** |

---

## Roteiro Detalhado por Cena (`spoken_text` + `caption_text`)

### `V1_01_apagao_pos_nicfi` (`0:00–0:23` · `23s`)
- **Direção visual (Motion Editorial `#0D1B16`):** Linha do tempo de alto contraste destacando o **apagão pós-NICFI**: **`JAN/2025` — Fim do contrato gratuito NICFI/PlanetScope** → **`SET/2025` — Noruega cancela a licitação da nova fase**. Ao lado, os números oficiais do Briefing do Desafio 2: **`+5,4 milhões` de imóveis rurais** aguardando cruzamento com cartografia de referência + **`> 2 anos` e milhões de reais** para refazer bases estaduais. Entrada do título: **`OpenDelta-VHR · Desafio 2 · Resposta Soberana Pós-NICFI`**.
- **`spoken_text`:**
  > Em janeiro de dois mil e vinte e cinco encerrou o Planet gratuito do NICFI — e em setembro a Noruega cancelou a nova licitação. Enquanto isso, mais de cinco vírgula quatro milhões de imóveis dependem de bases estaduais que levam mais de dois anos e milhões de reais. Para o Desafio Dois, criamos o OpenDelta V-H-R: resposta soberana pós-NICFI.
- **`caption_text`:**
  > Apagão Pós-NICFI: PlanetScope gratuito encerrou em jan/2025 e licitação foi cancelada em set/2025. +5,4M imóveis dependem de bases estaduais (> 2 anos e milhões de reais). Apresentamos o OpenDelta-VHR (Desafio 2).

---

### `V1_02_cascata_4_sensores` (`0:23–0:51` · `28s`)
- **Direção visual (Slide A SVG Full-Screen — `Cascata Multissensor Honesta em 4 Camadas`):** Diagrama vetorial limpo com 4 estágios horizontais + barra inferior de bloqueios (`FORBIDDEN_SOURCES`):
  1. **`Sentinel-2 L2A (10 m)`:** âncora pré-corte (`31/07/2019` CMN 5.303 / `31/12/2020` EUDR) + triagem *Change-First* (`ΔNDVI` / `ΔNBR` / `SCL`);
  2. **`CBERS-4A WPM L4 (2 m real · INPE CC-BY)`:** trava estrita de nível `L4` (rejeita `L2`/`L2B`) + **corregistro sub-pixel físico FFT** (*AROSICS*) · nota honesta: lançado em `20/12/2019` · revisita de `31 dias` (*atualização cirúrgica + prova visual 2 m*);
  3. **`Sentinel-1 RTC SAR (INPE BDC)`:** cobertura ativa banda-C sob nuvens tropicais (`pendente_janela_optica_vhr` — nunca inventa geometria sob nuvem);
  4. **`Conector BYO-Key` (STAC / COG / TMS):** plugável para Planet TFO, Brasil MAIS, SCCON ou ortofoto estadual sem *lock-in*.
  - Selo vermelho riscado no rodapé: **ZERO Google Earth Engine · ZERO `SEN2SR` (pixels sintéticos) · ZERO `FABDEM` (`CC BY-NC-SA`) · ZERO `OmniCloudMask V1`**.
- **`spoken_text`:**
  > Sem caixas-pretas nem pixels sintéticos, operamos uma cascata aberta de quatro sensores. O Sentinel Dois ancora julho de dois mil e dezenove e filtra onde mudou. Entra o CBERS Quatro A L-Quatro de dois metros reais do INPE com corregistro sub-pixel — pós-dezembro de dois mil e dezenove, revisita de trinta e um dias. Sob nuvens entra o Sentinel Um; e qualquer órgão pluga chaves via B-Y-O Key.
- **`caption_text`:**
  > Cascata 4 Sensores (0 GEE · 0 SEN2SR · 0 FABDEM): S2 L2A 10 m (âncora 31/07/2019) → CBERS-4A WPM L4 2 m (INPE · pós-20/12/2019 · revisita 31 d) + corregistro FFT → Sentinel-1 RTC SAR → BYO-Key STAC/COG/TMS.

---

### `V1_03_resultados_ba_pa` (`0:51–1:21` · `30s`)
- **Direção visual (Split Editorial com Imagens Reais de Satélite de `pilot_outputs/`):** Lado esquerdo (**Cerrado — São Desidério/BA**) exibindo os recortes reais `BA-..._01_s2_anchor_2019.png` + `BA-..._04_cbers4a_2m_coreg.png` com KPIs verificados: **`153,27 ha` (`97,7%` de aderência ao PRODES `156,87 ha`) · `RMSE 2,99 m` · `Classe B (1:10.000) / Classe A (1:25.000)` · `ISO 19157: 100/100`**. Lado direito (**Amazônia Legal — Moju/PA**) exibindo os recortes reais `PA-..._04_cbers4a_2m_coreg.png` + `PA-..._05_sentinel1_sar_vv.png` com KPIs verificados: **correção real de `+9,24 m` → `RMSE 2,17 m` · `Classe B (1:10.000) / Classe A (1:25.000)` · `Sentinel-1 SAR (VV = -7,42 dB)` sob nuvem cúmulus · `ISO 19157: 100/100` (`0` inválidas · `0` overlaps)**.
- **`spoken_text`:**
  > Validamos ao vivo em dois imóveis reais. Em São Desidério, na Bahia, detectamos cento e cinquenta e três hectares — noventa e sete vírgula sete por cento do PRODES — com erro de dois vírgula noventa e nove metros. Em Moju, no Pará, corrigimos nove vírgula vinte e quatro metros para erro de dois vírgula dezessete, com radar Sentinel Um sob nuvens. Nos dois: Classe B um para dez mil, Classe A um para vinte e cinco mil e ISO cem em cem.
- **`caption_text`:**
  > Piloto Real 2 Biomas (pilot_metrics.json): BA (São Desidério) — 153,27 ha (97,7% aderência PRODES), RMSE 2,99 m · PA (Moju) — correção +9,24 m → RMSE 2,17 m + Sentinel-1 SAR (-7,42 dB) sob nuvem · Ambos: Classe B 1:10k / Classe A 1:25k · ISO 19157 100/100.

---

### `V1_04_cirurgia_v0_hitl` (`1:21–1:46` · `25s`)
- **Direção visual (Slide B SVG Full-Screen — `Cirurgia Topológica v0 → v1 + PyQGIS HITL + DPG Global`):** Esquema vetorial em 3 blocos:
  1. **`base_ref_v0_immutable` (2008 · SHA-256):** congelada e intocada — nunca reescreve análises estaduais homologadas nem tenta reconstruir 2008 com Landsat 30 m;
  2. **`DeltaPack v1` (`.gpkg` + `.parquet`):** cirurgia `(v0 \ delta) ∪ delta` sem sobreposições nem slivers, pronta para o **Plugin PyQGIS HITL (`opendelta_hitl`)** com trilha SHA-256 (`hitl_audit_log.jsonl`) e **selo explícito: ZERO decisão jurídica automatizada por OCR**;
  3. **UN DPGA Global:** `cutoff_date` parametrizável (`2019-07-31` CMN 5.303 · `2020-12-31` EUDR · customizado para qualquer país tropical), alinhado a `geo-dataset-readiness`.
- **`spoken_text`:**
  > Para evitar retrabalho estadual, congelamos a base de dois mil e oito como versão zero imutável com hash criptográfico. O motor aplica cirurgia topológica só nos polígonos alterados e entrega o DeltaPack ao nosso plugin PyQGIS — com trilha auditável e zero decisão jurídica por O-C-R. Com data de corte configurável, escala globalmente como Bem Público Digital.
- **`caption_text`:**
  > Base 2008 congelada (v0 imutável SHA-256) → cirurgia topológica v1 (0 overlaps · 0 slivers) → Plugin PyQGIS HITL (cadeia SHA-256 · ZERO decisão jurídica por OCR) + cutoff_date configurável (CMN 5.303 · EUDR · UN DPGA Global).

---

### `V1_05_land_expand_tco` (`1:46–2:15` · `29s`)
- **Direção visual (Slide C Editorial — `Modelo Land-and-Expand D-21 + TCO OEMA`):** Dividido em dois painéis claros:
  - **Esquerda — Setor Público (`GPL-3.0-or-later` · Cláusula 12 §§12.1 e 12.5 / Briefing Oficial DPG):** núcleo `R$ 0` · **TCO Piloto OEMA `R$ 66,8 mil` Ano 1** (CPU sem GPU · STAC aberto INPE/S2) = **economia `> 85%`** vs. remapeamento estadual de `> 2 anos` e milhões de reais.
  - **Direita — Motor Privado Imediato (*Counter-Positioning* · Demoday `10/06/2027` → D-20 EUDR `30/06` + D-21 CMN 5.303 `01/07`):** quando bloqueadores acendem luz vermelha em carteiras `> 4–15 MF` e `> 300 ha`, advogados agrários e consultorias PRA compram o **Dossiê Visual 2 m via PIX (`R$ 299`)** (pronto para **ART do engenheiro florestal**) → convertem no **Plano "Escudo Carteira 01/07" (`R$ 1.290/mês` MRR)** · margem op. `58–66%` · **breakeven `24` escritórios**.
- **`spoken_text`:**
  > O núcleo em Gê Pê Éle três tem TCO piloto estadual de sessenta e seis mil e oitocentos reais — economia acima de oitenta e cinco por cento. Já a receita privada nasce vinte e um dias após o Demoday, com a trava C-M-N cinco mil trezentos e três e a E-U-D-R: quando bloqueadores acendem luz vermelha, consultorias pagam duzentos e noventa e nove reais no PIX pelo Dossiê dois metros pronto para A-R-T e convertem no plano de mil duzentos e noventa reais por mês — equilíbrio com vinte e quatro escritórios.
- **`caption_text`:**
  > TCO Piloto OEMA: R$ 66,8 mil Ano 1 (> 85% economia · GPL-3.0-or-later · Cláusula 12 §§12.1/12.5 DPG). Motor Privado D-21 CMN 5.303 (01/07/2027) / D-20 EUDR (30/06/2027): Dossiê Visual 2 m PIX (R$ 299, pronto p/ ART) → Plano "Escudo Carteira 01/07" (R$ 1.290/mês · breakeven 24 escritórios).

---

### `V1_06_cta_ponte_prototipo` (`2:15–2:30` · `15s`)
- **Direção visual (Motion Editorial `#0D1B16`):** Cards finais: **`21 Testes Automatizados` · `2 Pilotos Reais (BA & PA)` · `GPL-3.0-or-later · UN DPGA`** + **Plano 90 Dias Fase 2** (`1 ACT OEMA no QGIS · tração PIX/MRR pré-01/07 · 3º piloto internacional EUDR`). Ponte visual destacada: **`▶ Assista agora ao Vídeo do Protótipo: Web Workbench 2 m, SAR sob nuvem e Fila HITL ao vivo!`**.
- **`spoken_text`:**
  > OpenDelta V-H-R: código aberto pós-NICFI, vinte e um testes e rigor cartográfico sem alucinação. Na Fase Dois, implantaremos numa OEMA e validaremos a tração pré-primeiro de julho. No vídeo do Protótipo, veja o Workbench dois metros, o radar e a fila H-I-T-L ao vivo.
- **`caption_text`:**
  > OpenDelta-VHR · GPL-3.0-or-later · 21 testes · Pós-NICFI soberano · Fase 2: ACT OEMA + tração D-21 + UN DPGA. No Vídeo do Protótipo, veja o Web Workbench 2 m, Sentinel-1 SAR e Fila HITL rodando ao vivo!

---

## Diretrizes Técnicas de Renderização (Onda 2C)
- **Resolução e codec:** `1920×1080` · 30 fps · H.264 (`yuv420p`, `+faststart`) · AAC estéreo 48 kHz · `< 48 MB`.
- **Orçamento de fala calibrado e duração final medida:** `403` palavras → **`161,7s` (`2m41,7s`)**, deixando **`18,3 s` de margem** abaixo do limite oficial de `3:00` (`< 165s`).
- **Stems (§6.2 / prontidão opcional para troca por voz humana — `video/stems/`):** `OpenDelta-VHR_Pitch_no_voice.mp4` e `OpenDelta-VHR_Pitch_voice_only.wav` para eventual substituição por voz humana do proponente.
- **Auditoria editorial obrigatória antes do upload:** 0 menções a NICFI ativo; 0 `SEN2SR` em PEC-PCD; 0 decisão jurídica por OCR; 0 segundos de captura da UI do Web Workbench (100% desduplicado do Vídeo 2).
