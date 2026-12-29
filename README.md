<div align="center">

# OpenDelta-VHR

**Compare imagens gratuitas de satélite em 2 metros e radar para atualizar mapas do CAR — preservando intacta a base original de 2008.**

**[Abrir Demo ao Vivo](https://opendelta.contardi.dev/)** · **[Guia Técnico & Instalação](docs/TECHNICAL.md)** · **[Plugin QGIS](docs/TECHNICAL.md#plugin-qgis-opendelta_hitl)** · [`GPL-3.0-or-later`](LICENSE)

<a href="https://opendelta.contardi.dev/">
  <img src="docs/assets/opendelta-hero.png" alt="OpenDelta-VHR — Comparador visual 2 metros no piloto Cerrado (São Desidério/BA) com antes e depois, limites do imóvel e resumo da mudança" width="100%" />
</a>

<sub><em>Comparador ao vivo em São Desidério/BA: triagem de 2019 (10 m) lado a lado com imagem real gratuita de 2026 em 2 metros, contornos alinhados e resumo pronto para revisão.</em></sub>

</div>

---

## O que resolve na prática

- **Imagens reais em 2 metros sem assinatura comercial:** substitui programas pagos ou encerrados por cenas públicas e gratuitas do satélite CBERS-4A, realinhadas automaticamente sobre a imagem anterior para conferência visual nítida.
- **Radar que atravessa nuvens persistentes:** quando o céu está fechado na Amazônia ou em épocas chuvosas, o sistema bloqueia alertas duvidosos e exibe o radar para apontar mudanças reais sob a cobertura de nuvens.
- **Atualiza só o que mudou, sem apagar 2008:** recorta apenas as novas alterações após a data de corte e mantém intacto o mapa original de referência, evitando refazer análises já aprovadas.
- **Decisão sempre humana e auditável:** entrega relatório pronto para imprimir, mapa editável no QGIS e histórico protegido por assinatura digital — sem decisões jurídicas automatizadas.

---

## Radar sob nuvem e revisão humana

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="https://opendelta.contardi.dev/"><img src="docs/assets/opendelta-sar.png" alt="Modo Radar sob nuvem na Amazônia (Moju/PA) comparando imagem óptica 2 metros com radar Sentinel-1" width="100%" /></a><br />
      <strong>Radar sob nuvem (Amazônia · Moju/PA)</strong><br />
      <sub>Compara a cena óptica em 2 m com o radar Sentinel-1 para revelar alterações mesmo sob cobertura persistente de nuvens.</sub>
    </td>
    <td width="50%" valign="top">
      <a href="https://opendelta.contardi.dev/"><img src="docs/assets/opendelta-revisao.png" alt="Tela de Revisão e Parecer humano com histórico auditável e assinatura digital" width="100%" /></a><br />
      <strong>Revisão humana e trilha auditável</strong><br />
      <sub>Analistas confirmam, rejeitam ou vinculam protocolos estaduais a cada área detectada, gravando cada parecer em histórico verificável.</sub>
    </td>
  </tr>
</table>

---

## Para equipes técnicas e OEMAs

- **[Guia Técnico, Quick Start, Plugin QGIS e Benchmark nos 6 Biomas](docs/TECHNICAL.md)** — instalação local, API, conector para licenças próprias, plugin QGIS e resultados completos nos 6 biomas brasileiros.
- **[Relatório Interativo dos Pilotos](pilot_outputs/dossier_piloto.html)** — dossiê visual consolidado dos 6 imóveis reais avaliados.
- **[Documentação do Desafio](submissao/respostas_inscricao.md)** — arquitetura institucional, custos e respostas técnicas completas.

---

## Licença

Distribuído sob **GNU General Public License v3.0 ou posterior (`GPL-3.0-or-later`)**.
Consulte [`LICENSE`](LICENSE) para os termos completos de uso, modificação e redistribuição.
