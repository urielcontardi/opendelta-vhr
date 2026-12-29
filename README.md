# OpenDelta-VHR

[![License: GPL-3.0-or-later](https://img.shields.io/badge/License-GPL--3.0--or--later-166534.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-1E40AF.svg)](pyproject.toml)
[![Demo](https://img.shields.io/badge/Demo-opendelta.contardi.dev-166534.svg)](https://opendelta.contardi.dev/)

Motor aberto para atualização incremental de bases geoespaciais do CAR em 2 metros (`CBERS-4A WPM L4`, `Sentinel-2 L2A` e `Sentinel-1 RTC SAR`). Compara imagens reais de satélite, recorta apenas o que mudou após a data de corte e preserva a referência original de 2008 (`v0`) sem reescrever análises homologadas.

Demo ao vivo: **[https://opendelta.contardi.dev/](https://opendelta.contardi.dev/)**

## Para quem serve

Feito para analistas ambientais de órgãos estaduais (OEMAs), equipes de geoprocessamento e auditores que precisam revisar alterações de cobertura do solo em alta resolução após o encerramento do programa NICFI/PlanetScope — entregando relatórios visuais em 2 m, GeoPackages prontos para QGIS e uma trilha de decisão humana auditável.

## Como funciona

1. **Triagem contínua (`Sentinel-2 L2A · 10 m`):** compara a imagem pré-corte (ex.: `31/07/2019` ou `31/12/2020`, configurável) com a cena recente usando `ΔNDVI`/`ΔNBR` e máscara de nuvens `SCL` para isolar apenas áreas candidatas.
2. **Evidência real em 2 metros (`CBERS-4A WPM L4`):** busca cenas ortorretificadas (`L4`) do INPE, realinha sub-pixel sobre a âncora Sentinel-2 via correlação de fase FFT multi-tile e mede o erro relativo (`RMSE`/`CE90`).
3. **Fallback sob nuvens (`Sentinel-1 RTC SAR`):** quando a cena óptica está bloqueada por nuvens persistentes, impede a geração de polígonos ópticos e usa radar banda-C (`Δγ0 VV/VH`) para triagem estrutural.
4. **Atualização incremental e revisão humana (`v0 → v1`):** congela a base original `v0` com hash `SHA-256`, gera um `DeltaPack` (`.gpkg`, `.parquet` e relatório HTML/PDF) validado em ISO 19157 e registra pareceres humanos na interface web ou no plugin QGIS em log encadeado por `SHA-256`.

Para órgãos com licenças próprias (Planet TFO, Brasil M.A.I.S./SCCON ou ortofotos estaduais), o conector `BYO-Key` (`STAC`, `COG` ou `TMS`) injeta fontes externas por variável de ambiente sem alterar o núcleo `GPL-3.0`.

## Quick Start

Requer Python 3.11+ e [`uv`](https://docs.astral.sh/uv/):

```bash
# 1. Instalar dependências
uv sync --extra dev

# 2. Subir o comparador web e API local (http://127.0.0.1:8502)
uv run uvicorn opendelta_vhr.api.main:app --host 127.0.0.1 --port 8502

# 3. Rodar a suíte de testes
uv run pytest -q

# 4. Consultar imagens STAC ao vivo para qualquer bounding box WGS84
uv run opendelta-vhr probe-stac --bbox -45.2846 -12.9526 -45.2397 -12.9319 --cutoff-date 2019-07-31

# 5. Reproduzir o piloto real nos 6 biomas brasileiros + ensaio SAR sob nuvem
uv run python scripts/run_pilot_2m.py
```

**Plugin QGIS (`opendelta_hitl`):** crie um link simbólico de `src/opendelta_vhr/qgis_plugin/opendelta_hitl` em `~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/opendelta_hitl` e ative **OpenDelta-VHR HITL Reviewer** no QGIS 3.28+ para abrir `deltapack_*_v1.gpkg`, carregar automaticamente o GeoTIFF 2 m corregistrado e gravar pareceres em `hitl_audit_log.jsonl`.

## Validação nos 6 biomas brasileiros

Piloto executado com `uv run python scripts/run_pilot_2m.py` sobre 6 imóveis CAR reais (1 por bioma) com alertas INPE PRODES pós-31/07/2019, avaliados em projeção equivalente global `EPSG:6933`:

| Bioma · Município/UF | Área / PRODES / Δv1 | Precision / Recall | F1 / IoU | RMSE rel. (S2) · PEC-PCD | ISO 19157 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Cerrado** · São Desidério/BA | `499,6` / `156,9` / `151,6 ha` | `98,6%` / `95,2%` | `96,9%` / `93,9%` | `2,99 m` · Classe B 1:10k | `100/100` |
| **Amazônia** · Moju/PA *(Radar)* | `350,0` / `111,4` / `278,5 ha` | `38,4%` / `95,9%` | `54,8%` / `37,7%` | `2,17 m` · Classe B 1:10k | `100/100` |
| **Mata Atlântica** · Encruzilhada/BA | `379,9` / `204,6` / `194,8 ha` | `73,5%` / `70,0%` | `71,7%` / `55,9%` | `4,12 m` · Classe C 1:10k | `100/100` |
| **Caatinga** · Santa Quitéria/CE | `387,9` / `197,0` / `200,5 ha` | `58,7%` / `59,8%` | `59,2%` / `42,1%` | `2,62 m` · Classe B 1:10k | `100/100` |
| **Pantanal** · Corumbá/MS | `549,6` / `316,2` / `108,4 ha` | `85,8%` / `29,4%` | `43,8%` / `28,1%` | `2,21 m` · Classe B 1:10k | `100/100` |
| **Pampa** · São Gabriel/RS | `456,5` / `178,5` / `254,3 ha` | `22,2%` / `31,7%` | `26,1%` / `15,0%` | `5,70 m` · Classe D 1:10k | `100/100` |
| **Agregado (`N = 6`)** | `2.623,7` / `1.164,7` / `1.188,1 ha` | `56,1%` / `57,2%` | `56,7%` / `39,5%` | `3,30 m` (média rel. S2) | `6/6 · 100` |

- **Alinhamento relativo vs. absoluto:** o `RMSE` (`2,17 m` a `5,70 m`, média `3,30 m`) mede consistência multitemporal relativa ao `Sentinel-2 L2A`; certificação cartográfica absoluta ET-CQDG 1:10.000 requer pontos de controle GNSS/IBGE (RBMC) na homologação estadual.
- **Trava sob nuvens (Amazônia):** em cena real de Moju/PA com `91,3%` de nuvem (`100%` máscara `SCL` local), o motor bloqueou a geração óptica (`0` polígonos fabricados) e mediu queda estrutural bitemporal em `Sentinel-1A RTC` (`Δγ0 VH -1,93 dB`, `Δγ0 VV -2,05 dB` dentro do PRODES).
- **Biomas abertos e sazonais:** em Pampa, Pantanal e pastagens sob `v0` de envelope total, a variação fenológica reduz a precisão bruta — reforçando o ganho da máscara estadual `v0` multi-classe (vegetação nativa vs. área consolidada) em produção.

## Estrutura e documentação

- `src/opendelta_vhr/` — motor STAC, corregistro FFT, cirurgia topológica `v0 → v1`, validador ISO 19157, benchmark PRODES/SAR, API FastAPI, SPA web e plugin PyQGIS (`qgis_plugin/opendelta_hitl/`).
- `pilot_outputs/` — métricas reais (`pilot_metrics.json`), relatórios HTML em 2 m (`dossier_piloto.html`), PNGs e GeoPackages versionados dos 6 biomas.
- `docs/` — certificação metrológica e notas técnicas ([`docs/banca_cega_certificacao_v1.md`](docs/banca_cega_certificacao_v1.md)).
- `submissao/` — documentação institucional, TCO, checklist de fontes e respostas técnicas ([`submissao/respostas_inscricao.md`](submissao/respostas_inscricao.md), [`submissao/tco.md`](submissao/tco.md), [`submissao/fontes_e_checklist.md`](submissao/fontes_e_checklist.md)).

## Licença

Distribuído sob a licença [`GNU GPL-3.0-or-later`](LICENSE).
Consulte o arquivo `LICENSE` para os termos completos de uso, modificação e redistribuição.
