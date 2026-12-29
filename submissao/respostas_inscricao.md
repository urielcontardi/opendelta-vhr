# OpenDelta-VHR — Respostas Oficiais para Inscrição no InovaCAR

**Edital Enap nº 299/2026 · Ciclo 1 · Fase 1 · Desafio 2 — Agilizando a atualização das bases de referência geoespaciais do Cadastro Ambiental Rural *(2ª inscrição em desafio distinto nos termos da Cláusula 4.4)***

- **Nome da solução:** **OpenDelta-VHR** — Motor Aberto, Soberano Pós-NICFI e Auditável de Atualização Incremental (`v0 → v1`) em 2 Metros (`CBERS-4A WPM L4` + `Sentinel-2 L2A` + `Sentinel-1 RTC SAR` + `BYO-Key` + `PyQGIS HITL`) para Bases de Referência Geoespaciais do CAR
- **Escopo e independência (Cláusula 4.4):** proposta **100% independente** em desafio, arquitetura, motor, repositório e entregáveis frente à inscrição do Desafio 3 (**`Claraterra`**, `https://github.com/urielcontardi/claraterra`). Enquanto o Desafio 3 trata da distribuição vetorial/tabular do cadastro público, o **OpenDelta-VHR (Desafio 2)** resolve exclusivamente a **atualização raster/cartográfica incremental das bases de referência geoespaciais** no cenário pós-NICFI.
- **Vídeos obrigatórios (upload no formulário autenticado Enap · ambos `< 165s`, `1920×1080` 30 fps H.264/AAC estéreo · 0% repetição):**
  - **Vídeo 1 — Pitch Executivo:** roteiro cronometrado em [`roteiro_video_pitch.md`](roteiro_video_pitch.md) (`2m41,7s` · `161,7s` · 6 cenas 100% editoriais/SVG + recortes reais de satélite dos 2 pilotos em BA e PA).
  - **Vídeo 2 — Demonstração do Protótipo:** roteiro cronometrado em [`roteiro_video_prototipo.md`](roteiro_video_prototipo.md) (`2m39,1s` · `159,1s` · `91,3%` tela cheia ao vivo no **Web Workbench `:8502`** + DeltaPack/PyQGIS HITL + Dossiê Visual 2 m).
- **Licença do código próprio:** **`GPL-3.0-or-later`** ([`LICENSE`](../LICENSE) — 100% compatível com o ecossistema `Rural-Environmental-Registry`, com `geo-dataset-readiness`, com o Termo de Cessão de Uso §12.5 e com os **9 indicadores do padrão UN DPGA**).

> `[PREENCHER PELO PROPONENTE: Nome completo / Razão social, CPF ou CNPJ, E-mail, Telefone, UF/Município e confirmação formal de elegibilidade conforme Cláusula 4 do Edital Enap nº 299/2026]`

---

## Resumo Executivo da Solução

Mais de **5,4 milhões de imóveis rurais** no Brasil dependem do cruzamento com bases cartográficas de referência para concluir a validação do CAR — bases cuja atualização integral hoje consome **mais de 2 anos e milhões de reais por estado** e sobrecarrega analistas ambientais estaduais (como a persona **Luana** do Briefing Oficial) com revisões manuais repetitivas.

Esse gargalo agravou-se criticamente com o **apagão pós-NICFI**: o contrato de acesso gratuito aos mosaicos **NICFI / PlanetScope encerrou-se em janeiro de 2025** e a licitação da nova fase foi **cancelada pela Noruega em setembro de 2025**. Qualquer arquitetura dependente de PlanetScope gratuito tornou-se obsoleta, enquanto alternativas baseadas em *Google Earth Engine / AlphaEarth* impõem *vendor lock-in* proprietário, super-resolução sintética (`SEN2SR`) introduz alucinações geométricas inaceitáveis para a norma **PEC-PCD**, e datasets como `FABDEM` (`CC BY-NC-SA`) ou `OmniCloudMask V1` (`CC BY-NC`) violam a licença aberta exigida para Bens Públicos Digitais (UN DPGA).

O **OpenDelta-VHR** entrega a **resposta aberta, soberana e cientificamente honesta ao apagão pós-NICFI**, já operacional e validada ao vivo em **2 imóveis CAR reais de biomas contrastantes** (**Cerrado em São Desidério/BA** e **Amazônia Legal em Moju/PA**):

