# OpenDelta-VHR — Guia Técnico, Instalação & Benchmark

Documentação técnica completa do **OpenDelta-VHR** (`GPL-3.0-or-later`) — motor aberto para atualização incremental de bases geoespaciais do CAR em 2 metros (`CBERS-4A WPM L4`, `Sentinel-2 L2A` e `Sentinel-1 RTC SAR`), preservando imutável a referência original de 2008 (`v0`).

- **Voltar ao cartão de visita:** [`README.md`](../README.md)
- **Demo ao vivo:** [https://opendelta.contardi.dev/](https://opendelta.contardi.dev/)

---

## Como funciona a cascata técnica

1. **Triagem contínua (`Sentinel-2 L2A · 10 m`):** compara a imagem pré-corte (ex.: `31/07/2019` para CMN 5.303 ou `31/12/2020` para EUDR, parametrizável) com a cena recente usando `ΔNDVI`/`ΔNBR` e máscara de nuvens `SCL` para isolar apenas áreas candidatas.
2. **Evidência real em 2 metros (`CBERS-4A WPM L4`):** busca cenas ortorretificadas (`L4`) do INPE (CC-BY, resposta aberta pós-NICFI), realinha sub-pixel sobre a âncora Sentinel-2 via correlação de fase FFT multi-tile e mede o erro relativo (`RMSE` / `CE90`).
3. **Fallback sob nuvens (`Sentinel-1 RTC SAR`):** quando a cena óptica está bloqueada por nuvens persistentes, impede a fabricação de polígonos ópticos e usa radar banda-C (`Δγ0 VV/VH`) para triagem estrutural.
4. **Cirurgia topológica incremental e revisão humana (`v0 → v1`):** congela a base original `v0` com hash `SHA-256`, gera um `DeltaPack` (`.gpkg`, `.parquet` e dossiê HTML/PDF) validado em ISO 19157 e registra pareceres humanos na interface web ou no plugin QGIS em log encadeado por `SHA-256` (sem decisão jurídica automatizada por OCR).

---

## Quick Start

Requer **Python `>= 3.11`** e [`uv`](https://docs.astral.sh/uv/):

```bash
# 1. Instalar dependências (runtime + testes)
uv sync --extra dev

# 2. Subir o comparador web e API local (http://127.0.0.1:8502)
uv run uvicorn opendelta_vhr.api.main:app --host 127.0.0.1 --port 8502

# 3. Rodar a suíte de testes automatizados
uv run pytest -q

# 4. Consultar imagens STAC ao vivo para qualquer bounding box WGS84
uv run opendelta-vhr probe-stac \
  --bbox -45.2846 -12.9526 -45.2397 -12.9319 \
  --cutoff-date 2019-07-31

# 5. Reproduzir o piloto real nos 6 biomas brasileiros + ensaio SAR sob nuvem
uv run python scripts/run_pilot_2m.py
```

Com o servidor local ativo, acesse:

- `http://127.0.0.1:8502/` — interface web (`Comparador 2m`, `Revisão & Parecer`, `Qualidade & Integração`)
- `http://127.0.0.1:8502/docs` — documentação OpenAPI interativa
- `http://127.0.0.1:8502/health` — verificação de saúde do serviço

---

## Plugin QGIS (`opendelta_hitl`)

O plugin PyQGIS **OpenDelta-VHR HITL Reviewer** (compatível com **QGIS 3.28+**) permite que analistas estaduais (OEMAs) abram um `DeltaPack` diretamente no QGIS, inspecionem o GeoTIFF 2 m corregistrado sobre os vetores `v0` e `Δv1` e registrem pareceres técnicos auditáveis sem sair da estação GIS.

### Instalação local (Linux)

```bash
mkdir -p ~/.local/share/QGIS/QGIS3/profiles/default/python/plugins
ln -s "$(pwd)/src/opendelta_vhr/qgis_plugin/opendelta_hitl" \
  ~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/opendelta_hitl
```

### Fluxo no QGIS

1. Abra o QGIS 3.28+ e ative **OpenDelta-VHR HITL Reviewer** em *Complementos → Gerenciar e Instalar Complementos*.
2. Selecione um `deltapack_*_v1.gpkg` gerado pelo pipeline (por exemplo em `pilot_outputs/`).
3. O plugin carrega automaticamente as camadas vetoriais (`v0`, `delta_v1`, `prodes`) e o raster GeoTIFF 2 m corregistrado correspondente.
4. Registre o parecer humano (aprovar, rejeitar ou vincular protocolo estadual OEMA), gravando a decisão em `hitl_audit_log.jsonl` com encadeamento criptográfico `SHA-256`.

---

## Validação nos 6 biomas brasileiros

Piloto executado com `uv run python scripts/run_pilot_2m.py` sobre **6 imóveis CAR reais** (1 por bioma) com alertas INPE PRODES pós-`31/07/2019`, avaliados em projeção equivalente global `EPSG:6933`:

| Bioma · Município/UF | Área / PRODES / Δv1 | Precision / Recall | F1 / IoU | RMSE rel. (S2) · PEC-PCD | ISO 19157 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Cerrado** · São Desidério/BA | `499,6` / `156,9` / `151,6 ha` | `98,6%` / `95,2%` | `96,9%` / `93,9%` | `2,99 m` · Classe B 1:10k | `100/100` |
| **Amazônia** · Moju/PA *(Radar)* | `350,0` / `111,4` / `278,5 ha` | `38,4%` / `95,9%` | `54,8%` / `37,7%` | `2,17 m` · Classe B 1:10k | `100/100` |
| **Mata Atlântica** · Encruzilhada/BA | `379,9` / `204,6` / `194,8 ha` | `73,5%` / `70,0%` | `71,7%` / `55,9%` | `4,12 m` · Classe C 1:10k | `100/100` |
| **Caatinga** · Santa Quitéria/CE | `387,9` / `197,0` / `200,5 ha` | `58,7%` / `59,8%` | `59,2%` / `42,1%` | `2,62 m` · Classe B 1:10k | `100/100` |
| **Pantanal** · Corumbá/MS | `549,6` / `316,2` / `108,4 ha` | `85,8%` / `29,4%` | `43,8%` / `28,1%` | `2,21 m` · Classe B 1:10k | `100/100` |
| **Pampa** · São Gabriel/RS | `456,5` / `178,5` / `254,3 ha` | `22,2%` / `31,7%` | `26,1%` / `15,0%` | `5,70 m` · Classe D 1:10k | `100/100` |
| **Agregado (`N = 6`)** | `2.623,7` / `1.164,7` / `1.188,1 ha` | `56,1%` / `57,2%` | `56,7%` / `39,5%` | `3,30 m` (média rel. S2) | `6/6 · 100` |

### Notas metrológicas e limites operacionais

- **Alinhamento relativo vs. certificação absoluta (PEC-PCD / GNSS):** o `RMSE` reportado (`2,17 m` a `5,70 m`, média `3,30 m`) mede consistência multitemporal relativa à âncora `Sentinel-2 L2A`; a certificação cartográfica absoluta ET-CQDG 1:10.000 requer pontos de controle GNSS/IBGE (RBMC) na etapa de homologação estadual.
- **Trava sob nuvens persistentes (Amazônia):** em cena óptica real de Moju/PA com `91,3%` de cobertura de nuvens (`100%` máscara `SCL` local sobre o imóvel), o motor bloqueou a geração óptica (`0` polígonos fabricados) e mediu queda estrutural bitemporal em `Sentinel-1A RTC` (`Δγ0 VH -1,93 dB`, `Δγ0 VV -2,05 dB` dentro do recorte PRODES).
- **Biomas abertos e sazonais:** em Pampa, Pantanal e áreas de pastagem avaliadas sob `v0` de envelope total do imóvel, a variação fenológica reduz a precisão bruta — reforçando o ganho de operar em produção sobre a máscara estadual `v0` multi-classe (vegetação nativa vs. área consolidada em 2008).

---

## Integração `BYO-Key` (`STAC` / `COG` / `TMS`)

Para órgãos estaduais ou equipes com licenças comerciais/institucionais próprias (**Planet TFO**, **Brasil M.A.I.S./SCCON** ou **ortofotos estaduais**), o conector agnóstico `BYOKeyProviderConfig` (`src/opendelta_vhr/config.py`) permite acoplar provedores via `STAC`, `COG` ou `TMS` exclusivamente por variável de ambiente, sem chaves hardcoded e sem alterar o núcleo `GPL-3.0-or-later`.

- Inspeção dos templates e datas de corte parametrizáveis (`2019-07-31`, `2020-12-31` ou customizada): `GET /api/v1/config/byo-key`
- **Guardrails DPG / científicos:** fontes proprietárias com lock-in ou licenças não-comerciais incompatíveis (como GEE, super-resolução generativa com pixels sintéticos ou datasets `CC BY-NC`) são explicitamente vedadas no núcleo aberto.

---

## API FastAPI e Arquitetura

Principais endpoints expostos por `opendelta_vhr.api.main:app`:

- `GET /health` — status e metadados do serviço.
- `GET /api/v1/pilots` e `GET /api/v1/pilots/{pilot_id}` — metadados, cenas STAC, vetores alinhados e histórico HITL dos 6 pilotos.
- `GET /api/v1/benchmark` — métricas consolidadas dos 6 biomas e validação SAR sob nuvem.
- `GET /api/v1/pilots/{pilot_id}/dossier` — dossiê visual 2 m imprimível (HTML/PDF).
- `GET /api/v1/pilots/{pilot_id}/gpkg` — download do `DeltaPack` GeoPackage versionado (`v0` + `Δv1`).
- `GET /api/v1/hitl/log` e `POST /api/v1/hitl/decision` — consulta e registro de parecer humano encadeado por `SHA-256`.
- `GET /api/v1/config/byo-key` — templates `BYO-Key` e parâmetros regulatórios de data de corte.

### Estrutura do repositório

- [`src/opendelta_vhr/`](../src/opendelta_vhr/) — motor STAC (`stac.py`), corregistro FFT (`coregister.py`), cirurgia topológica `v0 → v1` (`delta_engine.py`), validador ISO 19157 (`iso19157.py`), benchmark PRODES/SAR (`benchmark.py`), gerador de dossiê (`dossier.py`), API FastAPI (`api/main.py`), SPA web (`web/`) e plugin PyQGIS (`qgis_plugin/opendelta_hitl/`).
- [`scripts/run_pilot_2m.py`](../scripts/run_pilot_2m.py) — pipeline reproduzível dos 6 biomas + validação SAR sob nuvem.
- [`tests/`](../tests/) — suíte `pytest` (core geoespacial, topologia, ISO 19157, trilha `SHA-256` e API/Web Workbench).
- [`pilot_outputs/`](../pilot_outputs/) — métricas consolidadas (`pilot_metrics.json`), dossiê interativo (`dossier_piloto.html`), PNGs e GeoPackages versionados dos 6 biomas.
- [`docs/`](./) — certificação metrológica independente ([`banca_cega_certificacao_v1.md`](banca_cega_certificacao_v1.md)) e ativos visuais ([`assets/`](assets/)).
- [`submissao/`](../submissao/) — documentação institucional e técnica completa ([`respostas_inscricao.md`](../submissao/respostas_inscricao.md), [`tco.md`](../submissao/tco.md), [`fontes_e_checklist.md`](../submissao/fontes_e_checklist.md), [`ficha_evidencias_e_pendencias.md`](../submissao/ficha_evidencias_e_pendencias.md)).

---

## Licença

Distribuído sob **GNU General Public License v3.0 ou posterior (`GPL-3.0-or-later`)** — consulte [`LICENSE`](../LICENSE).
