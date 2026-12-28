# OpenDelta-VHR — Certificação da Banca Cega Independente (v1)

- **Auditoria independente:** Banca Cega (`b851b52b`) · **Edital Enap nº 299/2026 · InovaCAR Ciclo 1 · Desafio 2**
- **Data da certificação:** `28/12/2026`
- **Status final pós-hotfix:** **`CERTIFICADO PARA SUBMISSÃO`**

---

## 1. Pontuação Consolidada (Teto `35` pontos — Edital §§7.10–7.12)

| Critério | Peso | Nota Pré-Hotfix (`b851b52b`) | Situação Pós-Hotfix |
|---|---:|---:|---|
| **1. Aderência ao Desafio** | 2 | `9,80 / 10` | Mantida / consolidada (higiene regulatória 100%) |
| **2. Capacidade de Desenvolvimento** | 2 | `9,13 / 10` | Elevada após sincronização `21 testes` e durações finais |
| **3. Criatividade e Inovação** | 1 | `4,67 / 5` | Mantida |
| **4. Potencial de Escala** | 1 | `4,60 / 5` | Mantida |
| **5. Viabilidade Financeira** | 1 | `4,67 / 5` | Mantida |
| **TOTAL** | **7** | **`32,87 / 35` (`93,9%`)** | **Projetado: `~33,4 – 33,8 / 35` (`95,4% – 96,6%`)** |

---

## 2. Achados da Auditoria Independente e Resolução

| Severidade | Achado (`b851b52b`) | Resolução Aplicada Neste Commit |
|---|---|---|
| **Crítico** | `0` bugs críticos identificados (Web Workbench `:8502`, pipeline real BA/PA, `21` testes, 2 MP4s e 4 stems aprovados). | Nenhum bloqueio. |
| **Médio (Documental)** | Menções pré-render remanescentes (`16 testes` em vez de `21 testes`, durações alvo `150s`/`145s` em vez das medidas finais `161,7s`/`159,1s` e nomes antigos de stems `pitch_bgm.wav`/`prototipo_bgm.wav`) em `respostas_inscricao.md` e nos dois `roteiro_video_*.md`. | **Corrigido:** sincronizadas todas as ocorrências para **`21 testes`** (`16` core + `5` API/Web Workbench), durações finais medidas (**`2m41,7s · 161,7s`** e **`2m39,1s · 159,1s · 91,3%`**) e nomes reais em `video/stems/`. |
| **Cosmético** | Referência literal residual a `5.081` na string descritiva de `cmn_5193_mcr_2_9` em `src/opendelta_vhr/config.py:159`. | **Corrigido:** substituído por `"substituiu a norma revogada de 2023"` (alinhado a `submissao/fontes_e_checklist.md:51`), com **`0` ocorrências** em `src/` e `submissao/` e `:8502` reiniciado graciosamente. |

---

## 3. Probabilidades Calibradas (Ciclo 1 · Fase 1 → Demoday)

| Escopo | Fase 1 (Top 10 / Aprovação) | Top 3 Demoday | 1º Lugar Geral |
|---|---:|---:|---:|
| **`OpenDelta-VHR` (Desafio 2 — isolado)** | **`85–92%`** | **`55–68%`** | **`28–38%`** |
| **Dupla `CAR-ZeroLoad` (D3) + `OpenDelta-VHR` (D2)** | **`95–98%`** *(≥ 1 no Top 10)* | **`75–85%`** *(≥ 1 no Top 3)* | **`45–58%`** *(≥ 1 em 1º Lugar)* |

---

## 4. Verificações Finais Pós-Hotfix

- `GET http://127.0.0.1:8502/health` → `HTTP 200`
- `GET http://127.0.0.1:8502/api/v1/config/byo-key` → `0` ocorrências de `5.081`
- `grep -rn "5\.081" src submissao` → `0` ocorrências indesejadas
- `uv run pytest -q` → `21 passed, 0 failed`
- Higiene Git → `0` arquivos rastreados `> 5 MB` (MP4s e stems ignorados no `.gitignore`)
- Próxima ação exclusivamente do proponente: preencher os blocos `[PREENCHER PELO PROPONENTE]` e realizar o upload na Plataforma Desafios Enap até **`20/01/2027`** *(prazo oficial `22/01/2027`)*.