1. **Cascata Multissensor Soberana em 4 Camadas (100% dados abertos, zero pixels sintéticos):**
   - **Camada 1 — Âncora & Triagem Contínua *Change-First* (`Sentinel-2 L2A 10 m`):** cobre a âncora pré-corte (`31/07/2019` CMN 5.303, `31/12/2020` EUDR ou `cutoff_date` configurável) e identifica alterações reais por `ΔNDVI`/`ΔNBR` + máscara `SCL`, evitando reprocessar o que não mudou;
   - **Camada 2 — Refinamento VHR Real (`CBERS-4A WPM L4 2 m`, INPE, CC-BY):** resposta soberana brasileira pós-NICFI com **trava programática estrita de nível `L4` ortorretificado** (rejeita `L2`/`L2B`) e **corregistro sub-pixel físico por correlação de fase FFT multi-tile** (princípio `AROSICS`) — declarando com total honestidade seu lançamento em **`20/12/2019`** e revisita nominal de **31 dias**;
   - **Camada 3 — Fallback de Nuvens Persistentes (`Sentinel-1 RTC SAR`, INPE BDC):** verificação ativa em banda-C (`Gamma0_VV` / `Gamma0_VH`) sob nuvens na Amazônia Legal; quando o óptico está obstruído, marca transparentemente `pendente_janela_optica_vhr` e **nunca inventa geometrias sob nuvem**;
   - **Camada 4 — Conector `BYO-Key` Agnóstico (STAC / COG / TMS):** interface plugável via variável de ambiente para que OEMAs, cooperativas ou programas públicos (Planet TFO, Brasil MAIS, SCCON, ortofotos estaduais) integrem licenças próprias sem *lock-in* no núcleo `GPL-3.0-or-later`.
2. **Base de 2008 Congelada (`v0` Imutável SHA-256) + Cirurgia Topológica Versionada (`v0 → v1`):** jamais reescreve análises homologadas e jamais tenta "reconstruir" 2008 com Landsat 30 m. Gera **DeltaPacks** (`.gpkg` + `.parquet` + manifesto SHA-256) com camadas separadas (`base_ref_v0_immutable`, `delta_polygons_v1`, `base_ref_v1_candidate`), **0 geometrias inválidas**, **0 sobreposições** e **0 slivers**.
3. **Auditoria ISO 19157:2013 + PEC-PCD (ET-CQDG) Honesta + Plugin PyQGIS HITL (`opendelta_hitl`) + Web Workbench:** mede e reporta **RMSE, CE90 e classe PEC-PCD como aderência posicional relativa ao referencial `Sentinel-2 L2A`** (consistência multitemporal `Classe B 1:10.000` / `Classe A 1:25.000` relativa nos dois pilotos — sem jamais falsificar `Classe A 1:10.000`, e explicitando que a **certificação cartográfica absoluta ET-CQDG 1:10.000 requer pontos de controle GNSS/IBGE (RBMC) na etapa de homologação estadual pela OEMA**), com medição de área em **`EPSG:6933`** (*WGS 84 / NSIDC EASE-Grid 2.0 Global*), compatível com `Rural-Environmental-Registry/geo-dataset-readiness`, com trilha humana encadeada por SHA-256 (`hitl_audit_log.jsonl`) e **zero decisão jurídica automatizada por OCR**.
4. **Sustentabilidade *Land-and-Expand* (alinhado à Cláusula 12 · §§12.1 e 12.5 e ao Briefing Oficial — código aberto / DPG):** núcleo `GPL-3.0-or-later` gratuito para OEMAs (economia **> 85%** frente ao remapeamento bienal tradicional) financiado por demanda privada imediata — tornando a operação autossustentável frente à ausência de compromisso de contratação pública (**Cláusula 13.2**) na janela **D-21 da CMN 5.303/2026 (`01/07/2027`)** e **D-20 da EUDR (`30/06/2027`)**: **Dossiê Visual 2 m via PIX (`R$ 299`)** pronto para ART do engenheiro florestal → conversão para o **Plano "Escudo Carteira 01/07" (`R$ 1.290/mês` MRR)**.

---

## Critério 1 — Aderência ao Desafio (Peso 2)

O Desafio 2 do InovaCAR pergunta: *como utilizar geotecnologias avançadas para automatizar, reprocessar e elevar a precisão temporal e espacial das bases geoespaciais de referência do SICAR em escala continental?* O **OpenDelta-VHR** atende ponto a ponto aos requisitos do Briefing Oficial e blindou-se contra todos os itens de **"O que NÃO Queremos"**:

