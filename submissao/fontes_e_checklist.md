# OpenDelta-VHR — Fontes Oficiais e Checklist de Submissão (InovaCAR · Desafio 2)

**Conferido em 28/12/2026 · Inscrição: Ciclo 1 · Fase 1 · Desafio 2 (Agilizando a atualização das bases de referência geoespaciais do CAR · 2ª inscrição independente nos termos da Cláusula 4.4).**

---

## 1. Documentos Oficiais da Chamada

| Fonte Primária | Pontos-Chave Verificados |
|---|---|
| [Plataforma Desafios — InovaCAR](https://desafios.enap.gov.br/desafios/inova-car/) | Canal oficial de inscrição, comunicados e upload dos vídeos MP4. |
| [Edital Enap nº 299/2026 (SEI 1046444)](https://repositorio.enap.gov.br/server/api/core/bitstreams/4ff759b6-0cfb-42b5-8d6e-caca04c64ff5/content) | **§4.4** permissão de submissão em desafios distintos; **§6** requisitos de formulário e vídeos (máx. `3:00` cada); **§§7.10–7.12** critérios, pesos (teto `35` pontos) e desempate; **Cláusula 12 (§§12.1 e 12.5)** propriedade intelectual (100% do autor, sem reivindicação de proveitos econômicos) e Termo de Cessão de Uso gratuito (alinhado ao Briefing Oficial de código aberto / DPG); **§13.1** regularidade de licenciamento de ferramentas/recursos pagos utilizados; **§13.2** ausência de compromisso de contratação pelo poder público. |
| [Cronograma atualizado (08/12/2026)](https://repositorio.enap.gov.br/server/api/core/bitstreams/ba3092a1-1ec5-44d1-aeb0-cf3bd777f007/content) | Inscrições até **`22/01/2027`** *(meta interna de protocolo: **`20/01/2027`**, 48 h de margem)*; Fase 2 de **`08/03/2027` a `18/06/2027`**; **Demoday em `10/06/2027`** (`D-20` EUDR PME · `D-21` CMN 5.303 `> 4–15 MF`). |
| [Manual do Participante v3](https://desafios.enap.gov.br/docs/923/InovaCAR___Manual_do_Participante_v3.pdf) | Regras técnicas dos 2 arquivos MP4 (`≤ 3 min` cada), critérios de pontuação e participação mínima de `60%` na Fase 2. |
| [Briefing Oficial — Desafio 2](https://repositorio.enap.gov.br/server/api/core/bitstreams/61b61be7-bdfd-4ab6-b982-3c6661319b30/content#page=7) | `+5,4M` imóveis dependentes de cartografia de referência; ciclos `> 2 anos` e milhões de reais; persona **Luana** (analista ambiental estadual); prioridade para imagens gratuitas com acurácia explícita; código aberto; ***"O que NÃO Queremos"*** (zero retrabalho estadual, zero *vendor lock-in*, zero software proprietário recorrente). |

---

## 2. Regras de Avaliação, Licenciamento e Independência (Cláusulas 4.4, 7, 12 e 13)

- **Pesos e desempate (§§7.10–7.12, notas 1 a 5 — teto `35` pontos):**
  1. **Aderência da solução ao desafio** — Peso 2 *(1º desempate)*;
  2. **Capacidade para o desenvolvimento da solução** — Peso 2 *(2º desempate)*;
  3. **Criatividade e inovação da solução** — Peso 1 *(3º desempate)*;
  4. **Potencial de escala** — Peso 1;
  5. **Viabilidade financeira** — Peso 1.
- **Separação limpa pela Cláusula 4.4:** `OpenDelta-VHR` (**Desafio 2** — atualização incremental raster/cartográfica de bases de referência pós-NICFI · demo ao vivo em [https://opendelta.contardi.dev/](https://opendelta.contardi.dev/)) e **`Claraterra`** (**Desafio 3** — acesso vetorial/tabular cloud-native do cadastro, `https://github.com/urielcontardi/claraterra` · demo ao vivo em [https://claraterra.contardi.dev/](https://claraterra.contardi.dev/)) possuem repositórios, arquiteturas, motores, propostas de valor e vídeos 100% independentes.
- **Demo Pública ao Vivo (24/7 · Oracle Cloud Always Free `sa-saopaulo-1`):** **[https://opendelta.contardi.dev/](https://opendelta.contardi.dev/)** *(Web Workbench com os 6 biomas reais, slider `CBERS-4A 2m × Sentinel-1 SAR`, Benchmark 6 Biomas & SAR >70%, Fila HITL SHA-256 e Dossiês 2m)*.
- **Licença, Repositório Público & Modelo Financeiro (Cláusula 12 · §§12.1 e 12.5, Briefing Oficial e Cláusula 13.2):** núcleo 100% **`GPL-3.0-or-later`** ([`LICENSE`](../LICENSE)) publicado em **https://github.com/urielcontardi/opendelta-vhr**, alinhado à **Cláusula 12 (§§12.1 e 12.5)**, ao **Briefing Oficial (código aberto / DPG)**, a `Rural-Environmental-Registry/geo-dataset-readiness` e à **UN DPGA**. Diante da ausência de compromisso de contratação pública (**Cláusula 13.2**), a autossustentabilidade financeira apoia-se no modelo ***Land-and-Expand*** (Dossiê Visual 2 m `R$ 299` PIX pronto para ART → Plano "Escudo Carteira 01/07" `R$ 1.290/mês` MRR + ACT/CPSI estadual) sem fechar nenhuma linha do código aberto.

---

## 3. Fontes de Satélite, Normas Cartográficas, Regulação e Padrões Abertos

### 3.1 Catálogos STAC Abertos e Posicionamento Pós-NICFI (Verificado 2025/2026)
- **Fato diplomático pós-NICFI:** o programa gratuito **NICFI / PlanetScope** foi **encerrado em janeiro de 2025** e a licitação da nova fase foi **cancelada pelo governo da Noruega em setembro de 2025**. Nenhuma funcionalidade do `OpenDelta-VHR` depende de NICFI gratuito.
- **INPE Brazil Data Cube (STAC v1 — `https://data.inpe.br/bdc/stac/v1`):**
  - **`CBERS-4A WPM L4` (`2 m` real, CC-BY):** coleções `CB4A-WPM-L4-DN-1` e `CB4A-WPM-PCA-FUSED-1` — lançamento oficial em **`20/12/2019`**, revisita nominal de **31 dias**, validação programática estrita de nível `L4` ortorretificado.
  - **`Sentinel-1 RTC SAR` (`10 m`, banda-C):** coleção `sentinel-1-rtc-1` (`Gamma0_VV`, `Gamma0_VH`, `layover_shadow_mask`, `local_incidence_angle`) para cobertura sob nuvens persistentes na Amazônia Legal.
- **Element84 Earth Search (STAC v1 — `https://earth-search.aws.element84.com/v1`):**
  - **`Sentinel-2 L2A` (`10 m`, COG):** coleção `sentinel-2-l2a` (bandas ópticas + máscara de cena `SCL`) para âncora pré-`31/07/2019` e triagem espectral contínua *Change-First* (`ΔNDVI` / `ΔNBR`).
- **Fontes expressamente vedadas (`FORBIDDEN_SOURCES` em `config.py`):** Google Earth Engine, AlphaEarth, `SEN2SR` (pixels sintéticos em PEC-PCD), `FABDEM` (`CC BY-NC-SA`), `OmniCloudMask V1` (`CC BY-NC`) e `nicfi_free`.

### 3.2 Normas Técnicas Cartográficas, Geoespaciais e DPG
- **PEC-PCD / ET-CQDG (DSG / Exército Brasileiro / CONCAR):** Padrão de Exatidão Cartográfica dos Produtos Cartográficos Digitais (RMSE radial e CE90 avaliados por cena e escala — `1:10.000`, `1:25.000`, `1:50.000`, `1:100.000` — como **aderência posicional relativa ao referencial `Sentinel-2 L2A`**, com certificação cartográfica absoluta ET-CQDG 1:10.000 vinculada a pontos de controle **GNSS/IBGE RBMC** na homologação estadual pela OEMA).
- **ISO 19157:2013 (*Geographic information — Data quality*):** completude, consistência topológica (validade OGC, 0 sobreposições, 0 slivers), consistência de domínio (`SICAR AD`), conservação de área em projeção equivalente global **`EPSG:6933`** (*WGS 84 / NSIDC EASE-Grid 2.0 Global*) e acurácia posicional relativa.
- **Ecossistema CAR DPG (sem afiliação formal):** [`Rural-Environmental-Registry/geo-dataset-readiness`](https://github.com/Rural-Environmental-Registry) (referência conceitual para validação de bases de referência no QGIS) e **UN Digital Public Goods Alliance — 9 Indicadores** ([digitalpublicgoods.net/standard](https://digitalpublicgoods.net/standard/)).
- **Padrões Abertos OGC / Cloud-Native:** [GeoPackage (OGC)](https://www.geopackage.org/), [GeoParquet 1.1](https://geoparquet.org/releases/v1.1.0/), [STAC 1.0](https://stacspec.org/), [COG (*Cloud-Optimized GeoTIFF*)](https://www.cogeo.org/), [EPSG:4326](https://epsg.io/4326), [EPSG:6933](https://epsg.io/6933) (*WGS 84 / NSIDC EASE-Grid 2.0 Global*) e metodologia de corregistro sub-pixel por correlação de fase FFT multi-tile (*AROSICS* — Scheffler et al., 2017).

### 3.3 Marco Legal e Regulatório Vigente (2026/2027)
- **Lei nº 12.651/2012 (Código Florestal) e Decreto nº 7.830/2012:** marco histórico consolidado de `22/07/2008` (preservado como `v0` imutável), CAR, SICAR e PRA.
- **Resolução CMN nº 5.193/2024 (MCR 2-9):** norma vigente de impedimentos socioambientais no crédito rural *(substituiu a norma revogada de 2023)*.
- **Resolução CMN nº 5.267/2025 (MCR 2-7):** monitoramento contínuo por sensoriamento remoto para operações `> 300 ha` (vigente desde **`01/03/2026`**).
- **Resolução CMN nº 5.303/2026:** trava PRODES pós-`31/07/2019` escalonada (`04/01/2027` `> 15 MF`; **`01/07/2027` `> 4–15 MF` — D-21 no Demoday**; `03/01/2028` `≤ 4 MF`), prevendo expressamente **laudo técnico de sensoriamento remoto** e **Termo de Compromisso Ambiental**.
- **EUDR — Regulamento (UE) 2023/1115 alterado pelo Regulamento (UE) 2025/2650:** corte `31/12/2020` (`30/12/2026` grandes/médias; **`30/06/2027` PMEs — D-20 no Demoday**).
- **LGPD (Lei nº 13.709/2018) e LC nº 182/2021 (Marco Legal das Startups — CPSI):** zero coleta/exposição de CPF na base de referência; caminho legal pronto para ACT → CPSI com OEMAs.

---

## 4. Status dos Roteiros e Vídeos Obrigatórios (0% Repetição · `< 165s` cada)

| Entregável de Vídeo | Roteiro Cronometrado | Duração / Tamanho Reais | Escopo Visual (0% Sobreposição) | Status & SHA-256 |
|---|---|---|---|---|
| **Vídeo 1 — Pitch Executivo** (`OpenDelta-VHR_Pitch_Final_3min.mp4`) | [`roteiro_video_pitch.md`](roteiro_video_pitch.md) | **`161,69 s` (`2m41,7s`) · `14,88 MiB`** *(18,3 s abaixo de `3:00` · `< 48 MB`)* | **6 cenas 100% editoriais/SVG + imagens reais de satélite BA/PA** (apagão pós-NICFI, cascata 4 sensores, resultados BA/PA, cirurgia `v0→v1` + PyQGIS HITL, *Land-and-Expand* D-21 + TCO OEMA, ponte ao Vídeo 2). | **Concluído & Auditado** (`542a84f6cc31…`) |
| **Vídeo 2 — Protótipo ao Vivo** (`OpenDelta-VHR_Prototipo_Final_3min.mp4`) | [`roteiro_video_prototipo.md`](roteiro_video_prototipo.md) | **`159,08 s` (`2m39,1s`) · `30,99 MiB`** *(20,9 s abaixo de `3:00` · `< 48 MB`)* | **`91,3%` tela cheia ao vivo no Web Workbench `:8502`** (slider 2 m BA, troca para PA `+9,24 m` + slider `CBERS-4A × Sentinel-1 SAR`, Fila HITL gerando SHA-256 ao vivo, Dossiê Visual 2 m + GeoPackage `v1`, Aba BYO-Key & DPG Global). | **Concluído & Auditado** (`fad219fbd1cf…`) |

- **Stems sem voz (§6.2 / prontidão opcional para troca por voz humana · regularidade de ferramentas §§6.2 e 13.1):** gerados em `video/stems/OpenDelta-VHR_Pitch_no_voice.mp4`, `OpenDelta-VHR_Pitch_voice_only.wav`, `OpenDelta-VHR_Prototipo_no_voice.mp4` e `OpenDelta-VHR_Prototipo_voice_only.wav` (todos ignorados no Git; hashes completos em [`ficha_evidencias_e_pendencias.md`](ficha_evidencias_e_pendencias.md)).

---

## 5. Checklist Final de Blindagem (Critérios dos 3 Juízes · Meta `34/35`)

- [x] **Zero menções a NICFI ativo:** explicitado em todos os 6 arquivos que o programa gratuito encerrou em jan/2025 e foi cancelado em set/2025, posicionando `CBERS-4A WPM L4 (2 m)` + `S2` + `S1 SAR` + `BYO-Key` como resposta soberana pós-NICFI.
- [x] **Zero `SEN2SR` em PEC-PCD / Zero GEE / Zero AlphaEarth / Zero `FABDEM` / Zero `OmniCloudMask V1`:** bloqueados no código (`FORBIDDEN_SOURCES`) e auditados em toda a documentação.
- [x] **Zero decisão jurídica automatizada por OCR:** fluxo estritamente *Human-in-the-Loop* (Plugin PyQGIS HITL + Web Workbench) com cadeia SHA-256 e postura neutra *Do No Harm*.
- [x] **Honestidade Cartográfica & Números 100% Reais (`pilot_metrics.json`):**
  - BA (`São Desidério`): `ΔX = -0,06 m`, `ΔY = -1,41 m` (`8/9` tie-points), **RMSE `2,99 m`**, **Classe B `1:10.000` / Classe A `1:25.000`**, `153,27 ha` (`97,7%` aderência PRODES), ISO 19157 `100/100`.
  - PA (`Moju`): correção **`+9,24 m`** (`9/9` tie-points) → **RMSE `2,17 m`**, **Classe B `1:10.000` / Classe A `1:25.000`**, `Sentinel-1 RTC SAR` (`VV = -7,42 dB`), `279,53 ha`, ISO 19157 `100/100`.
  - Lançamento `CBERS-4A` em `20/12/2019` e revisita de `31 dias` explicitamente declarados; `v0` 2008 imutável SHA-256 + `cutoff_date` configurável.
- [x] **Modelo Financeiro *Land-and-Expand* alinhado à Cláusula 12 (§§12.1 e 12.5) e ao Briefing Oficial (código aberto / DPG) e autossustentável frente à Cláusula 13.2 (`tco.md`):** núcleo `GPL-3.0-or-later` (`R$ 0`), TCO piloto OEMA `R$ 66.792` Ano 1 (economia `> 85%`), Dossiê Visual 2 m **`R$ 299` PIX** pronto para ART → Plano **"Escudo Carteira 01/07" (`R$ 1.290/mês` MRR)**, breakeven `24` escritórios.
- [x] **Separação limpa frente ao `Claraterra` (`https://github.com/urielcontardi/claraterra`, Cláusula 4.4)**, **repositório público publicado em `https://github.com/urielcontardi/opendelta-vhr`** e **placeholders `[PREENCHER PELO PROPONENTE]` limpos** (zero dado pessoal inventado).
- [x] **Web Workbench Ao Vivo 24/7 (`https://opendelta.contardi.dev/` · Oracle Cloud Always Free `sa-saopaulo-1`) + 23 Testes Verdes + Renderização & Auditoria Visual dos 2 MP4s + Stems (§6.2 / prontidão opcional para troca por voz humana):** concluídos sob skill `frontend-design` (Cartographic Monochrome), Playwright desktop/mobile validado e `0` arquivos `> 5 MB` rastreados no Git.
- [ ] **Preenchimento dos dados do proponente e upload na Plataforma Desafios** até **`20/01/2027`** (prazo final **`22/01/2027`**).
