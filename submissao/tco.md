# TCO OEMA, Unit Economics e Modelo *Land-and-Expand* — OpenDelta-VHR

**Data-base: 28/12/2026 · Valores em BRL nominais · Horizonte: 12 meses.**  
Este documento detalha: (1) o **TCO transparente de um piloto estadual (OEMA)** do **OpenDelta-VHR** (Desafio 2 · Cláusula 4.4) comparado ao custo tradicional de remapeamento bienal; (2) a arquitetura de **sustentabilidade *Land-and-Expand*** 100% alinhada à **Cláusula 12 (§§12.1 e 12.5)** e ao **Briefing Oficial (código aberto / DPG)** sob licença **`GPL-3.0-or-later`**, e autossustentável frente à ausência de compromisso de contratação pública (**Cláusula 13.2**); e (3) os **Unit Economics privados realistas** alavancados pela convergência regulatória de **2027 (CMN 5.267, CMN 5.303 e EUDR)**. Valores unitários são hipóteses transparentes de planejamento — não constituem cotação vinculante nem economia faturada em produção estadual — e serão aferidos em piloto autorizado na Fase 2.

---

## 1. TCO de Referência do Piloto Estadual (OEMA — Ano 1)

- **Escopo operacional:** implantação do motor `OpenDelta-VHR` (`CLI` + `Web Workbench :8502` + `Plugin PyQGIS HITL opendelta_hitl`) em uma OEMA estadual para atualização incremental (*Change-First*) de bases de referência de **até 5.000 imóveis/ano prioritários** (alertas PRODES pós-`31/07/2019`, sobreposições críticas, processos de regularização ambiental PRA/PRAD ou triagem de falsos positivos cartográficos), consumindo janelas COG dos catálogos STAC abertos do **INPE BDC** (`CBERS-4A WPM L4 2 m` + `Sentinel-1 RTC SAR`) e **Element84** (`Sentinel-2 L2A 10 m`).
- **Zero custo de GPU, zero licença de software e zero assinatura obrigatória de imagens:** o corregistro sub-pixel por correlação de fase FFT (`AROSICS`-style), a cirurgia topológica `v0 → v1` (`Shapely/GeoPandas`), a auditoria `ISO 19157:2013` e a geração de dossiês HTML/PDF rodam integralmente em **CPU convencional**. Nenhuma dependência de Google Earth Engine, AlphaEarth, `SEN2SR`, `FABDEM` (`CC BY-NC-SA`) ou do programa gratuito NICFI/PlanetScope (encerrado em jan/2025 e cancelado em set/2025).
- **Conector `BYO-Key` opcional:** caso a OEMA já disponha de convênio/licença própria (Brasil MAIS, SCCON, Planet TFO ou ortofoto estadual), a chave entra por variável de ambiente sem adicionar custo de licenciamento ao núcleo `OpenDelta-VHR`.

| Item | Premissa de Planejamento (Piloto OEMA · 5.000 imóveis/ano) | Mensal (R$) | Implantação (R$) |
|---|---|---:|---:|
| Servidor de processamento + Workbench | 1 × 8 vCPU / 32 GiB RAM (**sem GPU** · processamento COG/FFT/Shapely) | 960 | — |
| Armazenamento S3/Objeto + backup | 500 GB-mês × R$ 0,22/GB-mês (DeltaPacks `.gpkg`, GeoTIFFs 2 m corregistrados, dossiês e `hitl_audit_log.jsonl`) | 110 | — |
| Tráfego de saída (egress) | 150 GB/mês × R$ 0,60/GB (downloads de DeltaPacks e GeoTIFFs para estações QGIS da OEMA) | 90 | — |
| Monitoramento, logs e auditoria | Retenção de logs de execução, alertas de STAC e integridade SHA-256 | 150 | — |
| Licenças de software e imagens base | Núcleo `GPL-3.0-or-later` + INPE BDC (`CBERS-4A L4` CC-BY / `S1 RTC`) + `Sentinel-2 L2A` | 0 | 0 |
| Operação, curadoria e suporte N2 | 20 h/mês × R$ 150/h (acompanhamento STAC, suporte aos analistas QGIS HITL e manutenção) | 3.000 | — |
| Implantação, integração e capacitação | 60 h × R$ 150/h (deploy on-prem/nuvem, instalação do plugin PyQGIS HITL, treinamento da equipe da OEMA e documentação) | — | 9.000 |
| **Subtotal** | Custos fixos e variáveis do piloto estadual | **4.310** | **9.000** |

### Consolidação Financeira (Piloto OEMA)