1. **Resposta direta aos 3 gargalos do Briefing do Desafio 2:**
   - **Velocidade de atualização (`+5,4M` imóveis e ciclos `> 2 anos`):** o paradigma ***Change-First* (atualização incremental por delta)** substitui o remapeamento estadual completo. Em vez de refazer milhões de hectares inalterados, o motor tria apenas as áreas com mudança espectral significativa (`ΔNDVI`/`ΔNBR` + `SCL`) e aplica cirurgia topológica localizada (`(v0 \ delta) ∪ delta`) somente onde o território mudou.
   - **Alívio real para analistas estaduais (persona Luana):** entrega à analista da OEMA um pacote pronto no **QGIS (`opendelta_hitl`)** e no **Web Workbench** contendo recorte real **CBERS-4A 2 m corregistrado**, séries **Sentinel-2 2019 × 2026**, evidência **Sentinel-1 SAR** (na Amazônia), relatório **ISO 19157:2013** (`100/100`) e botão de decisão auditada com anexo de protocolo estadual — reduzindo drasticamente o tempo de conferência manual sem retirar a autoridade humana.
   - **Incorporação contínua de supressão sob postura neutra (*Do No Harm*):** cruza deltas pós-`cutoff_date` com alertas PRODES e classifica de forma estritamente factual (`evidencia_alteracao_cobertura_pos_corte_revisao_humana`), preservando a reconciliação documental estadual/federal (ASV, Termo de Compromisso, PRA/PRAD ou laudo técnico) **sem imputação automática de ilegalidade e sem decisão jurídica por OCR**.
2. **Alinhamento rigoroso à seção *"O que NÃO Queremos"* do Briefing:**
   - **Zero sobreposição ou retrabalho nas análises estaduais:** a base de referência homologada de 2008 permanece congelada como **`base_ref_v0_immutable` com hash SHA-256** (`ref_base_version_id`). O motor nunca sobrescreve polígonos validados nem corrompe a malha consolidada; qualquer atualização entra como **`base_ref_v1_candidate`** marcada `pendente_revisao_humana`, com **0 sobreposições** e **0 slivers** auditados pelo validador ISO 19157.
   - **Zero *vendor lock-in* e transferência total de tecnologia:** núcleo 100% **`GPL-3.0-or-later`** em Python/GDAL/Rasterio/Shapely/PyQGIS, com bloqueio programático em [`config.py`](../src/opendelta_vhr/config.py) (`FORBIDDEN_SOURCES`) contra **Google Earth Engine**, **AlphaEarth**, **SEN2SR**, **FABDEM (`CC BY-NC-SA`)**, **OmniCloudMask V1 (`CC BY-NC`)** e **NICFI gratuito extinto**.
   - **Zero licenciamento proprietário recorrente incompatível com o setor público:** consome catálogos STAC abertos do **INPE Brazil Data Cube** (`CBERS-4A WPM L4` CC-BY + `Sentinel-1 RTC SAR`) e **Element84 Earth Search** (`Sentinel-2 L2A`), mantendo o conector **`BYO-Key`** estritamente opcional para quem já possuir licenças comerciais próprias.
3. **Honestidade Cartográfica & Científica Absoluta (sem promessas ilusórias):**
   - Não vende *"monitoramento contínuo em 2 m"* — declara que o **`CBERS-4A WPM`** foi lançado em **`20/12/2019`** (âncora pré-`31/07/2019` é **`Sentinel-2 L2A 10 m`**) e possui **revisita nominal de 31 dias**, posicionando-o exatamente onde brilha: **atualização cirúrgica de base de referência + evidência visual 2 m para instrução técnica de regularização ambiental (PRA/PRAD) e emissão de ART**.
   - Não inventa geometrias sob nuvens tropicais (marca `pendente_janela_optica_vhr` quando nuvem local `> 25%` e aciona `Sentinel-1 RTC SAR` como alerta estrutural, reconhecendo que radar banda-C não modela micro-hidrografia sob dossel fechado).
   - Não afirma `Classe A (1:10.000)` onde os números reais medem **`Classe B (1:10.000)` / `Classe A (1:25.000)` em aderência posicional relativa ao referencial `Sentinel-2 L2A`** (consistência multitemporal) segundo a **ET-CQDG (PEC-PCD)**, explicitando que a **certificação cartográfica absoluta ET-CQDG 1:10.000 requer pontos de controle GNSS/IBGE (RBMC) na etapa de homologação estadual (OEMA)**.

---

## Critério 2 — Capacidade de Desenvolvimento (Peso 2)

A capacidade técnica é comprovada por **código aberto executável, 21 testes automatizados (`16` core em `tests/test_opendelta_core.py` + `5` API/Web Workbench em `tests/test_api_web.py`) e um piloto real ponta a ponta executado ao vivo sobre 2 imóveis CAR em biomas contrastantes**, consumindo janelas COG reais dos catálogos STAC abertos do **INPE BDC** e da **Element84** (métricas integrais e hashes em [`pilot_outputs/pilot_metrics.json`](../pilot_outputs/pilot_metrics.json)):

