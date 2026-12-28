# SPDX-License-Identifier: GPL-3.0-or-later
"""Gera narrações neurais pt-BR (edge-tts pt-BR-AntonioNeural), BGM estéreo ambiental,
stems voice_only.wav e timelines sincronizados (public/timeline_pitch.json e
public/timeline_prototipo.json) para os 2 vídeos oficiais do OpenDelta-VHR (Desafio 2).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import re
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any

import edge_tts
import imageio_ffmpeg
import numpy as np

VIDEO_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = VIDEO_DIR / "public"
STEMS_DIR = VIDEO_DIR / "stems"
PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
STEMS_DIR.mkdir(parents=True, exist_ok=True)

VOICE = "pt-BR-AntonioNeural"
FPS = 30

# ==============================================================================
# VÍDEO 1 — PITCH EXECUTIVO (100% editorial SVG + imagens reais de satélite)
# ZERO captura da UI do Web Workbench (0% sobreposição com Vídeo 2).
# Blindagem factual 100%: pós-NICFI (enc. jan/2025, canc. set/2025), CBERS-4A L4 2m
# (20/12/2019, 31d), 0 SEN2SR, 0 GEE/AlphaEarth, 0 FABDEM, 0 OmniCloudMask V1, 0 OCR.
# ==============================================================================
PITCH_SCENES: list[dict[str, Any]] = [
    {
        "id": "V1_01_apagao_pos_nicfi",
        "chapter": "01 · Apagão Pós-NICFI",
        "title": "Resposta Soberana Pós-NICFI · +5,4M Imóveis no CAR",
        "pad_after_s": 0.50,
        "spoken_text": (
            "Em janeiro de dois mil e vinte e cinco encerrou o Planet gratuito do NÍKIFI — "
            "e em setembro a Noruega cancelou a nova licitação. "
            "Enquanto isso, mais de cinco vírgula quatro milhões de imóveis dependem de bases estaduais "
            "que levam mais de dois anos e milhões de reais para atualizar. "
            "Para o Desafio Dois, criamos o OpenDelta Vê Agá Érre: a resposta aberta e soberana pós-NÍKIFI."
        ),
        "caption_text": (
            "Apagão Pós-NICFI: PlanetScope gratuito encerrou em jan/2025 e a licitação foi cancelada em set/2025. "
            "+5,4M imóveis dependem de bases estaduais (> 2 anos e milhões de reais). "
            "Apresentamos o OpenDelta-VHR (InovaCAR · Desafio 2)."
        ),
    },
    {
        "id": "V1_02_cascata_4_sensores",
        "chapter": "02 · Cascata 4 Sensores",
        "title": "Sentinel-2 L2A · CBERS-4A WPM L4 (2 m) · Sentinel-1 SAR · BYO-Key",
        "pad_after_s": 0.50,
        "spoken_text": (
            "Sem caixas-pretas nem pixels sintéticos, operamos uma cascata aberta de quatro sensores. "
            "O Sentinel Dois ancora julho de dois mil e dezenove e filtra onde houve mudança. "
            "Entra o Cébers quatro A Éle quatro de dois metros reais do INPE com corregistro sub-pixel físico — "
            "lançado em dezembro de dois mil e dezenove, com revisita de trinta e um dias. "
            "Sob nuvens entra o radar Sentinel Um És-A-Érre; e qualquer órgão pluga chaves via Bê Ípsilon Ó Key."
        ),
        "caption_text": (
            "Cascata 4 Sensores (0 GEE · 0 SEN2SR · 0 FABDEM): S2 L2A 10 m (âncora 31/07/2019) → "
            "CBERS-4A WPM L4 2 m (INPE · pós-20/12/2019 · revisita 31 d) + corregistro FFT → "
            "Sentinel-1 RTC SAR → conector BYO-Key (STAC/COG/TMS)."
        ),
    },
    {
        "id": "V1_03_resultados_ba_pa",
        "chapter": "03 · Pilotos Reais (BA & PA)",
        "title": "São Desidério/BA (97,7% PRODES) × Moju/PA (+9,24 m + SAR)",
        "pad_after_s": 0.55,
        "spoken_text": (
            "Validamos ao vivo em dois imóveis reais. "
            "Em São Desidério, na Bahia, detectamos cento e cinquenta e três vírgula vinte e sete hectares — "
            "noventa e sete vírgula sete por cento de aderência ao PRODES — com erro radial de dois vírgula noventa e nove metros. "
            "Em Moju, no Pará, corrigimos nove vírgula vinte e quatro metros reais para erro de dois vírgula dezessete metros, "
            "com radar Sentinel Um És-A-Érre sob nuvens. "
            "Nos dois biomas: Pê Équi Pê Cê Dê Classe B um para dez mil, Classe A um para vinte e cinco mil e Íso dezenove mil cento e cinquenta e sete cem em cem."
        ),
        "caption_text": (
            "Piloto Real 2 Biomas (pilot_metrics.json): São Desidério/BA — 153,27 ha (97,7% PRODES), RMSE 2,99 m · "
            "Moju/PA — correção +9,24 m → RMSE 2,17 m + Sentinel-1 SAR (-7,42 dB) sob nuvem · "
            "Ambos: PEC-PCD Classe B (1:10.000) / Classe A (1:25.000) · ISO 19157: 100/100."
        ),
    },
    {
        "id": "V1_04_cirurgia_v0_hitl",
        "chapter": "04 · Cirurgia v0→v1 & PyQGIS HITL",
        "title": "Base 2008 Imutável SHA-256 · DeltaPack v1 · Zero OCR · UN DPGA",
        "pad_after_s": 0.50,
        "spoken_text": (
            "Para evitar retrabalho estadual, congelamos a base de dois mil e oito como versão zero imutável com hash criptográfico. "
            "O motor aplica cirurgia topológica apenas nos polígonos alterados e entrega o DeltaPack ao nosso plugin Pái Quê Gis — "
            "com revisão humana em cadeia SHA duzentos e cinquenta e seis e zero decisão jurídica por Ó Cê Érre. "
            "Com data de corte configurável, escala globalmente como Bem Público Digital."
        ),
        "caption_text": (
            "Base 2008 congelada (v0 imutável SHA-256) → cirurgia topológica v1 (0 overlaps · 0 slivers) → "
            "Plugin PyQGIS HITL (cadeia SHA-256 · ZERO decisão jurídica por OCR) + cutoff_date configurável (CMN 5.303 · EUDR · UN DPGA)."
        ),
    },
    {
        "id": "V1_05_land_expand_tco",
        "chapter": "05 · Land-and-Expand D-21 & TCO",
        "title": "Dossiê 2 m PIX (R$ 299) → Escudo Carteira (R$ 1.290/mês) · TCO R$ 66,8 mil",
        "pad_after_s": 0.50,
        "spoken_text": (
            "O núcleo em Gê Pê Éle três é gratuito para OEMAs e S-F-B, com TCO piloto estadual de sessenta e seis mil e oitocentos reais — "
            "economia acima de oitenta e cinco por cento. "
            "Já a receita privada acelera logo após o Demodêi de dez de junho de dois mil e vinte e sete, "
            "com a Ê U Dê Érre em trinta de junho e a Sê Éme Éne cinco mil trezentos e três em primeiro de julho: "
            "consultorias compram o Dossiê Visual dois metros por duzentos e noventa e nove reais no PIX — pronto para A Érre Tê — "
            "e convertem no plano Escudo Carteira de mil duzentos e noventa reais por mês, com equilíbrio em vinte e quatro escritórios."
        ),
        "caption_text": (
            "Núcleo GPL-3.0-or-later (R$ 0 OEMA/SFB) · TCO Piloto OEMA R$ 66,8 mil Ano 1 (> 85% economia). "
            "Demoday 10/06/2027 → D-20 EUDR (30/06) + D-21 CMN 5.303 (01/07): "
            "Dossiê Visual 2 m PIX (R$ 299, pronto p/ ART) → Escudo Carteira (R$ 1.290/mês MRR · breakeven 24 escritórios)."
        ),
    },
    {
        "id": "V1_06_cta_ponte_prototipo",
        "chapter": "06 · Código Aberto & Ponte ao Protótipo",
        "title": "GPL-3.0-or-later · 21 Testes · Plano 90 Dias · Vídeo do Protótipo",
        "pad_after_s": 0.65,
        "spoken_text": (
            "OpenDelta Vê Agá Érre: código aberto pós-NÍKIFI, vinte e um testes automatizados e rigor cartográfico sem pixels sintéticos. "
            "Na Fase Dois, implantaremos numa OEMA e validaremos a tração pré-primeiro de julho. "
            "No vídeo do Protótipo, veja o Workbench dois metros, o radar És-A-Érre e a fila Agá I Tê Éle rodando ao vivo."
        ),
        "caption_text": (
            "OpenDelta-VHR · GPL-3.0-or-later · 21 testes · Pós-NICFI soberano · "
            "Fase 2: ACT OEMA no QGIS + tração D-21 + UN DPGA. "
            "▶ No Vídeo do Protótipo, veja o Web Workbench 2 m, Sentinel-1 SAR e Fila HITL ao vivo!"
        ),
    },
]

# ==============================================================================
# VÍDEO 2 — PROTÓTIPO TÉCNICO AO VIVO (~92% tela cheia no Web Workbench :8502)
# ZERO repetição de cenas do Vídeo 1.
# ==============================================================================
PROTOTIPO_SCENES: list[dict[str, Any]] = [
    {
        "id": "V2_01_abertura",
        "chapter": "01 · Demonstração ao Vivo",
        "title": "OpenDelta-VHR · Web Workbench Cartográfico 2 m (:8502)",
        "min_duration_s": 5.0,
        "pad_after_s": 0.35,
        "spoken_text": (
            "Esta é a demonstração técnica ao vivo do OpenDelta Vê Agá Érre no Web Workbench."
        ),
        "caption_text": (
            "OpenDelta-VHR · Demonstração técnica ao vivo no Web Workbench (:8502 · InovaCAR Desafio 2)."
        ),
    },
    {
        "id": "V2_02_slider_ba_cerrado",
        "chapter": "02 · Comparador 2 m · São Desidério/BA",
        "title": "S2 2019 × S2 2026 × CBERS-4A WPM L4 (2 m) · RMSE 2,99 m · 97,7% PRODES",
        "pad_after_s": 0.85,
        "spoken_text": (
            "Começamos em São Desidério, no Cerrado baiano, num imóvel real de quatrocentos e noventa e nove vírgula sessenta hectares. "
            "Arrastando o slider entre Sentinel Dois de julho de dois mil e dezenove e dois mil e vinte e seis, surge a abertura pós-corte. "
            "Trocando para o Cébers quatro A Éle quatro de dois metros reais do INPE e alternando os vetores do GeoPackage, "
            "vemos bordas nítidas sem pixels sintéticos: erro radial de dois vírgula noventa e nove metros, "
            "Pê Équi Pê Cê Dê Classe B um para dez mil e Classe A um para vinte e cinco mil, "
            "cento e cinquenta e três vírgula vinte e sete hectares — noventa e sete vírgula sete por cento do PRODES — e Íso cem em cem."
        ),
        "caption_text": (
            "São Desidério/BA (499,60 ha · 7,69 MF): slider S2 2019 × S2 2026 × CBERS-4A WPM L4 2 m real + vetores CAR/PRODES/Delta v1 · "
            "RMSE 2,99 m · PEC-PCD Classe B 1:10k / Classe A 1:25k · 153,27 ha (97,7% PRODES) · ISO 19157: 100/100."
        ),
    },
    {
        "id": "V2_03_slider_pa_amazonia_sar",
        "chapter": "03 · Amazônia sob Nuvem · Moju/PA",
        "title": "Correção +9,24 m → RMSE 2,17 m · CBERS-4A 2 m × Sentinel-1 RTC SAR",
        "pad_after_s": 0.85,
        "spoken_text": (
            "Trocamos para Moju, na Amazônia paraense, num imóvel de trezentos e cinquenta hectares. "
            "Aqui o corregistro físico corrigiu nove vírgula vinte e quatro metros reais em nove de nove pontos de controle, "
            "derrubando o erro para dois vírgula dezessete metros. "
            "Selecionando o modo Cébers dois metros contra Sentinel Um És-A-Érre e arrastando o divisor sobre a nuvem cúmulus, "
            "o radar banda C revela a textura do solo abaixo da nuvem — com Íso dezenove mil cento e cinquenta e sete cem em cem e ressalva transparente."
        ),
        "caption_text": (
            "Moju/PA (350,02 ha · 5,00 MF · Amazônia Legal): correção +9,24 m (9/9 tie-points) → RMSE 2,17 m · "
            "slider CBERS-4A 2 m × Sentinel-1 RTC SAR (VV = -7,42 dB) perfurando nuvens · "
            "ISO 19157: 100/100 (APROVADO_COM_RESSALVA_NUVEM_SAR)."
        ),
    },
    {
        "id": "V2_04_fila_hitl_sha256",
        "chapter": "04 · Fila HITL · Analista Luana",
        "title": "Decisão Humana (Zero OCR) → Cadeia Append-Only SHA-256 ao Vivo",
        "pad_after_s": 0.85,
        "spoken_text": (
            "Na aba Fila Agá I Tê Éle, quem decide é sempre a analista estadual — zero decisão jurídica por Ó Cê Érre. "
            "Selecionamos o polígono candidato de São Desidério, informamos o protocolo do INEMA e a nota visual em dois metros, "
            "e clicamos em Aprovar Delta versão um. "
            "Instantaneamente, o sistema grava o evento na cadeia SHA duzentos e cinquenta e seis verificada ao vivo, "
            "no mesmo formato do plugin Pái Quê Gis."
        ),
        "caption_text": (
            "Aba Fila HITL (ZERO decisão jurídica por OCR): analista Luana seleciona Delta v1, informa protocolo estadual e aprova → "
            "cadeia SHA-256 atualizada e verificada ao vivo (Cadeia Íntegra · compatível com Plugin PyQGIS opendelta_hitl)."
        ),
    },
    {
        "id": "V2_05_dossie_e_deltapack",
        "chapter": "05 · Dossiê 2 m & DeltaPack .gpkg",
        "title": "Dossiê HTML/PDF Autocontido · GeoPackage v1 · Cascata Pós-NICFI",
        "pad_after_s": 0.85,
        "spoken_text": (
            "Na aba Dossiê dois metros e Escala, baixamos o GeoPackage DeltaPack versão um para o QGIS — "
            "mantendo a base de dois mil e oito congelada e separada dos deltas — e conferimos a cascata aberta pós-NÍKIFI. "
            "Abaixo, a prévia integrada do Dossiê Visual autocontido exibe os quatro painéis reais, Pê Équi Pê Cê Dê, selo Íso e hash SHA duzentos e cinquenta e seis, "
            "pronto para A Érre Tê ou análise da OEMA."
        ),
        "caption_text": (
            "Aba Dossiê 2 m & Escala: download DeltaPack v1 (.gpkg com base v0 2008 intacta), cascata pós-NICFI "
            "e prévia integrada do Dossiê Visual 2 m HTML/PDF autocontido (SHA-256 · pronto para ART / OEMA)."
        ),
    },
    {
        "id": "V2_06_byokey_e_dpg_global",
        "chapter": "06 · BYO-Key & DPG Global",
        "title": "cutoff_date Parametrizável (CMN / EUDR / CO-RURAL) · STAC/COG/TMS",
        "pad_after_s": 0.75,
        "spoken_text": (
            "Por fim, na aba Bê Ípsilon Ó Key e Dê Pê Gê Global, alternamos a data de corte ao vivo de dois mil e dezenove "
            "para trinta e um de dezembro de dois mil e vinte da Ê U Dê Érre e para a Colômbia — sem alterar código. "
            "Ao lado, o núcleo Gê Pê Éle três bloqueia fontes proprietárias e pixels sintéticos, "
            "enquanto conectores Éstac, Cógue e Tê Éme Ésse plugam Brasil MAIS, Planet T-F-O ou ortofotos estaduais por variável de ambiente."
        ),
        "caption_text": (
            "Aba BYO-Key & DPG Global: cutoff_date configurável (2019-07-31 CMN 5.303 → 2020-12-31 EUDR → CO-RURAL) · "
            "GPL-3.0-or-later · fontes bloqueadas (GEE, SEN2SR, FABDEM) · conectores STAC/COG/TMS via env var."
        ),
    },
    {
        "id": "V2_07_encerramento",
        "chapter": "07 · Código Aberto GPL-3.0-or-later",
        "title": "OpenDelta-VHR · Pós-NICFI Soberano · 21 Testes · UN DPGA",
        "min_duration_s": 5.8,
        "pad_after_s": 0.45,
        "spoken_text": (
            "OpenDelta Vê Agá Érre: código aberto Gê Pê Éle três, pronto para a atualização cartográfica do CAR."
        ),
        "caption_text": (
            "OpenDelta-VHR · GPL-3.0-or-later · Pós-NICFI Soberano · 21 testes · UN DPGA · InovaCAR Desafio 2."
        ),
    },
]


def _get_duration_sec(path: Path) -> float:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    proc = subprocess.run([ffmpeg, "-i", str(path)], capture_output=True, text=True)
    for line in proc.stderr.splitlines():
        if "Duration:" in line:
            part = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = part.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    raise RuntimeError(f"Could not read duration for {path}")


def _split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def _split_long_caption(text: str, max_chars: int = 86) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    raw_parts = re.split(r"(?<=[;:])\s+|(?<=—)\s+|(?<=·)\s+|(?<=→)\s+|(?<=,)\s+", text.strip())
    chunks: list[str] = []
    buf = ""
    for part in raw_parts:
        if buf and len(buf) + len(part) + 1 > max_chars:
            chunks.append(buf)
            buf = part
        else:
            buf = f"{buf} {part}".strip() if buf else part
    if buf:
        chunks.append(buf)
    return chunks


def _make_clean_captions(
    caption_text: str,
    duration_s: float,
    spoken_text: str | None = None,
    max_chars: int = 86,
) -> list[dict[str, Any]]:
    cap_sents = _split_sentences(caption_text)
    spk_sents = _split_sentences(spoken_text) if spoken_text else cap_sents
    if len(cap_sents) == len(spk_sents) and len(cap_sents) > 0:
        weights = [max(1, len(s)) for s in spk_sents]
    else:
        weights = [max(1, len(s)) for s in cap_sents]

    total_w = sum(weights)
    cur = 0.0
    caps: list[dict[str, Any]] = []
    for cap_s, w in zip(cap_sents, weights):
        sent_dur = duration_s * (w / max(1, total_w))
        sub_chunks = _split_long_caption(cap_s, max_chars=max_chars)
        sub_total = sum(len(c) for c in sub_chunks)
        for c in sub_chunks:
            seg = sent_dur * (len(c) / max(1, sub_total))
            caps.append({"start": round(cur, 3), "end": round(cur + seg, 3), "text": c})
            cur += seg
    return caps


def generate_ambient_bgm(total_seconds: float, out_wav: Path, seed_shift: int = 0) -> None:
    """Sintetiza cama musical minimalista, quente e discreta (editorial cartográfico)."""
    sr = 48000
    n = int((total_seconds + 2.0) * sr)
    t = np.linspace(0, total_seconds + 2.0, n, endpoint=False)
    chords = [
        [130.81, 196.00, 246.94, 293.66, 329.63],  # Cmaj9
        [110.00, 164.81, 220.00, 246.94, 329.63],  # Am9
        [87.31, 174.61, 220.00, 261.63, 329.63],   # Fmaj7
        [98.00, 196.00, 246.94, 293.66, 329.63],   # G6
    ]
    if seed_shift:
        chords = chords[seed_shift:] + chords[:seed_shift]

    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    bar_sec = 4.0
    for bar_idx in range(int(math.ceil((total_seconds + 2.0) / bar_sec))):
        chord = chords[bar_idx % len(chords)]
        i0 = int(bar_idx * bar_sec * sr)
        i1 = min(n, int((bar_idx + 1) * bar_sec * sr))
        if i0 >= n:
            break
        lt = t[i0:i1] - (bar_idx * bar_sec)
        env = np.sin(np.pi * np.clip(lt / bar_sec, 0, 1)) ** 0.45
        pulse = 0.89 + 0.11 * np.sin(2 * np.pi * 1.0 * lt)
        sig_l = np.zeros_like(lt)
        sig_r = np.zeros_like(lt)
        for idx, freq in enumerate(chord):
            detune = 1.0 + (0.0017 if idx % 2 == 0 else -0.0017)
            amp = 0.12 if idx == 0 else 0.068
            sig_l += amp * np.sin(2 * np.pi * freq * lt)
            sig_r += amp * np.sin(2 * np.pi * (freq * detune) * lt + 0.35)
        left[i0:i1] += sig_l * env * pulse
        right[i0:i1] += sig_r * env * pulse

    fade_in = np.minimum(1.0, t / 1.5)
    fade_out = np.minimum(1.0, np.maximum(0.0, (total_seconds + 1.4 - t) / 2.4))
    master_env = fade_in * fade_out
    gain = 0.092
    stereo = np.stack([left * master_env * gain, right * master_env * gain], axis=1)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def build_voice_only_wav(out_dir: Path, timeline: dict[str, Any], stem_voice_wav: Path) -> None:
    """Constrói stem voice_only.wav (48 kHz estéreo) sincronizado exatamente ao timeline."""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    total_s = timeline["total_seconds"]

    inputs: list[str] = []
    filter_parts: list[str] = []
    labels: list[str] = []
    for idx, sc in enumerate(timeline["scenes"]):
        mp3_path = out_dir / f"{sc['id']}.mp3"
        inputs.extend(["-i", str(mp3_path)])
        delay_ms = int(round(sc["start_s"] * 1000))
        filter_parts.append(
            f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay={delay_ms}|{delay_ms}[s{idx}]"
        )
        labels.append(f"[s{idx}]")

    amix = f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:dropout_transition=0:normalize=0,apad,atrim=0:{total_s:.3f}[narr]"
    filter_complex = ";".join(filter_parts + [amix])

    subprocess.run(
        [
            ffmpeg,
            "-y",
            *inputs,
            "-filter_complex",
            filter_complex,
            "-map",
            "[narr]",
            "-c:a",
            "pcm_s16le",
            "-ar",
            "48000",
            "-ac",
            "2",
            str(stem_voice_wav),
        ],
        check=True,
        capture_output=True,
        text=True,
    )


async def build_track(
    track_name: str,
    stem_prefix: str,
    scenes: list[dict[str, Any]],
    rate: str,
    seed_shift: int = 0,
) -> dict[str, Any]:
    out_dir = VIDEO_DIR / "out" / f"audio_{track_name}"
    pub_audio_dir = PUBLIC_DIR / f"audio_{track_name}"
    out_dir.mkdir(parents=True, exist_ok=True)
    pub_audio_dir.mkdir(parents=True, exist_ok=True)

    results = []
    cursor_s = 0.30
    print(f"\n=== Gerando trilha: {track_name} (rate={rate}, voice={VOICE}) ===", flush=True)
    for s in scenes:
        out_mp3 = out_dir / f"{s['id']}.mp3"
        comm = edge_tts.Communicate(s["spoken_text"], voice=VOICE, rate=rate)
        await comm.save(str(out_mp3))
        shutil.copy2(out_mp3, pub_audio_dir / out_mp3.name)
        speech_dur = _get_duration_sec(out_mp3)
        pad_after = float(s.get("pad_after_s", 0.50))
        min_dur = float(s.get("min_duration_s", 0.0))
        total_scene_s = max(min_dur, speech_dur + pad_after)

        captions = _make_clean_captions(s["caption_text"], speech_dur, spoken_text=s["spoken_text"])
        item = {
            "id": s["id"],
            "chapter": s["chapter"],
            "title": s["title"],
            "spoken_text": s["spoken_text"],
            "caption_text": s["caption_text"],
            "audio_file": f"audio_{track_name}/{s['id']}.mp3",
            "duration_s": round(speech_dur, 3),
            "scene_total_s": round(total_scene_s, 3),
            "pad_after_s": round(total_scene_s - speech_dur, 3),
            "start_s": round(cursor_s, 3),
            "start_frame": int(round(cursor_s * FPS)),
            "duration_frames": int(round(total_scene_s * FPS)),
            "captions": captions,
        }
        cursor_s += total_scene_s
        results.append(item)
        print(
            f"  {s['id']:28s} | fala={speech_dur:5.2f}s | cena={total_scene_s:5.2f}s | {len(captions)} legendas",
            flush=True,
        )

    total_s = round(cursor_s + 0.45, 2)
    total_frames = int(round(total_s * FPS))
    print(f"-> TOTAL {track_name}: {total_s:.2f}s ({total_s/60:.2f} min) = {total_frames} frames @ {FPS}fps", flush=True)

    bgm_path = out_dir / "bgm.wav"
    generate_ambient_bgm(total_s, bgm_path, seed_shift=seed_shift)
    shutil.copy2(bgm_path, pub_audio_dir / "bgm.wav")

    timeline = {
        "track": track_name,
        "fps": FPS,
        "width": 1920,
        "height": 1080,
        "total_seconds": total_s,
        "total_frames": total_frames,
        "bgm_file": f"audio_{track_name}/bgm.wav",
        "scenes": results,
    }
    (out_dir / "timeline.json").write_text(
        json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (PUBLIC_DIR / f"timeline_{track_name}.json").write_text(
        json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    stem_voice_wav = STEMS_DIR / f"{stem_prefix}_voice_only.wav"
    build_voice_only_wav(out_dir, timeline, stem_voice_wav)
    print(f"  ✓ Stem voz limpa salvo: {stem_voice_wav}", flush=True)
    return timeline


async def main() -> None:
    parser = argparse.ArgumentParser(description="Gera narrações e timelines dos 2 vídeos OpenDelta-VHR")
    parser.add_argument("--only", choices=["pitch", "prototipo", "both"], default="both")
    parser.add_argument("--pitch-rate", default="+10%")
    parser.add_argument("--proto-rate", default="+6%")
    args = parser.parse_args()

    tracks: list[tuple[str, dict[str, Any]]] = []
    if args.only in ("pitch", "both"):
        t_pitch = await build_track("pitch", "OpenDelta-VHR_Pitch", PITCH_SCENES, rate=args.pitch_rate, seed_shift=0)
        tracks.append(("pitch", t_pitch))
    if args.only in ("prototipo", "both"):
        t_proto = await build_track("prototipo", "OpenDelta-VHR_Prototipo", PROTOTIPO_SCENES, rate=args.proto_rate, seed_shift=2)
        tracks.append(("prototipo", t_proto))

    for name, tl in tracks:
        dur = tl["total_seconds"]
        if dur < 140.0 or dur > 165.0:
            print(f"AVISO [{name}]: duração {dur:.2f}s fora da faixa alvo 140s..165s — ajuste rate!", flush=True)
        else:
            print(f"✓ [{name}] dentro da janela alvo: {dur:.2f}s (folga de {180.0 - dur:.1f}s abaixo de 3:00)", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