- **Subtotal mensal anualizado (`12 × R$ 4.310`):** **`R$ 51.720`**
- **Implantação inicial (`60 h × R$ 150/h`):** **`R$ 9.000`**
- **Subtotal Ano 1 (antes da reserva):** **`R$ 60.720`**
- **Reserva técnica (10% sobre o subtotal):** **`R$ 6.072`**
- **TCO total de referência — Ano 1:** **`R$ 66.792`**
- **Ano recorrente equivalente (sem nova implantação):** **`R$ 51.720/ano`** (`R$ 4.310/mês`, antes de reserva/reajustes; **`R$ 56.892/ano`** com reserva técnica de 10%)

### Comparativo Econômico — Atualização Incremental *Change-First* vs. Remapeamento Estadual Tradicional

Segundo o **Briefing Oficial do Desafio 2 (InovaCAR)**, a elaboração/atualização convencional de bases cartográficas estaduais de referência envolve **milhões de reais** e **mais de 2 anos** até ficar disponível para análise no SICAR.

| Cenário de Referência (Estado Médio Brasileiro) | Investimento Típico (Ciclo de 24 Meses) | Prazo de Disponibilização | Impacto na Base 2008 (`v0`) | Economia Estimada do Piloto OpenDelta-VHR |
|---|---:|---|---|---:|
| **Remapeamento Estadual Integral Tradicional** *(contratação de mosaico comercial + fotointerpretação integral de todo o território)* | `R$ 2.000.000` a `R$ 8.000.000+` *(faixa típica de editais estaduais de mapeamento de referência)* | **`> 24 meses`** *(Briefing Oficial D2)* | Risco de retrabalho e conflito com análises já homologadas | Baseline |
| **OpenDelta-VHR — Piloto OEMA (`24 meses` = Ano 1 + Ano 2 recorrente c/ reserva 10%)** | **`R$ 123.684`** (`R$ 66.792` Ano 1 + `R$ 56.892` Ano 2) | **Semanas** (atualização contínua *Change-First* em janelas de 31 dias CBERS-4A / 5 dias S2) | **Base 2008 `v0` congelada (SHA-256)** — zero retrabalho | **`> 93%`** *(conservadoramente **`> 85%`** mesmo incluindo horas internas da equipe estadual ou eventual licença `BYO-Key`)* |

> **Nota de rigor orçamentário:** em infraestrutura governamental já existente (ex.: datacenter da OEMA ou nuvem estadual), deve-se contabilizar o custo de oportunidade da capacidade consumida — nunca imputar custo zero. Em escala plena estadual (`50.000+` imóveis/ano), a adição de `2` workers CPU extras (`+R$ 1.920/mês`) e `+2 TB` S3 (`+R$ 440/mês`) mantém o custo anual ainda abaixo de `R$ 95 mil`, preservando economia **> 85%** frente ao modelo tradicional.

---

## 2. Evidências Técnicas Medidas (Piloto Real em 2 Biomas)

Os custos ultrabaixos acima decorrem diretamente da arquitetura já executada em [`pilot_outputs/pilot_metrics.json`](../pilot_outputs/pilot_metrics.json):

- **Janelas COG enxutas (sem baixar cenas inteiras de vários GB):** o conjunto completo de artefatos gerados por imóvel — GeoTIFF `CBERS-4A 2 m` corregistrado (`8,33 MB` em BA; `9,27 MB` em PA), `DeltaPack .gpkg` (`221 KB` em BA; `279 KB` em PA), `GeoParquet` (`34 KB` em BA; `51 KB` em PA), 4–5 recortes PNG e **Dossiê Visual 2 m HTML autocontido** (`3,16 MB` em BA; `4,57 MB` em PA) — soma apenas **`~13 MB` a `~17 MB` por imóvel auditado**.
- **Precisão real sem GPU nem pixels sintéticos:** em **São Desidério/BA**, o delta detectado (`153,27 ha`) atingiu **`97,7%` de aderência** ao PRODES (`156,87 ha`) com **RMSE `2,99 m`** (`Classe B 1:10.000` / `Classe A 1:25.000`) e **ISO 19157 `100/100`**. Em **Moju/PA**, o corregistro FFT em CPU corrigiu **`+9,24 m`** reais de deslocamento para **RMSE `2,17 m`**, acionou automaticamente **`Sentinel-1 RTC SAR`** sob nuvem cúmulus (`VV = -7,42 dB`) e alcançou **ISO 19157 `100/100`**.

---

## 3. Modelo de Negócio *Land-and-Expand* (Alinhado à Cláusula 12 · §§12.1/12.5 e Autossustentável frente à Cláusula 13.2)

O **OpenDelta-VHR** concilia integralmente a diretriz de código aberto e Bem Público Digital da **Cláusula 12 (§§12.1 e 12.5) e do Briefing Oficial (código aberto / DPG)** com a **ausência de compromisso de contratação pelo poder público (Cláusula 13.2)**, usando um **motor comercial privado imediato (*Counter-Positioning*)** acoplado a um **núcleo público 100% `GPL-3.0-or-later`**:

### 3.1 O *Counter-Positioning* no Mercado Privado (Por que Pagar Agora?)

- **O que os incumbents e bloqueadores fazem (*Agrotools, Niceplanet, Serasa, bureaus bancários e sinalizações do Serpro AB+S*):** cruzam o CAR contra alertas PRODES e acendem a **luz vermelha** de impedimento de crédito ou exportação. Eles lucram vendendo monitoramento corporativo para bancos e tradings — **não entregam a evidência visual 2 m auditável de que engenheiros florestais, agrônomos e consultorias ambientais precisam para instrução técnica de regularização ambiental (PRA/PRAD), triagem de falsos positivos cartográficos, instrução de Termo de Compromisso Ambiental e emissão de ART / laudo técnico de sensoriamento remoto em conformidade com CMN 5.303 e EUDR**.
- **A janela regulatória explosiva logo após o Demoday (`10/06/2027`):**
  - **`01/03/2026` (já vigente):** **CMN nº 5.267/2025 (MCR 2-7)** exige monitoramento remoto contínuo para operações de crédito `> 300 ha`;
  - **`04/01/2027` (vigente na Fase 1):** **CMN nº 5.303/2026** dispara a trava PRODES pós-`31/07/2019` para imóveis **`> 15 MF`** — prevendo expressamente **laudo técnico de sensoriamento remoto** e **Termo de Compromisso Ambiental** como válvulas de regularização;
  - **`30/06/2027` (`D-20` no Demoday!):** **EUDR (Reg. UE 2025/2650)** entra em vigor para micro e pequenas empresas exportadoras;
  - **`01/07/2027` (`D-21` no Demoday!):** **CMN nº 5.303/2026** dispara a trava PRODES para **imóveis médios (`> 4 a 15 MF`)** — faixa exata dos dois imóveis do nosso piloto (`7,69 MF` em BA e `5,00 MF` em PA!).

### 3.2 Escada de Receita (*Land-and-Expand*) Sem Fechar o Código Aberto

| Camada / Oferta | Público-Alvo | Preço de Referência | Relação com o Núcleo `GPL-3.0-or-later` |
|---|---|---|---|
| **0. Núcleo Público DPG** | MGI, SFB, 27 OEMAs estaduais, universidades e países tropicais (UN DPGA) | **`R$ 0`** *(100% código aberto)* | Motor integral (cascata STAC 4 sensores, corregistro FFT, cirurgia `v0 → v1`, validador ISO 19157, Plugin PyQGIS HITL e Web Workbench) livre e auditável — total aderência à Cláusula 12 (§§12.1 e 12.5) e ao Briefing Oficial (código aberto / DPG). |
| **1. *LAND* — Dossiê Visual 2 m via PIX** *(autoatendimento sob demanda)* | **Engenheiros florestais, agrônomos e consultorias ambientais** para instrução técnica de regularização ambiental (PRA/PRAD), triagem de falsos positivos cartográficos e emissão de ART em conformidade com CMN 5.303 e EUDR | **`R$ 299`** por imóvel *(pagamento instantâneo PIX)* | Serviço hospedado pronto em minutos: recortes `CBERS-4A 2 m` corregistrados + `Sentinel-2 2019 × atual` + `Sentinel-1 SAR` (se Amazônia) + `DeltaPack .gpkg` + relatório `ISO 19157 / PEC-PCD` SHA-256 — **pronto para instrução técnica de PRA/PRAD, triagem de falsos positivos cartográficos e emissão de ART em conformidade com CMN 5.303 e EUDR**. |
| **2. *EXPAND* — Plano "Escudo Carteira 01/07"** *(MRR recorrente)* | Escritórios de engenharia ambiental/agrária, consultorias PRA, correspondentes bancários e cooperativas com carteiras `> 4–15 MF` e `> 300 ha` | **`R$ 1.290 / mês`** *(MRR · até 10 dossiês 2 m/mês + triagem contínua S2 de até 100 imóveis + histórico `v0 → vn` + conector `BYO-Key`)* | Operação gerenciada multi-imóvel, alertas automáticos quando uma janela limpa `CBERS-4A L4` (31 dias) fica disponível sobre imóveis da carteira, SLA de suporte técnico e gestão de protocolos estaduais. |
| **3. Escala Institucional — ACT → CPSI Estadual** *(2º sem/2027)* | OEMAs estaduais e consórcios intermunicipais | **ACT piloto gratuito** → **CPSI** (LC 182/2021) de suporte/implantação | Implantação assistida do plugin PyQGIS HITL, integração de ortofotos estaduais via `BYO-Key`, capacitação de analistas e suporte SLA (modelo Red Hat sobre software livre). |

---