| Métrica Real Medida (`pilot_metrics.json`) | Piloto 1 — **Cerrado (São Desidério / BA)** | Piloto 2 — **Amazônia Legal (Moju / PA)** |
|---|---|---|
| **Imóvel CAR (real)** | `BA-2928901-5D6B5799F9B24475A042F72CC799EC03` | `PA-1504703-23D241AE20B94580974CF584DC9D2EA3` |
| **Área CAR / Módulos Fiscais / Status** | `499,60 ha` · `7,69 MF` · `AT` *(CMN 5.267 + 5.303)* | `350,02 ha` · `5,00 MF` · `AT` *(CMN 5.267 + 5.303)* |
| **Alerta PRODES pós-31/07/2019** | `156,87 ha` (`31,37%`) | `159,33 ha` (`45,53%`) |
| **Âncora `Sentinel-2 L2A (10 m)`** | `S2A_23LMF_20190704_1_L2A` (`2019-07-04` · `0,0%` nuvem local) | `S2A_22MGC_20190720_0_L2A` (`2019-07-20` · `0,01%` nuvem local) |
| **Triagem `Sentinel-2 L2A (10 m)`** | `S2B_23LMF_20260930_0_L2A` (`2026-09-30` · `0,0%` nuvem local) | `S2C_22MGC_20261031_0_L2A` (`2026-10-31` · `2,59%` nuvem local · `97,05%` válidos) |
| **VHR Real `CBERS-4A WPM L4 (2 m)`** | `CBERS4A_WPM_PCA_RGB321_20260903_204_129` (`L4-PCA-FUSED`) + `CBERS_4A_WPM_20261009_203_129_L4` (`L4`) | `CBERS4A_WPM_PCA_RGB321_20261031_211_116` (`L4-PCA-FUSED`) + `CBERS_4A_WPM_20261031_211_116_L4` (`L4`) |
| **Fallback `Sentinel-1 RTC SAR`** | Não necessário (céu limpo · `100%` válidos) | **Ativo:** `S1D_IW_RTCH_1SDV_20260729_003886_007049_3923` (`VV = -7,42 dB`, `VH = -13,51 dB`, `VH/VV = -6,09 dB`) |
| **Deslocamento Corrigido (`FFT Multi-Tile`)** | `ΔX = -0,06 m` · `ΔY = -1,41 m` (`8/9` tie-points · conf. `1,00`) | **`ΔX = +0,12 m` · `ΔY = +9,24 m`** (`9/9` tie-points · conf. `1,00`) |
| **RMSE Radial / CE90 / PEC-PCD Relativa (`S2 L2A`)** | **`2,99 m` (`2,987 m`) / `4,53 m` · `Classe B (1:10.000)` · `Classe A (1:25.000)` *(relativa ao S2 L2A)*** | **`2,17 m` (`2,165 m`) / `3,29 m` · `Classe B (1:10.000)` · `Classe A (1:25.000)` *(relativa ao S2 L2A)*** |
| **Delta `v1` Detectado** | **`153,27 ha`** (`4` pol. — **`97,7%` de aderência** ao PRODES) | **`279,53 ha`** (`3` pol. — inclui variação fenológica/pastagem sob `v0` envelope total; ver nota técnica abaixo) |
| **ISO 19157:2013 + Domínio SICAR AD** | **`100,0 / 100` · `APROVADO_PARA_FILA_HITL`** (`0` inválidas · `0` overlaps · `0` slivers · erro área `0,0153%`) | **`100,0 / 100` · `APROVADO_COM_RESSALVA_NUVEM_SAR`** (`0` inválidas · `0` overlaps · `0` slivers · erro área `0,1495%`) |
| **Hashes Criptográficos (`v0` / `.gpkg` / HTML)** | `v0: 04cdd138...` · `gpkg: a04cb580...` · `html: c3d7a350...` | `v0: ce23b762...` · `gpkg: d98da7fc...` · `html: a76f9ce6...` |

> **Nota metrológica (PEC-PCD relativo vs. absoluto) e análise fenológica de Moju/PA:**
> - **Aderência posicional relativa (`Sentinel-2 L2A`):** o RMSE/CE90 obtido (`2,99 m` em São Desidério/BA e `2,17 m` em Moju/PA) mede **aderência posicional relativa ao referencial `Sentinel-2 L2A` (consistência multitemporal PEC-PCD Classe B 1:10.000 / Classe A 1:25.000 relativa)**; a **certificação cartográfica absoluta ET-CQDG 1:10.000 requer pontos de controle GNSS/IBGE (RBMC) na etapa de homologação estadual (OEMA)**.
> - **Divergência fenológica em Moju/PA (`279,53 ha` vs. `159,33 ha` PRODES):** no piloto de Moju/PA — cujo `v0` de teste corresponde ao envelope total do imóvel — a diferença entre o delta espectral (`279,53 ha`, comparando julho vs. outubro seco) e o alerta PRODES (`159,33 ha`) inclui variação fenológica/pastagem já aberta dentro do perímetro. Isso evidencia tecnicamente por que a **máscara real multi-classe `v0` estadual (vegetação nativa vs. área consolidada)** elimina falsos positivos em produção e justifica o plano de **matriz de confusão completa (`Precision/Recall/F1/IoU` em 50 cenas nos 6 biomas + cena amazônica `> 70%` nuvem para `Δγ0` SAR bitemporal)** na Fase 2.

- **Arquitetura modular já entregue (`src/opendelta_vhr/`):**
  - `config.py` (presets `cutoff_date` DPG, política `FORBIDDEN_SOURCES`, contrato `BYOKeyProviderConfig`);
  - `stac.py` (cliente STAC Element84 + INPE BDC, **trava estrita `CBERS-4A L4`** rejeitando `L1/L2/L2B` e leitura eficiente por janelas COG);
  - `coregister.py` (correlação de fase FFT sub-pixel multi-tile princípio `AROSICS` — desloca apenas a origem afim do `GeoTransform`, **zero reamostragem sintética** — + classificador honesto **PEC-PCD / ET-CQDG**);
  - `delta_engine.py` (detecção *Change-First* `ΔNDVI`/`ΔNBR` + máscara `SCL`, congelamento `v0` SHA-256, cirurgia topológica `(v0 \ delta) ∪ delta` sem slivers e exportação **DeltaPack** GeoPackage + GeoParquet);
  - `iso19157.py` (auditoria automatizada **ISO 19157:2013 + ET-CQDG**, alinhada ao modelo conceitual de `Rural-Environmental-Registry/geo-dataset-readiness`);
  - `dossier.py` (gerador de **Dossiê Visual 2 m** HTML/PDF autocontido com PNGs embutidos em base64 + selo SHA-256);
  - `qgis_plugin/opendelta_hitl/` (**Plugin PyQGIS HITL** nativo para QGIS 3.28+ com carga automática do DeltaPack + GeoTIFF 2 m corregistrado e cadeia criptográfica `hitl_audit_log.jsonl`) + **Web Workbench interativo (`:8502`)** para inspeção visual em slider 2 m, fila HITL e configuração `BYO-Key`/DPG.
- **Verificação automatizada (`tests/test_opendelta_core.py` + `tests/test_api_web.py`):** **21 testes automatizados** (`16` core em `tests/test_opendelta_core.py` + `5` API/Web Workbench em `tests/test_api_web.py`) cobrindo bloqueio de fontes proibidas, resolução de credenciais `BYO-Key`, rejeição de cenas CBERS-4A não-L4 (5 casos parametrizados), limite temporal pré-lançamento (`20/12/2019`), recuperação de deslocamento sub-pixel, proteção contra nuvem persistente (`pendente_janela_optica_vhr`), imutabilidade de `v0`, auditoria ISO 19157, neutralidade *Do No Harm* / anti-OCR no dossiê, integridade da cadeia SHA-256 do log HITL, rotas FastAPI/Web Workbench `:8502` e validação integral dos artefatos reais gerados em `pilot_outputs/`.

### Identificação da Equipe e Disponibilidade (Preenchimento Obrigatório pelo Proponente)

> `[PREENCHER PELO PROPONENTE — Equipe e Governança (Desafio 2):]`
> - **Nome(s) e Papéis na Equipe:** `[PREENCHER: nome completo, função em sensoriamento remoto/geoprocessamento/produto e papel na aceleração]`
> - **Formação Acadêmica:** `[PREENCHER: graduação/pós-graduação relevante]`
> - **Experiência Comprovável:** `[PREENCHER: anos de experiência e entregas anteriores em geoinformática, pipelines de satélite, PyQGIS, cartografia digital ou sistemas públicos]`
> - **Disponibilidade para a Fase 2 (Aceleração):** `[PREENCHER: confirmar disponibilidade ≥ 60% de dedicação ou carga horária exigida no Edital Enap nº 299/2026]`
> - **Repositório Público (GitHub):** https://github.com/urielcontardi/opendelta-vhr *(público · licença `GPL-3.0-or-later`)*