## 4. Unit Economics Privados Realistas (Janela 2027)

Separamos rigorosamente a **margem de infraestrutura cloud** da **margem operacional consolidada** (que inclui suporte técnico agronômico/geoespacial, manutenção de conectores STAC, impostos e aquisição comercial):

| Indicador Financeiro | Premissa Realista (`OpenDelta-VHR`) | Fundamentação Técnica / Operacional |
|---|---|---|
| **Custo Direto de Infraestrutura por Dossiê 2 m** | **`~R$ 2,80` a `R$ 5,50`** *(CPU + COG I/O + storage `~17 MB` + taxa PIX ~1%)* | Sem GPU, sem API de LLM e sem taxa de licenciamento de satélite no núcleo aberto (`INPE BDC` + `Element84`). |
| **Margem Bruta de Infraestrutura (Dossiê PIX `R$ 299` / MRR `R$ 1.290`)** | **`~88% – 92%`** | Mesmo processando 10 dossiês completos + triagem S2 de 100 imóveis/mês por assinante, o custo computacional mensal por *tenant* permanece abaixo de `R$ 120`. |
| **Margem Operacional Consolidada** | **`58% – 66%`** | Após deduzir impostos (~11–15% Simples/Lucro Presumido), suporte técnico especializado a engenheiros florestais, agrônomos e consultorias ambientais, manutenção de conectores STAC/INPE e CAC digital/parcerias. |
| **Contribuição Operacional Líquida — Dossiê PIX (`R$ 299`)** | **`~R$ 175 – R$ 197`** por dossiê avulso | Gera caixa positivo desde o **Dia 1** e financia o CAC do funil de conversão para o plano mensal. |
| **Contribuição Operacional Líquida — Plano "Escudo Carteira 01/07" (`R$ 1.290/mês`)** | **`~R$ 748 – R$ 851 / mês`** por escritório assinante | Cobertura de custos fixos de equipe enxuta de engenharia geoespacial, produto e suporte (`~R$ 18.000 – R$ 20.000/mês`). |
| **Ponto de Equilíbrio (*Breakeven*)** | **`24` escritórios/consultorias** no Plano `R$ 1.290/mês` *(ou **`18` assinantes + `25` Dossiês PIX/mês**)* | `24 × R$ 1.290 = R$ 30.960/mês` de MRR (`~R$ 18,0k–20,4k/mês` de margem operacional) — **100% autossustentável** sem depender de contratos governamentais lentos nem de rodadas dilutivas. |

### Sensibilidade e Alavanca de Conversão nos 90 Dias de Fase 2 (`08/03` a `10/06/2027`)

- **Conversão natural *Land-and-Expand*:** um escritório de engenharia florestal, agronomia ou consultoria ambiental que contrata **1 Dossiê Visual 2 m (`R$ 299` no PIX)** para instrução técnica de regularização ambiental (PRA/PRAD), triagem de falsos positivos cartográficos e emissão de ART em conformidade com a **CMN 5.303** ou **EUDR** rapidamente identifica **5 a 40 imóveis semelhantes** na própria carteira às vésperas de **`01/07/2027` (`> 4–15 MF`)** — tornando a migração para o **Plano "Escudo Carteira 01/07" (`R$ 1.290/mês`)** economicamente óbvia (a partir de 5 imóveis/mês o plano sai mais barato que compras avulsas, com monitoramento contínuo incluso).
- **Alinhamento integral à Cláusula 12 (§§12.1 e 12.5), ao Briefing Oficial (DPG) e à Cláusula 13.2:** caso uma OEMA ou consultoria queira baixar o código `GPL-3.0-or-later` em [https://github.com/urielcontardi/opendelta-vhr](https://github.com/urielcontardi/opendelta-vhr) e rodar gratuitamente na própria infraestrutura, tem pleno direito legal e técnico de fazê-lo. Como a **Cláusula 13.2** estabelece ausência de compromisso de contratação pública, o modelo *Land-and-Expand* garante autossustentabilidade privada via **velocidade de entrega, infraestrutura pronta, monitoramento automatizado de janelas CBERS-4A e suporte técnico especializado**.

---

## 5. Métricas Financeiras e Operacionais a Aferir na Fase 2

1. **Na OEMA parceira (ACT piloto):** tempo médio de revisão humana por imóvel (antes vs. depois do Plugin PyQGIS HITL), consumo real de CPU/RAM/storage por 100 imóveis e taxa de reaproveitamento de `base_ref_v0_immutable` sem retrabalho.
2. **No motor privado (*Land-and-Expand*):** custo real de nuvem por dossiê 2 m gerado, taxa de conversão **PIX `R$ 299` → MRR `R$ 1.290/mês`**, tempo médio de preparação da ART pelo engenheiro florestal parceiro e churn mensal pós-`01/07/2027`.