---

## Critério 3 — Criatividade e Inovação (Peso 1)

Enquanto abordagens convencionais insistem em dois caminhos igualmente frágeis — contratar mosaicos comerciais fechados sob *lock-in* ou aplicar redes generativas (`SEN2SR`) que fabricam detalhes inexistentes em documentos com impacto jurídico — o **OpenDelta-VHR** inova em **cinco pilares originais**:

1. **Pioneirismo Soberano Pós-NICFI com Corregistro Sub-Pixel Físico:** transforma o **`CBERS-4A WPM L4 (2 m)`** do INPE em ativo operacional auditável para o CAR ao corrigir automaticamente desvios geométricos reais entre cenas — como o deslocamento de **`+9,24 m` detectado e corrigido em Moju/PA**, derrubando o erro para **RMSE `2,17 m`** (**aderência posicional relativa `Classe B 1:10.000` / `Classe A 1:25.000` ao referencial `Sentinel-2 L2A`**, com certificação absoluta ET-CQDG 1:10.000 vinculada a pontos GNSS/IBGE RBMC na homologação OEMA) sem gerar um único pixel sintético.
2. **Paradigma *Change-First* com Imutabilidade Criptográfica de 2008 (`v0 → v1`):** trata a base de referência geoespacial como um repositório versionado com hash **SHA-256**. A referência de `22/07/2008` (`v0`) jamais é reescrita; apenas os polígonos alterados pós-corte passam por cirurgia topológica limpa, preservando 100% do trabalho histórico das OEMAs.
3. **Arquitetura Multissensor Honesta sob Nuvens Tropicais:** integra automaticamente `Sentinel-1 RTC SAR` do INPE BDC na Amazônia Legal (`VV = -7,42 dB`, `VH = -13,51 dB` em Moju/PA) e aplica a trava `pendente_janela_optica_vhr` quando nuvens obstruem o óptico — rompendo com a prática perigosa de "forçar" vetores sobre cenas nubladas.
4. **Controle de Qualidade ISO 19157:2013 + *Human-in-the-Loop* (PyQGIS + Web Workbench) com Cadeia SHA-256:** em vez de prometer automação cega ou decisões jurídicas via OCR, acopla validação automática de topologia, domínio `SICAR AD` e **PEC-PCD** diretamente à fila de revisão humana da analista estadual, registrando cada aprovação, rejeição ou protocolo estadual em cadeia criptográfica verificável (`hitl_audit_log.jsonl`).
5. **Conector `BYO-Key` Agnóstico + Motor *Counter-Positioning* no Mercado Privado:** mantém o núcleo `GPL-3.0-or-later` 100% independente de fornecedor, permitindo plugar chaves estaduais/privadas via STAC/COG/TMS quando disponíveis, ao mesmo tempo em que entrega o **Dossiê Visual 2 m** pronto para subsidiar a **ART do engenheiro florestal** e o **laudo técnico de sensoriamento remoto** previsto na **Resolução CMN nº 5.303/2026**.

---

## Critério 4 — Potencial de Escala (Peso 1)

O **OpenDelta-VHR** foi arquitetado para escalar tanto **em escala continental nas 27 UFs brasileiras** quanto **internacionalmente como Bem Público Digital (UN DPGA)**:

- **Escala Continental Sem GPU e Sem Download de Cenas Inteiras:** graças à leitura seletiva por janelas **COG (*Cloud-Optimized GeoTIFF*)** via STAC aberto (Element84 + INPE BDC), cálculo métrico de áreas na projeção equivalente global **`EPSG:6933`** (*WGS 84 / NSIDC EASE-Grid 2.0 Global*) e ao filtro ***Change-First***, o pipeline processa apenas o recorte do imóvel/polígono alterado em **CPU convencional** (sem GPU cara). Em vez de reprocessar `850 milhões de hectares` a cada ciclo bienal, uma OEMA atualiza prioritariamente apenas os imóveis com sinal real de mudança espectral ou triagem de falsos positivos cartográficos — escalando paralelamente por lotes municipais ou estaduais em nuvem pública ou *on-premises*.
- **Escala Institucional Federativa (27 OEMAs + Integração SICAR/QGIS):** os entregáveis usam padrões abertos universais (**OGC GeoPackage**, **GeoParquet**, **GeoTIFF COG**, **STAC**, **ISO 19157:2013** e **PyQGIS 3.28+**), encaixando-se sem fricção tanto na rotina de desktop QGIS das OEMAs quanto no ecossistema `Rural-Environmental-Registry/geo-dataset-readiness`.
- **Escala Global como Bem Público Digital (`UN DPGA`):** diferente de soluções presas à data de `22/07/2008` do Código Florestal brasileiro, o `OpenDelta-VHR` parametriza nativamente **`cutoff_date`** e **`jurisdiction_code`** (`config.py`):
  - `2019-07-31` (`BR-SICAR` · **CMN 5.193/2024 & CMN 5.303/2026**);
  - `2020-12-31` (`EUDR` · **Regulamento UE 2025/2650**, aplicável a qualquer país produtor tropical de café, cacau, soja, borracha, palma, madeira e pecuária);
  - Qualquer data ISO customizada (`CO-RURAL`, `PE-MIDAGRI`, `ID-KPH`, países da Bacia Amazônica, Bacia do Congo e Sudeste Asiático — todos cobertos por `Sentinel-2`, `Sentinel-1` e, na América Latina/África/Ásia, pelas passagens globais do **CBERS-4A**).
  - Cumpre estruturalmente os **9 indicadores do padrão UN DPGA** (ODS 13/15, licença `GPL-3.0-or-later`, propriedade clara, independência de plataforma sem GEE/AlphaEarth/FABDEM/OmniCloudMask V1, documentação aberta, privacidade sem PII, *Do No Harm* sem OCR decisório, padrões abertos OGC/STAC/ISO 19157 e dados abertos CC-BY).

---

## Critério 5 — Viabilidade Financeira (Peso 1)

O **OpenDelta-VHR** combina **economia superior a 85% para governos estaduais** com um **modelo comercial *Land-and-Expand* imediato no setor privado**, 100% alinhado à **Cláusula 12 (§§12.1 e 12.5)** e ao **Briefing Oficial (código aberto / DPG)** sob licença **`GPL-3.0-or-later`**, e desenhado para ser autossustentável diante da **ausência de compromisso de contratação pelo poder público (Cláusula 13.2)** (detalhamento completo em [`tco.md`](tco.md)):

- **TCO Piloto OEMA Transparente e Economia > 85% ([`tco.md`](tco.md)):**
  - Segundo o Briefing Oficial do Desafio 2, o remapeamento tradicional de bases estaduais consome **mais de 2 anos e milhões de reais** (`R$ 2,0M` a `R$ 8,0M+` por ciclo estadual).
  - Um **piloto estadual anual do OpenDelta-VHR** (instância CPU `8 vCPU / 32 GiB` sem GPU, `500 GB` storage S3 para DeltaPacks/GeoTIFFs 2 m/dossiês, `150 GB/mês` egress, observabilidade, `60 h` implantação + `20 h/mês` operação + reserva técnica de `10%`) tem **TCO de referência de `R$ 66.792` no Ano 1** (`R$ 51.720/ano` recorrente antes da reserva; `R$ 56.892/ano` com reserva de 10% — **economia superior a 85% a 93%** frente ao remapeamento integral tradicional, com **R$ 0 de licença de software** e **R$ 0 de assinatura de imagem** no núcleo aberto INPE/Sentinel).
- **Motor Comercial Privado Imediato — *Land-and-Expand* e *Counter-Positioning* (Alinhado à Cláusula 12 · §§12.1/12.5 e autossustentável frente à Cláusula 13.2):**
  - **O gatilho regulatório inescapável (D-21 no Demoday de `10/06/2027`):** quando bloqueadores e bureaus de conformidade (*Agrotools, Niceplanet, Serasa* ou sinalizações do *Serpro AB+S*) acendem **luz vermelha** de crédito ou exportação sob a **CMN 5.303/2026** (`04/01/2027` `> 15 MF`; **`01/07/2027` `> 4–15 MF` — 21 dias após o Demoday!**), **CMN 5.267/2025 (`> 300 ha`)** ou **EUDR PME (`30/06/2027` — 20 dias após o Demoday!)**, a norma exige **prova técnica de sensoriamento remoto** ou documentação de regularização. O bloqueador apenas acende o sinal vermelho — **não entrega a evidência cartográfica 2 m auditável de que engenheiros florestais, agrônomos e consultorias ambientais precisam para instrução técnica de regularização ambiental (PRA/PRAD), triagem de falsos positivos cartográficos e emissão de ART em conformidade com CMN 5.303 e EUDR**.
  - **Porta de entrada sem fricção (*Land*):** engenheiros florestais, agrônomos e consultorias ambientais pagam **`R$ 299` via PIX** pelo **Dossiê Visual 2 m** hospedado (recortes `CBERS-4A 2 m` corregistrados + `Sentinel-2 2019 × atual` + `Sentinel-1 SAR` + `DeltaPack .gpkg` + relatório `ISO 19157 / PEC-PCD` SHA-256), pronto para **instrução técnica de regularização ambiental (PRA/PRAD), triagem de falsos positivos cartográficos e emissão de ART em conformidade com CMN 5.303 e EUDR**.
  - **Expansão recorrente (*Expand*):** escritórios com carteira recorrente convertem para o **Plano "Escudo Carteira 01/07" (`R$ 1.290/mês` MRR)** — monitoramento trimestral/por evento de carteira, geração em lote de dossiês 2 m, histórico versionado `v0 → vn`, conector `BYO-Key` opcional e suporte técnico especializado — além de **ACT → CPSI estadual** (LC 182/2021) para implantação do plugin PyQGIS HITL em OEMAs.
  - **Unit Economics Realistas ([`tco.md`](tco.md)):** margem bruta de infraestrutura **~88–92%** (sem GPU, janelas COG sob demanda); margem operacional consolidada de **58% a 66%**; **ponto de equilíbrio (*breakeven*) com apenas `24` escritórios/consultorias** no Plano "Escudo Carteira 01/07" (`24 × R$ 1.290 = R$ 30.960/mês` MRR, acelerado pelo funil orgânico do Dossiê PIX `R$ 299`).

---

## Plano de Validação nos 90 Dias de Fase 2 (`08/03/2027` a `10/06/2027`)

Chegar ao **Demoday (`10/06/2027` — D-20 da EUDR PME e D-21 da CMN 5.303 `> 4–15 MF`)** com validação de campo pública, privada e internacional:

1. **Piloto Institucional com 1 OEMA Estadual (ACT Técnico Gratuito):** instalar o **Plugin PyQGIS HITL (`opendelta_hitl`)** e o **Web Workbench** em um núcleo estadual de análise do CAR, mensurando tempo real de revisão humana por imóvel em `50` a `100` polígonos com alerta PRODES pós-2019 e aferindo a aderência ao fluxo de `geo-dataset-readiness`.
2. **Tração Comercial Imediata (*Land-and-Expand* Pré-01/07):** rodar campanhas direcionadas a **engenheiros florestais, agrônomos e consultorias ambientais** com carteiras na faixa `> 4–15 MF` e `> 300 ha` (Cerrado e Amazônia Legal) voltadas à instrução técnica de regularização ambiental (PRA/PRAD), triagem de falsos positivos cartográficos e emissão de ART em conformidade com CMN 5.303 e EUDR, validando conversão real do **Dossiê Visual 2 m (`R$ 299` PIX)** para o **Plano "Escudo Carteira 01/07" (`R$ 1.290/mês`)** com meta de **15–30 dossiês pagos** e **3–5 contratos/LOIs recorrentes** antes do Demoday.
3. **Evolução de Engenharia Cartográfica, Matriz de Confusão & Integração `BYO-Key`:** validar em campo um provedor `BYO-Key` estadual/comercial (ex.: ortofoto estadual ou Brasil MAIS/SCCON via credencial do parceiro) lado a lado com o `CBERS-4A WPM L4`, executar validação com máscara multi-classe `v0` estadual (vegetação nativa vs. área consolidada), publicar a **matriz de confusão completa (`Precision/Recall/F1/IoU`) e benchmark PEC-PCD sobre `50` cenas reais nos 6 biomas brasileiros** (incluindo aferição absoluta com pontos de controle **GNSS/IBGE — RBMC** na OEMA parceira e **cena amazônica `> 70%` nuvem para validação de `Δγ0` SAR bitemporal**).
4. **Portabilidade Global UN DPGA:** executar um **3º piloto real fora do Brasil** (ex.: América Latina tropical com `cutoff_date = 2020-12-31` EUDR sobre `CBERS-4A` + `Sentinel-2` + `Sentinel-1`) e preparar a documentação bilíngue para candidatura ao **Digital Public Goods Registry (UN DPGA)**.

---

*Referências técnicas auditáveis no pacote de submissão: [`tco.md`](tco.md) · [`ficha_evidencias_e_pendencias.md`](ficha_evidencias_e_pendencias.md) · [`fontes_e_checklist.md`](fontes_e_checklist.md) · [`roteiro_video_pitch.md`](roteiro_video_pitch.md) · [`roteiro_video_prototipo.md`](roteiro_video_prototipo.md) · [`pilot_outputs/pilot_metrics.json`](../pilot_outputs/pilot_metrics.json).*
