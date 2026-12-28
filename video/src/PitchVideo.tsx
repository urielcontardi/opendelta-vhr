import React, { useEffect, useState } from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  Sequence,
  continueRender,
  delayRender,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import timeline from "../public/timeline_pitch.json";
import {
  Badge,
  COLORS,
  Eyebrow,
  FONTS,
  OpenDeltaMark,
  OpticalRegistrationFrame,
  SHADOWS,
  TopographicWatermark,
} from "./theme";

export interface VideoProps {
  voiceEnabled?: boolean;
}

const DARK_SCENES = new Set(["V1_01_apagao_pos_nicfi", "V1_06_cta_ponte_prototipo"]);

/* ============================================================================
 * CENA 1: APAGÃO PÓS-NICFI (#0D1B16)
 * ============================================================================ */
const Scene01ApagaoPosNicfi: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 22, stiffness: 95 } });
  const s1 = spring({ frame: frame - 16, fps, config: { damping: 20, stiffness: 100 } });
  const s2 = spring({ frame: frame - 32, fps, config: { damping: 20, stiffness: 95 } });

  const imoveis = interpolate(frame, [10, 48], [0, 5.4], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const milestones = [
    {
      tag: "JAN / 2025",
      title: "Fim do NICFI / PlanetScope gratuito",
      desc: "Acesso público gratuito a mosaicos tropicais de alta resolução encerrado.",
      tone: "alert" as const,
    },
    {
      tag: "SET / 2025",
      title: "Noruega cancela nova licitação",
      desc: "Sem renovação gratuita: projetos dependentes do NICFI ficaram no escuro.",
      tone: "alert" as const,
    },
    {
      tag: "HOJE · DESAFIO 2",
      title: "OpenDelta-VHR · Resposta Soberana",
      desc: "CBERS-4A WPM L4 (2 m real · INPE CC-BY) + Sentinel-2 + Sentinel-1 SAR + BYO-Key.",
      tone: "forest" as const,
    },
  ];

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        padding: "76px 84px 132px",
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
      }}
    >
      <TopographicWatermark align="right" />

      {/* Header */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          opacity: s0,
          transform: `translateY(${interpolate(s0, [0, 1], [16, 0])}px)`,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <Eyebrow
            text="INOVACAR · CICLO 1 · DESAFIO 2 · ATUALIZAÇÃO DE BASES DO CAR"
            dark
            dotColor={COLORS.brandBright}
          />
          <div style={{ display: "flex", gap: 10 }}>
            <Badge tone="dark">GPL-3.0-or-later</Badge>
            <Badge tone="dark">100% Pós-NICFI</Badge>
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 22, marginTop: 22 }}>
          <OpenDeltaMark size={64} dark />
          <div>
            <h1
              style={{
                margin: 0,
                fontFamily: FONTS.display,
                fontSize: 64,
                fontWeight: 800,
                color: COLORS.chalk,
                letterSpacing: -1.9,
                lineHeight: 1.04,
              }}
            >
              O apagão pós-NICFI exige uma{" "}
              <span style={{ color: COLORS.sage }}>resposta soberana em 2 metros</span>.
            </h1>
          </div>
        </div>
      </div>

      {/* Middle: Post-NICFI Timeline */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          display: "grid",
          gridTemplateColumns: "repeat(3, 1fr)",
          gap: 22,
          opacity: s1,
          transform: `translateY(${interpolate(s1, [0, 1], [14, 0])}px)`,
        }}
      >
        {milestones.map((m, idx) => {
          const isForest = m.tone === "forest";
          return (
            <div
              key={m.tag}
              style={{
                background: isForest ? "rgba(22, 101, 52, 0.22)" : COLORS.darkSurface,
                border: `1.5px solid ${
                  isForest ? "rgba(34, 197, 94, 0.45)" : "rgba(185, 28, 28, 0.42)"
                }`,
                borderRadius: 16,
                padding: "24px 26px",
                display: "flex",
                flexDirection: "column",
                gap: 10,
              }}
            >
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                <span
                  style={{
                    fontFamily: FONTS.mono,
                    fontSize: 13.5,
                    fontWeight: 700,
                    letterSpacing: 1.1,
                    color: isForest ? COLORS.brandBright : "#FCA5A5",
                  }}
                >
                  {m.tag}
                </span>
                <span
                  style={{
                    fontFamily: FONTS.mono,
                    fontSize: 12,
                    color: COLORS.chalkMuted,
                  }}
                >
                  0{idx + 1}
                </span>
              </div>
              <div
                style={{
                  fontFamily: FONTS.display,
                  fontSize: 24,
                  fontWeight: 700,
                  color: COLORS.chalk,
                  lineHeight: 1.2,
                }}
              >
                {m.title}
              </div>
              <p
                style={{
                  margin: 0,
                  fontSize: 16.5,
                  color: COLORS.chalkMuted,
                  lineHeight: 1.45,
                }}
              >
                {m.desc}
              </p>
            </div>
          );
        })}
      </div>

      {/* Bottom: Official Challenge 2 Impact KPIs */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          display: "grid",
          gridTemplateColumns: "1.1fr 1.1fr 1.3fr",
          gap: 22,
          opacity: s2,
          transform: `translateY(${interpolate(s2, [0, 1], [12, 0])}px)`,
        }}
      >
        <div
          style={{
            background: COLORS.darkSurface,
            border: `1px solid ${COLORS.darkLine}`,
            borderRadius: 14,
            padding: "20px 24px",
          }}
        >
          <div style={{ fontFamily: FONTS.mono, fontSize: 12, color: "#FCA5A5", letterSpacing: 1 }}>
            PASSIVO DE REFERÊNCIA (BRIEFING DESAFIO 2)
          </div>
          <div
            style={{
              fontFamily: FONTS.display,
              fontSize: 48,
              fontWeight: 800,
              color: COLORS.chalk,
              marginTop: 6,
              fontVariantNumeric: "tabular-nums",
            }}
          >
            +{imoveis.toFixed(1).replace(".", ",")}M{" "}
            <span style={{ fontSize: 22, fontWeight: 600, color: COLORS.chalkMuted }}>imóveis</span>
          </div>
          <div style={{ fontSize: 15, color: COLORS.chalkMuted, marginTop: 4 }}>
            Aguardando cruzamento com cartografia de referência atualizada.
          </div>
        </div>

        <div
          style={{
            background: COLORS.darkSurface,
            border: `1px solid ${COLORS.darkLine}`,
            borderRadius: 14,
            padding: "20px 24px",
          }}
        >
          <div style={{ fontFamily: FONTS.mono, fontSize: 12, color: "#FCA5A5", letterSpacing: 1 }}>
            CICLO TRADICIONAL ESTADUAL
          </div>
          <div
            style={{
              fontFamily: FONTS.display,
              fontSize: 48,
              fontWeight: 800,
              color: COLORS.chalk,
              marginTop: 6,
            }}
          >
            &gt; 2 anos{" "}
            <span style={{ fontSize: 22, fontWeight: 600, color: COLORS.chalkMuted }}>
              e milhões R$
            </span>
          </div>
          <div style={{ fontSize: 15, color: COLORS.chalkMuted, marginTop: 4 }}>
            Para refazer mosaicos estaduais do zero — travando OEMAs.
          </div>
        </div>

        <div
          style={{
            background: "rgba(22, 101, 52, 0.18)",
            border: `1.5px solid ${COLORS.darkLineStrong}`,
            borderRadius: 14,
            padding: "20px 24px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
          }}
        >
          <div style={{ fontFamily: FONTS.mono, fontSize: 12, color: COLORS.brandBright, letterSpacing: 1 }}>
            OPENDELTA-VHR · DESAFIO 2
          </div>
          <div
            style={{
              fontFamily: FONTS.display,
              fontSize: 32,
              fontWeight: 800,
              color: COLORS.chalk,
              marginTop: 6,
            }}
          >
            Cirurgia Delta 2 m Real
          </div>
          <div style={{ fontSize: 15.5, color: COLORS.chalkMuted, marginTop: 4 }}>
            Atualização incremental auditável · 0 pixels sintéticos · 0 lock-in.
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * CENA 2: SLIDE A SVG — CASCATA 4 SENSORES HONESTA (#F6F7F5)
 * ============================================================================ */
const Scene02Cascata4Sensores: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const hSp = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });

  const tiers = [
    {
      num: "01",
      tag: "ÂNCORA & TRIAGEM",
      name: "Sentinel-2 L2A",
      res: "10 m · COG / STAC",
      provider: "Element84 Earth Search / INPE",
      bullets: [
        "Âncora pré-corte (31/07/2019 CMN · 31/12/2020 EUDR)",
        "Triagem Change-First: ΔNDVI, ΔNBR e máscara SCL",
        "Identifica exatamente onde mudou antes de baixar VHR",
      ],
      note: "Cobre 2019–2026 com revisita de 5 dias",
      accent: COLORS.ink,
      icon: (
        <svg width="46" height="46" viewBox="0 0 46 46" fill="none">
          <rect x="4" y="4" width="38" height="38" rx="8" fill={COLORS.surfaceTint} stroke={COLORS.lineStrong} />
          <path d="M11 31 L18 22 L24 26 L35 14" stroke={COLORS.brand} strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
          <circle cx="18" cy="22" r="2.5" fill={COLORS.ink} />
          <circle cx="35" cy="14" r="2.8" fill={COLORS.brand} />
        </svg>
      ),
    },
    {
      num: "02",
      tag: "VHR SOBERANO PÓS-NICFI",
      name: "CBERS-4A WPM L4",
      res: "2 m REAL · CC-BY",
      provider: "INPE Brazil Data Cube STAC",
      bullets: [
        "Trava programática estrita L4 (rejeita L1/L2/L2B)",
        "Corregistro sub-pixel físico FFT multi-tile (AROSICS)",
        "Shift afim puro no GeoTransform — 0 pixel inventado",
      ],
      note: "Honestidade: lançado 20/12/2019 · revisita 31 dias",
      accent: COLORS.brand,
      featured: true,
      icon: (
        <svg width="46" height="46" viewBox="0 0 46 46" fill="none">
          <rect x="4" y="4" width="38" height="38" rx="8" fill={COLORS.brandTint} stroke={COLORS.brandLine} />
          <rect x="11" y="11" width="24" height="24" rx="3" stroke={COLORS.brand} strokeWidth="1.8" />
          <line x1="23" y1="7" x2="23" y2="39" stroke={COLORS.brand} strokeWidth="1.8" strokeDasharray="3 2" />
          <line x1="7" y1="23" x2="39" y2="23" stroke={COLORS.brand} strokeWidth="1.8" strokeDasharray="3 2" />
          <circle cx="23" cy="23" r="3.2" fill={COLORS.brand} />
        </svg>
      ),
    },
    {
      num: "03",
      tag: "FALLBACK NUVENS",
      name: "Sentinel-1 RTC SAR",
      res: "10 m · Banda-C",
      provider: "INPE BDC (sentinel-1-rtc-1)",
      bullets: [
        "Perfura nuvens persistentes na Amazônia (Gamma0 VV/VH)",
        "Marca pendente_janela_optica_vhr se óptico > 25% nuvem",
        "Nunca inventa polígono vetorial sob nuvem opaca",
      ],
      note: "Transparência: não modela micro-hidrografia sob dossel",
      accent: COLORS.amber,
      icon: (
        <svg width="46" height="46" viewBox="0 0 46 46" fill="none">
          <rect x="4" y="4" width="38" height="38" rx="8" fill={COLORS.amberTint} stroke={COLORS.amberLine} />
          <path d="M13 21 C13 17 17 15 21 16 C23 13 29 13 31 17 C34 17 35 20 34 23" stroke={COLORS.amber} strokeWidth="2" strokeLinecap="round" />
          <path d="M16 28 Q23 23 30 28" stroke={COLORS.amber} strokeWidth="2" strokeLinecap="round" />
          <path d="M19 33 Q23 30 27 33" stroke={COLORS.amber} strokeWidth="2" strokeLinecap="round" />
        </svg>
      ),
    },
    {
      num: "04",
      tag: "EXTENSÃO SEM LOCK-IN",
      name: "Conector BYO-Key",
      res: "STAC / COG / TMS",
      provider: "Credencial via Variável de Ambiente",
      bullets: [
        "Pluga Planet TFO, Brasil M.A.I.S./SCCON ou ortofoto OEMA",
        "Zero chave hardcoded · contrato Pydantic v2 aberto",
        "Núcleo GPL-3.0 permanece 100% independente de fornecedor",
      ],
      note: "Pronto para licenças estaduais ou cooperativas",
      accent: COLORS.inkMid,
      icon: (
        <svg width="46" height="46" viewBox="0 0 46 46" fill="none">
          <rect x="4" y="4" width="38" height="38" rx="8" fill={COLORS.surfaceTint} stroke={COLORS.lineStrong} />
          <circle cx="17" cy="23" r="6" stroke={COLORS.ink} strokeWidth="2" />
          <line x1="23" y1="23" x2="35" y2="23" stroke={COLORS.ink} strokeWidth="2" strokeLinecap="round" />
          <line x1="30" y1="23" x2="30" y2="28" stroke={COLORS.ink} strokeWidth="2" strokeLinecap="round" />
          <line x1="34" y1="23" x2="34" y2="27" stroke={COLORS.ink} strokeWidth="2" strokeLinecap="round" />
        </svg>
      ),
    },
  ];

  const blocked = [
    "ZERO Google Earth Engine",
    "ZERO AlphaEarth",
    "ZERO SEN2SR (pixels sintéticos)",
    "ZERO FABDEM (CC BY-NC-SA)",
    "ZERO OmniCloudMask V1",
    "ZERO NICFI gratuito extinto",
  ];

  return (
    <AbsoluteFill
      style={{
        background: COLORS.paper,
        padding: "86px 76px 130px",
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
      }}
    >
      <OpticalRegistrationFrame sceneTag="SLIDE A · CASCATA MULTISSENSOR EM 4 CAMADAS" />

      {/* Title */}
      <div
        style={{
          opacity: hSp,
          transform: `translateY(${interpolate(hSp, [0, 1], [14, 0])}px)`,
        }}
      >
        <Eyebrow text="ARQUITETURA DE AQUISIÇÃO HONESTA" dotColor={COLORS.brand} />
        <h2
          style={{
            margin: "10px 0 0",
            fontFamily: FONTS.display,
            fontSize: 50,
            fontWeight: 800,
            color: COLORS.ink,
            letterSpacing: -1.5,
            lineHeight: 1.08,
          }}
        >
          Cascata Aberta de 4 Sensores:{" "}
          <span style={{ color: COLORS.brand }}>pixels físicos reais</span> sem caixas-pretas.
        </h2>
      </div>

      {/* 4 Horizontal Cards with Flow Chevrons */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(4, 1fr)",
          gap: 18,
          alignItems: "stretch",
        }}
      >
        {tiers.map((t, idx) => {
          const cardSp = spring({
            frame: frame - (10 + idx * 10),
            fps,
            config: { damping: 20, stiffness: 95 },
          });
          return (
            <div
              key={t.num}
              style={{
                background: COLORS.surface,
                border: t.featured
                  ? `2px solid ${COLORS.brand}`
                  : `1.5px solid ${COLORS.line}`,
                borderRadius: 16,
                padding: "22px 20px",
                boxShadow: t.featured ? SHADOWS.cardElevated : SHADOWS.card,
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
                opacity: cardSp,
                transform: `translateY(${interpolate(cardSp, [0, 1], [18, 0])}px)`,
              }}
            >
              <div>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                  {t.icon}
                  <span
                    style={{
                      fontFamily: FONTS.mono,
                      fontSize: 12,
                      fontWeight: 700,
                      color: t.featured ? COLORS.brand : COLORS.inkMuted,
                    }}
                  >
                    CAMADA {t.num}
                  </span>
                </div>

                <div
                  style={{
                    marginTop: 14,
                    fontFamily: FONTS.mono,
                    fontSize: 11.5,
                    fontWeight: 700,
                    letterSpacing: 0.9,
                    color: t.accent,
                  }}
                >
                  {t.tag}
                </div>

                <div
                  style={{
                    fontFamily: FONTS.display,
                    fontSize: 27,
                    fontWeight: 800,
                    color: COLORS.ink,
                    marginTop: 4,
                    letterSpacing: -0.6,
                  }}
                >
                  {t.name}
                </div>

                <div style={{ marginTop: 6, display: "flex", gap: 6, flexWrap: "wrap" }}>
                  <Badge tone={t.featured ? "forest" : "neutral"}>{t.res}</Badge>
                </div>

                <div
                  style={{
                    marginTop: 8,
                    fontSize: 13.5,
                    fontFamily: FONTS.mono,
                    color: COLORS.inkMuted,
                  }}
                >
                  {t.provider}
                </div>

                <ul
                  style={{
                    margin: "14px 0 0",
                    paddingLeft: 18,
                    fontSize: 15.5,
                    color: COLORS.inkMid,
                    lineHeight: 1.45,
                    display: "flex",
                    flexDirection: "column",
                    gap: 8,
                  }}
                >
                  {t.bullets.map((b) => (
                    <li key={b}>{b}</li>
                  ))}
                </ul>
              </div>

              <div
                style={{
                  marginTop: 16,
                  paddingTop: 12,
                  borderTop: `1px solid ${COLORS.line}`,
                  fontFamily: FONTS.mono,
                  fontSize: 12.5,
                  fontWeight: 600,
                  color: t.featured ? COLORS.brand : COLORS.inkMuted,
                  lineHeight: 1.35,
                }}
              >
                {t.note}
              </div>
            </div>
          );
        })}
      </div>

      {/* Bottom Guardrail Strip (FORBIDDEN_SOURCES) */}
      <div
        style={{
          background: COLORS.alertTint,
          border: `1.5px solid ${COLORS.alertLine}`,
          borderRadius: 12,
          padding: "14px 20px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 16,
        }}
      >
        <div
          style={{
            fontFamily: FONTS.mono,
            fontSize: 13,
            fontWeight: 700,
            color: COLORS.alert,
            whiteSpace: "nowrap",
          }}
        >
          FORBIDDEN_SOURCES (TRAVA EM CÓDIGO):
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 10, justifyContent: "flex-end" }}>
          {blocked.map((b) => (
            <span
              key={b}
              style={{
                fontFamily: FONTS.mono,
                fontSize: 12.5,
                fontWeight: 700,
                color: COLORS.alert,
                background: "#FFFFFF",
                border: `1px solid ${COLORS.alertLine}`,
                borderRadius: 6,
                padding: "4px 10px",
              }}
            >
              ✕ {b}
            </span>
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * CENA 3: RESULTADOS REAIS 2 BIOMAS (IMAGENS REAIS DE pilot_outputs/)
 * ============================================================================ */
const Scene03ResultadosBaPa: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const hSp = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const leftSp = spring({ frame: frame - 10, fps, config: { damping: 20, stiffness: 95 } });
  const rightSp = spring({ frame: frame - 22, fps, config: { damping: 20, stiffness: 95 } });

  // Subtle photogrammetric optical scan line sweeping across the 2m imagery
  const scanPct = interpolate(frame % 120, [0, 120], [8, 92]);

  return (
    <AbsoluteFill
      style={{
        background: COLORS.paper,
        padding: "84px 72px 130px",
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
      }}
    >
      <OpticalRegistrationFrame
        sceneTag="PILOTO REAL · 2 BIOMAS CONTRASTANTES"
        scaleLabel="FONTE: pilot_outputs/pilot_metrics.json · STAC INPE + ELEMENT84"
      />

      {/* Title */}
      <div
        style={{
          opacity: hSp,
          transform: `translateY(${interpolate(hSp, [0, 1], [12, 0])}px)`,
        }}
      >
        <Eyebrow text="EVIDÊNCIA REAL EM CERRADO E AMAZÔNIA LEGAL" dotColor={COLORS.brand} />
        <h2
          style={{
            margin: "8px 0 0",
            fontFamily: FONTS.display,
            fontSize: 48,
            fontWeight: 800,
            color: COLORS.ink,
            letterSpacing: -1.5,
            lineHeight: 1.06,
          }}
        >
          Dois imóveis reais medidos em{" "}
          <span style={{ color: COLORS.brand }}>CBERS-4A 2 m + Sentinel-1 SAR</span>.
        </h2>
      </div>

      {/* 2 Side-by-Side Real Satellite Evidence Columns */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24 }}>
        {/* LEFT: SÃO DESIDÉRIO / BA */}
        <div
          style={{
            background: COLORS.surface,
            border: `1.5px solid ${COLORS.line}`,
            borderRadius: 16,
            padding: "20px 22px",
            boxShadow: SHADOWS.card,
            display: "flex",
            flexDirection: "column",
            gap: 14,
            opacity: leftSp,
            transform: `translateY(${interpolate(leftSp, [0, 1], [16, 0])}px)`,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <div>
              <div style={{ fontFamily: FONTS.mono, fontSize: 12, fontWeight: 700, color: COLORS.brand }}>
                PILOTO 1 · CERRADO · SÃO DESIDÉRIO / BA
              </div>
              <div style={{ fontFamily: FONTS.display, fontSize: 25, fontWeight: 800, color: COLORS.ink }}>
                499,60 ha · 7,69 MF
              </div>
            </div>
            <Badge tone="forest">ISO 19157: 100/100</Badge>
          </div>

          {/* Real Satellite PNG Pair */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
            <div style={{ position: "relative", borderRadius: 10, overflow: "hidden", border: `1px solid ${COLORS.line}` }}>
              <Img
                src={staticFile("pilot_images/ba_01_s2_2019.png")}
                style={{ width: "100%", height: 224, objectFit: "cover", display: "block" }}
              />
              <div
                style={{
                  position: "absolute",
                  bottom: 8,
                  left: 8,
                  background: "rgba(17,22,19,0.86)",
                  color: "#FFF",
                  fontFamily: FONTS.mono,
                  fontSize: 11,
                  fontWeight: 600,
                  padding: "4px 8px",
                  borderRadius: 6,
                }}
              >
                S2 L2A Âncora · 2019-07-04 (10 m)
              </div>
            </div>
            <div style={{ position: "relative", borderRadius: 10, overflow: "hidden", border: `1.5px solid ${COLORS.brand}` }}>
              <Img
                src={staticFile("pilot_images/ba_04_cbers4a_2m.png")}
                style={{ width: "100%", height: 224, objectFit: "cover", display: "block" }}
              />
              <div
                style={{
                  position: "absolute",
                  top: 0,
                  bottom: 0,
                  left: `${scanPct}%`,
                  width: 2,
                  background: "rgba(34,197,94,0.85)",
                  boxShadow: "0 0 8px rgba(34,197,94,0.7)",
                }}
              />
              <div
                style={{
                  position: "absolute",
                  bottom: 8,
                  left: 8,
                  background: "rgba(22,101,52,0.92)",
                  color: "#FFF",
                  fontFamily: FONTS.mono,
                  fontSize: 11,
                  fontWeight: 600,
                  padding: "4px 8px",
                  borderRadius: 6,
                }}
              >
                CBERS-4A WPM L4 · 2 m REAL
              </div>
            </div>
          </div>

          {/* Verified KPIs BA */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10 }}>
            <div style={{ background: COLORS.surfaceTint, borderRadius: 10, padding: "10px 12px" }}>
              <div style={{ fontFamily: FONTS.mono, fontSize: 11, color: COLORS.inkMuted }}>DELTA v1 / PRODES</div>
              <div style={{ fontFamily: FONTS.display, fontSize: 24, fontWeight: 800, color: COLORS.brand }}>
                153,27 ha
              </div>
              <div style={{ fontFamily: FONTS.mono, fontSize: 11.5, color: COLORS.inkMid }}>
                97,7% de 156,87 ha
              </div>
            </div>
            <div style={{ background: COLORS.surfaceTint, borderRadius: 10, padding: "10px 12px" }}>
              <div style={{ fontFamily: FONTS.mono, fontSize: 11, color: COLORS.inkMuted }}>RMSE RADIAL REAL</div>
              <div style={{ fontFamily: FONTS.display, fontSize: 24, fontWeight: 800, color: COLORS.ink }}>
                2,99 m
              </div>
              <div style={{ fontFamily: FONTS.mono, fontSize: 11.5, color: COLORS.inkMid }}>
                8/9 pts · ΔY -1,41 m
              </div>
            </div>
            <div style={{ background: COLORS.brandTint, borderRadius: 10, padding: "10px 12px" }}>
              <div style={{ fontFamily: FONTS.mono, fontSize: 11, color: COLORS.brand }}>PEC-PCD MEDIDO</div>
              <div style={{ fontFamily: FONTS.display, fontSize: 20, fontWeight: 800, color: COLORS.brand, marginTop: 2 }}>
                Cl. B 1:10k
              </div>
              <div style={{ fontFamily: FONTS.mono, fontSize: 11.5, color: COLORS.brand }}>
                Cl. A 1:25.000
              </div>
            </div>
          </div>
        </div>

        {/* RIGHT: MOJU / PA */}
        <div
          style={{
            background: COLORS.surface,
            border: `1.5px solid ${COLORS.line}`,
            borderRadius: 16,
            padding: "20px 22px",
            boxShadow: SHADOWS.card,
            display: "flex",
            flexDirection: "column",
            gap: 14,
            opacity: rightSp,
            transform: `translateY(${interpolate(rightSp, [0, 1], [16, 0])}px)`,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <div>
              <div style={{ fontFamily: FONTS.mono, fontSize: 12, fontWeight: 700, color: COLORS.amber }}>
                PILOTO 2 · AMAZÔNIA LEGAL · MOJU / PA
              </div>
              <div style={{ fontFamily: FONTS.display, fontSize: 25, fontWeight: 800, color: COLORS.ink }}>
                350,02 ha · 5,00 MF
              </div>
            </div>
            <Badge tone="amber">ISO 100/100 · RESSALVA SAR</Badge>
          </div>

          {/* Real Satellite PNG Pair (CBERS 2m + SAR VV) */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
            <div style={{ position: "relative", borderRadius: 10, overflow: "hidden", border: `1.5px solid ${COLORS.brand}` }}>
              <Img
                src={staticFile("pilot_images/pa_04_cbers4a_2m.png")}
                style={{ width: "100%", height: 224, objectFit: "cover", display: "block" }}
              />
              <div
                style={{
                  position: "absolute",
                  top: 0,
                  bottom: 0,
                  left: `${100 - scanPct}%`,
                  width: 2,
                  background: "rgba(34,197,94,0.85)",
                  boxShadow: "0 0 8px rgba(34,197,94,0.7)",
                }}
              />
              <div
                style={{
                  position: "absolute",
                  bottom: 8,
                  left: 8,
                  background: "rgba(22,101,52,0.92)",
                  color: "#FFF",
                  fontFamily: FONTS.mono,
                  fontSize: 11,
                  fontWeight: 600,
                  padding: "4px 8px",
                  borderRadius: 6,
                }}
              >
                CBERS-4A 2 m · Shift +9,24 m
              </div>
            </div>
            <div style={{ position: "relative", borderRadius: 10, overflow: "hidden", border: `1.5px solid ${COLORS.amber}` }}>
              <Img
                src={staticFile("pilot_images/pa_05_sar_vv.png")}
                style={{ width: "100%", height: 224, objectFit: "cover", display: "block" }}
              />
              <div
                style={{
                  position: "absolute",
                  bottom: 8,
                  left: 8,
                  background: "rgba(180,83,9,0.92)",
                  color: "#FFF",
                  fontFamily: FONTS.mono,
                  fontSize: 11,
                  fontWeight: 600,
                  padding: "4px 8px",
                  borderRadius: 6,
                }}
              >
                Sentinel-1 RTC SAR · VV -7,42 dB
              </div>
            </div>
          </div>

          {/* Verified KPIs PA */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10 }}>
            <div style={{ background: COLORS.surfaceTint, borderRadius: 10, padding: "10px 12px" }}>
              <div style={{ fontFamily: FONTS.mono, fontSize: 11, color: COLORS.inkMuted }}>CORREÇÃO FFT REAL</div>
              <div style={{ fontFamily: FONTS.display, fontSize: 24, fontWeight: 800, color: COLORS.brand }}>
                +9,24 m
              </div>
              <div style={{ fontFamily: FONTS.mono, fontSize: 11.5, color: COLORS.inkMid }}>
                9/9 tie-points · conf 1,0
              </div>
            </div>
            <div style={{ background: COLORS.surfaceTint, borderRadius: 10, padding: "10px 12px" }}>
              <div style={{ fontFamily: FONTS.mono, fontSize: 11, color: COLORS.inkMuted }}>RMSE RADIAL REAL</div>
              <div style={{ fontFamily: FONTS.display, fontSize: 24, fontWeight: 800, color: COLORS.ink }}>
                2,17 m
              </div>
              <div style={{ fontFamily: FONTS.mono, fontSize: 11.5, color: COLORS.inkMid }}>
                CE90 3,29 m · sob nuvem
              </div>
            </div>
            <div style={{ background: COLORS.brandTint, borderRadius: 10, padding: "10px 12px" }}>
              <div style={{ fontFamily: FONTS.mono, fontSize: 11, color: COLORS.brand }}>PEC-PCD MEDIDO</div>
              <div style={{ fontFamily: FONTS.display, fontSize: 20, fontWeight: 800, color: COLORS.brand, marginTop: 2 }}>
                Cl. B 1:10k
              </div>
              <div style={{ fontFamily: FONTS.mono, fontSize: 11.5, color: COLORS.brand }}>
                Cl. A 1:25.000
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Unified Cartographic Integrity Bar */}
      <div
        style={{
          background: COLORS.ink,
          color: COLORS.chalk,
          borderRadius: 12,
          padding: "13px 22px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          fontFamily: FONTS.mono,
          fontSize: 13.5,
        }}
      >
        <span>
          <strong style={{ color: COLORS.brandBright }}>ISO 19157:2013</strong> · 100/100 nos 2 biomas · 0 geometrias inválidas · 0 overlaps · 0 slivers
        </span>
        <span style={{ color: COLORS.sage }}>
          Declaração Honesta: Classe B (1:10.000) / Classe A (1:25.000)
        </span>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * CENA 4: SLIDE B SVG — CIRURGIA TOPOLÓGICA v0→v1 + PYQGIS HITL + DPG
 * ============================================================================ */
const Scene04CirurgiaV0Hitl: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const hSp = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });

  const stages = [
    {
      step: "ETAPA 01 · ZERO RETRABALHO",
      title: "base_ref_v0_immutable",
      subtitle: "Marco 22/07/2008 congelado com SHA-256",
      badge: "v0-20080722 · SHA-256",
      badgeTone: "neutral" as const,
      points: [
        "Nunca reescreve análises estaduais já homologadas",
        "Nunca tenta reconstruir 2008 artificialmente com Landsat 30 m",
        "Integridade verificada antes e depois de cada atualização",
      ],
      svg: (
        <svg width="100%" height="122" viewBox="0 0 460 122" fill="none">
          <rect x="10" y="10" width="440" height="102" rx="10" fill={COLORS.surfaceTint} stroke={COLORS.lineStrong} />
          <polygon points="48,88 122,28 242,36 226,92 68,96" fill="rgba(22,101,52,0.14)" stroke={COLORS.ink} strokeWidth="2.2" />
          <text x="86" y="68" fill={COLORS.ink} fontFamily={FONTS.mono} fontSize="13" fontWeight="700">BASE v0 (2008)</text>
          <rect x="274" y="28" width="154" height="66" rx="8" fill="#FFFFFF" stroke={COLORS.lineStrong} />
          <text x="288" y="52" fill={COLORS.inkMuted} fontFamily={FONTS.mono} fontSize="11" fontWeight="700">SHA-256 IMUTÁVEL</text>
          <text x="288" y="72" fill={COLORS.brand} fontFamily={FONTS.mono} fontSize="11.5" fontWeight="700">04cdd138ee57…</text>
          <text x="288" y="86" fill={COLORS.inkMuted} fontFamily={FONTS.mono} fontSize="10.5">0 bytes alterados</text>
        </svg>
      ),
    },
    {
      step: "ETAPA 02 · CIRURGIA TOPOLÓGICA",
      title: "(v0 \\ delta) ∪ delta → v1",
      subtitle: "DeltaPack OGC (.gpkg + .parquet + manifesto)",
      badge: "0 Overlaps · 0 Slivers",
      badgeTone: "forest" as const,
      points: [
        "Aplica recorte cirúrgico apenas nos polígonos alterados",
        "Conservação de área validada (Δ 0,015% BA · 0,150% PA)",
        "4 camadas OGC distintas prontas para QGIS e bancos estaduais",
      ],
      svg: (
        <svg width="100%" height="122" viewBox="0 0 460 122" fill="none">
          <rect x="10" y="10" width="440" height="102" rx="10" fill={COLORS.surfaceTint} stroke={COLORS.lineStrong} />
          <polygon points="42,88 112,28 232,36 218,92 62,96" fill="rgba(22,101,52,0.12)" stroke={COLORS.ink} strokeWidth="2" />
          <polygon points="128,44 196,48 188,82 118,78" fill="rgba(185,28,28,0.22)" stroke={COLORS.alert} strokeWidth="2.4" strokeDasharray="5 3" />
          <text x="130" y="67" fill={COLORS.alert} fontFamily={FONTS.mono} fontSize="12" fontWeight="700">Δ v1</text>
          <path d="M244 61 L272 61" stroke={COLORS.brand} strokeWidth="2.4" markerEnd="url(#arr)" />
          <rect x="280" y="24" width="154" height="74" rx="8" fill="#FFFFFF" stroke={COLORS.brand} strokeWidth="1.5" />
          <text x="292" y="45" fill={COLORS.brand} fontFamily={FONTS.mono} fontSize="11.5" fontWeight="700">DeltaPack v1</text>
          <text x="292" y="64" fill={COLORS.inkMid} fontFamily={FONTS.mono} fontSize="11">• base_ref_v0</text>
          <text x="292" y="79" fill={COLORS.inkMid} fontFamily={FONTS.mono} fontSize="11">• delta_polygons_v1</text>
          <text x="292" y="94" fill={COLORS.inkMid} fontFamily={FONTS.mono} fontSize="11">• base_ref_v1_cand</text>
        </svg>
      ),
    },
    {
      step: "ETAPA 03 · GOVERNANÇA HUMANA",
      title: "Plugin PyQGIS HITL",
      subtitle: "Analista estadual decide · trilha SHA-256",
      badge: "ZERO Decisão por OCR",
      badgeTone: "alert" as const,
      points: [
        "Abre DeltaPack .gpkg + GeoTIFF 2 m direto no QGIS 3.28+",
        "Grava APROVAR / REJEITAR / PROTOCOLO em cadeia SHA-256",
        "Proíbe decisão jurídica automatizada por OCR (Do No Harm)",
      ],
      svg: (
        <svg width="100%" height="122" viewBox="0 0 460 122" fill="none">
          <rect x="10" y="10" width="440" height="102" rx="10" fill={COLORS.surfaceTint} stroke={COLORS.lineStrong} />
          <rect x="26" y="26" width="120" height="70" rx="8" fill="#FFFFFF" stroke={COLORS.lineStrong} />
          <text x="38" y="48" fill={COLORS.inkMuted} fontFamily={FONTS.mono} fontSize="10.5" fontWeight="700">GENESIS</text>
          <text x="38" y="68" fill={COLORS.brand} fontFamily={FONTS.mono} fontSize="11" fontWeight="700">2a897a6f…</text>
          <text x="38" y="84" fill={COLORS.inkMid} fontFamily={FONTS.mono} fontSize="10">PA · Luana</text>
          <line x1="146" y1="61" x2="178" y2="61" stroke={COLORS.brand} strokeWidth="2.2" />
          <rect x="178" y="26" width="124" height="70" rx="8" fill={COLORS.brandTint} stroke={COLORS.brand} strokeWidth="1.6" />
          <text x="190" y="48" fill={COLORS.brand} fontFamily={FONTS.mono} fontSize="10.5" fontWeight="700">EVENTO #2</text>
          <text x="190" y="68" fill={COLORS.ink} fontFamily={FONTS.mono} fontSize="11" fontWeight="700">prev→entry</text>
          <text x="190" y="84" fill={COLORS.brand} fontFamily={FONTS.mono} fontSize="10">Cadeia Íntegra ✓</text>
          <rect x="318" y="34" width="118" height="54" rx="8" fill={COLORS.alertTint} stroke={COLORS.alertLine} />
          <text x="330" y="57" fill={COLORS.alert} fontFamily={FONTS.mono} fontSize="11" fontWeight="700">✕ ZERO OCR</text>
          <text x="330" y="74" fill={COLORS.alert} fontFamily={FONTS.mono} fontSize="10">Jurídico Auto</text>
        </svg>
      ),
    },
  ];

  return (
    <AbsoluteFill
      style={{
        background: COLORS.paper,
        padding: "84px 72px 130px",
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
      }}
    >
      <OpticalRegistrationFrame
        sceneTag="SLIDE B · IMUTABILIDADE v0, PYQGIS HITL & DPG GLOBAL"
        scaleLabel="COMPATÍVEL COM Rural-Environmental-Registry/geo-dataset-readiness"
      />

      {/* Title */}
      <div
        style={{
          opacity: hSp,
          transform: `translateY(${interpolate(hSp, [0, 1], [12, 0])}px)`,
        }}
      >
        <Eyebrow text="ENGENHARIA ANTI-RETRABALHO PARA OEMAs & SFB" dotColor={COLORS.brand} />
        <h2
          style={{
            margin: "8px 0 0",
            fontFamily: FONTS.display,
            fontSize: 48,
            fontWeight: 800,
            color: COLORS.ink,
            letterSpacing: -1.5,
            lineHeight: 1.07,
          }}
        >
          Base 2008 intacta, cirurgia só nos deltas e{" "}
          <span style={{ color: COLORS.brand }}>decisão 100% humana</span>.
        </h2>
      </div>

      {/* 3 Architecture Cards */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 22 }}>
        {stages.map((st, idx) => {
          const sp = spring({
            frame: frame - (10 + idx * 12),
            fps,
            config: { damping: 20, stiffness: 95 },
          });
          return (
            <div
              key={st.step}
              style={{
                background: COLORS.surface,
                border: `1.5px solid ${COLORS.line}`,
                borderRadius: 16,
                padding: "22px 22px",
                boxShadow: SHADOWS.card,
                display: "flex",
                flexDirection: "column",
                gap: 12,
                opacity: sp,
                transform: `translateY(${interpolate(sp, [0, 1], [16, 0])}px)`,
              }}
            >
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                <span style={{ fontFamily: FONTS.mono, fontSize: 11.5, fontWeight: 700, color: COLORS.inkMuted }}>
                  {st.step}
                </span>
                <Badge tone={st.badgeTone}>{st.badge}</Badge>
              </div>
              <div>
                <div style={{ fontFamily: FONTS.display, fontSize: 28, fontWeight: 800, color: COLORS.ink }}>
                  {st.title}
                </div>
                <div style={{ fontSize: 15, color: COLORS.inkMuted, marginTop: 2 }}>{st.subtitle}</div>
              </div>
              {st.svg}
              <ul
                style={{
                  margin: "4px 0 0",
                  paddingLeft: 18,
                  fontSize: 15.5,
                  color: COLORS.inkMid,
                  lineHeight: 1.45,
                  display: "flex",
                  flexDirection: "column",
                  gap: 6,
                }}
              >
                {st.points.map((pt) => (
                  <li key={pt}>{pt}</li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>

      {/* UN DPGA Global Portability Strip */}
      <div
        style={{
          background: COLORS.brandTint,
          border: `1.5px solid ${COLORS.brandLine}`,
          borderRadius: 12,
          padding: "14px 22px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 16,
        }}
      >
        <div>
          <span style={{ fontFamily: FONTS.mono, fontSize: 13, fontWeight: 700, color: COLORS.brand }}>
            UN DPGA GLOBAL · PARAMETRIZÁVEL VIA cutoff_date:
          </span>
          <span style={{ fontSize: 15.5, color: COLORS.inkMid, marginLeft: 12 }}>
            Mesmo motor GPL-3.0 sem reescrever código para qualquer marco florestal tropical.
          </span>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <Badge tone="forest">2019-07-31 · CMN 5.303</Badge>
          <Badge tone="forest">2020-12-31 · EUDR</Badge>
          <Badge tone="neutral">CO-RURAL / ID-KPH / CD-RDC</Badge>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * CENA 5: SLIDE C EDITORIAL — LAND-AND-EXPAND D-21 + TCO OEMA
 * ============================================================================ */
const Scene05LandExpandTco: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const hSp = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const lSp = spring({ frame: frame - 12, fps, config: { damping: 20, stiffness: 95 } });
  const rSp = spring({ frame: frame - 22, fps, config: { damping: 20, stiffness: 95 } });

  const saveBar = interpolate(frame, [20, 62], [0, 86], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        background: COLORS.paper,
        padding: "84px 72px 130px",
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
      }}
    >
      <OpticalRegistrationFrame
        sceneTag="SLIDE C · VIABILIDADE FINANCEIRA & TCO OEMA"
        scaleLabel="CLÁUSULA 13.2-PROOF · NÚCLEO 100% GPL-3.0-OR-LATER"
      />

      {/* Title */}
      <div
        style={{
          opacity: hSp,
          transform: `translateY(${interpolate(hSp, [0, 1], [12, 0])}px)`,
        }}
      >
        <Eyebrow text="MODELO DUAL: TCO PÚBLICO ENXUTO + TRAÇÃO PRIVADA D-21" dotColor={COLORS.brand} />
        <h2
          style={{
            margin: "8px 0 0",
            fontFamily: FONTS.display,
            fontSize: 48,
            fontWeight: 800,
            color: COLORS.ink,
            letterSpacing: -1.5,
            lineHeight: 1.07,
          }}
        >
          Núcleo gratuito para OEMAs +{" "}
          <span style={{ color: COLORS.brand }}>Land-and-Expand no PIX e MRR</span>.
        </h2>
      </div>

      {/* 2 Side-by-Side Business Columns */}
      <div style={{ display: "grid", gridTemplateColumns: "0.95fr 1.15fr", gap: 24, alignItems: "stretch" }}>
        {/* LEFT: PUBLIC SECTOR TCO */}
        <div
          style={{
            background: COLORS.surface,
            border: `1.5px solid ${COLORS.line}`,
            borderRadius: 16,
            padding: "24px 26px",
            boxShadow: SHADOWS.card,
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            opacity: lSp,
            transform: `translateY(${interpolate(lSp, [0, 1], [16, 0])}px)`,
          }}
        >
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontFamily: FONTS.mono, fontSize: 12, fontWeight: 700, color: COLORS.brand }}>
                SETOR PÚBLICO · OEMA &amp; SFB
              </span>
              <Badge tone="forest">R$ 0 Licença</Badge>
            </div>
            <div style={{ fontFamily: FONTS.display, fontSize: 32, fontWeight: 800, color: COLORS.ink, marginTop: 8 }}>
              TCO Piloto: R$ 66,8 mil / Ano 1
            </div>
            <p style={{ fontSize: 16, color: COLORS.inkMid, margin: "8px 0 0", lineHeight: 1.45 }}>
              Roda em CPU comum (sem GPU), consome STAC aberto INPE/Sentinel e integra nativamente no QGIS via ACT / CPSI.
            </p>
          </div>

          {/* Cost Comparison Bar Chart */}
          <div style={{ display: "flex", flexDirection: "column", gap: 14, marginTop: 18 }}>
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", fontFamily: FONTS.mono, fontSize: 12.5, color: COLORS.inkMuted }}>
                <span>Remapeamento estadual tradicional (&gt; 2 anos)</span>
                <strong style={{ color: COLORS.alert }}>R$ 500k – R$ 5M+</strong>
              </div>
              <div style={{ height: 14, borderRadius: 7, background: COLORS.alertTint, border: `1px solid ${COLORS.alertLine}`, marginTop: 6, overflow: "hidden" }}>
                <div style={{ width: "100%", height: "100%", background: COLORS.alert, opacity: 0.78 }} />
              </div>
            </div>

            <div>
              <div style={{ display: "flex", justifyContent: "space-between", fontFamily: FONTS.mono, fontSize: 12.5, color: COLORS.inkMuted }}>
                <span>OpenDelta-VHR (Piloto OEMA Ano 1 · GPL-3.0)</span>
                <strong style={{ color: COLORS.brand }}>R$ 66,8 mil</strong>
              </div>
              <div style={{ height: 14, borderRadius: 7, background: COLORS.brandTint, border: `1px solid ${COLORS.brandLine}`, marginTop: 6, overflow: "hidden" }}>
                <div style={{ width: "13%", height: "100%", background: COLORS.brand }} />
              </div>
            </div>

            <div
              style={{
                background: COLORS.brandTint,
                border: `1px solid ${COLORS.brandLine}`,
                borderRadius: 10,
                padding: "12px 16px",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
              }}
            >
              <span style={{ fontSize: 15, fontWeight: 600, color: COLORS.ink }}>
                Economia direta para cofres estaduais
              </span>
              <span style={{ fontFamily: FONTS.display, fontSize: 30, fontWeight: 800, color: COLORS.brand }}>
                &gt; {Math.round(saveBar)}%
              </span>
            </div>
          </div>
        </div>

        {/* RIGHT: PRIVATE LAND-AND-EXPAND */}
        <div
          style={{
            background: COLORS.surface,
            border: `2px solid ${COLORS.brand}`,
            borderRadius: 16,
            padding: "24px 26px",
            boxShadow: SHADOWS.cardElevated,
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            opacity: rSp,
            transform: `translateY(${interpolate(rSp, [0, 1], [16, 0])}px)`,
          }}
        >
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontFamily: FONTS.mono, fontSize: 12, fontWeight: 700, color: COLORS.brand }}>
                MOTOR PRIVADO · COUNTER-POSITIONING D-21
              </span>
              <Badge tone="alert">Demoday 10/06/2027</Badge>
            </div>

            {/* Regulatory Catalyst Strip */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10, marginTop: 12 }}>
              <div style={{ background: COLORS.amberTint, border: `1px solid ${COLORS.amberLine}`, borderRadius: 10, padding: "10px 12px" }}>
                <div style={{ fontFamily: FONTS.mono, fontSize: 11.5, fontWeight: 700, color: COLORS.amber }}>
                  D-20 · 30/06/2027
                </div>
                <div style={{ fontSize: 14.5, fontWeight: 700, color: COLORS.ink }}>EUDR PMEs (Reg. UE 2025/2650)</div>
              </div>
              <div style={{ background: COLORS.alertTint, border: `1px solid ${COLORS.alertLine}`, borderRadius: 10, padding: "10px 12px" }}>
                <div style={{ fontFamily: FONTS.mono, fontSize: 11.5, fontWeight: 700, color: COLORS.alert }}>
                  D-21 · 01/07/2027
                </div>
                <div style={{ fontSize: 14.5, fontWeight: 700, color: COLORS.ink }}>CMN 5.303 (&gt; 4–15 MF)</div>
              </div>
            </div>

            {/* Land -> Expand Funnel */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 32px 1fr", gap: 8, alignItems: "center", marginTop: 16 }}>
              <div style={{ background: COLORS.surfaceTint, border: `1px solid ${COLORS.lineStrong}`, borderRadius: 12, padding: "16px 16px" }}>
                <div style={{ fontFamily: FONTS.mono, fontSize: 11, fontWeight: 700, color: COLORS.inkMuted }}>
                  1. LAND · PIX IMEDIATO
                </div>
                <div style={{ fontFamily: FONTS.display, fontSize: 34, fontWeight: 800, color: COLORS.ink, marginTop: 4 }}>
                  R$ 299
                </div>
                <div style={{ fontSize: 14.5, fontWeight: 700, color: COLORS.brand }}>Dossiê Visual 2 m</div>
                <div style={{ fontSize: 13.5, color: COLORS.inkMid, marginTop: 4, lineHeight: 1.38 }}>
                  Prova 2 m + PEC-PCD + SHA-256 pronta para <strong>ART</strong> de engenheiro florestal.
                </div>
              </div>

              <div style={{ textAlign: "center", fontFamily: FONTS.display, fontSize: 28, fontWeight: 800, color: COLORS.brand }}>
                →
              </div>

              <div style={{ background: COLORS.brandTint, border: `1.5px solid ${COLORS.brand}`, borderRadius: 12, padding: "16px 16px" }}>
                <div style={{ fontFamily: FONTS.mono, fontSize: 11, fontWeight: 700, color: COLORS.brand }}>
                  2. EXPAND · MRR RECORRENTE
                </div>
                <div style={{ fontFamily: FONTS.display, fontSize: 34, fontWeight: 800, color: COLORS.brand, marginTop: 4 }}>
                  R$ 1.290<span style={{ fontSize: 16 }}>/mês</span>
                </div>
                <div style={{ fontSize: 14.5, fontWeight: 700, color: COLORS.ink }}>Escudo Carteira 01/07</div>
                <div style={{ fontSize: 13.5, color: COLORS.inkMid, marginTop: 4, lineHeight: 1.38 }}>
                  Monitoramento e dossiês para advogados agrários e consultorias PRA.
                </div>
              </div>
            </div>
          </div>

          {/* Bottom Economics Strip */}
          <div
            style={{
              marginTop: 16,
              paddingTop: 12,
              borderTop: `1px solid ${COLORS.line}`,
              display: "flex",
              justifyContent: "space-between",
              fontFamily: FONTS.mono,
              fontSize: 13,
              color: COLORS.inkMid,
            }}
          >
            <span>
              Breakeven: <strong style={{ color: COLORS.brand }}>24 escritórios</strong>
            </span>
            <span>
              Margem op.: <strong style={{ color: COLORS.brand }}>58–66%</strong>
            </span>
            <span>
              Código: <strong style={{ color: COLORS.ink }}>100% GPL-3.0</strong>
            </span>
          </div>
        </div>
      </div>

      {/* Bottom Legal & Open Source Guarantee */}
      <div
        style={{
          background: COLORS.ink,
          color: COLORS.chalk,
          borderRadius: 12,
          padding: "12px 22px",
          display: "flex",
          justifyContent: "space-between",
          fontFamily: FONTS.mono,
          fontSize: 13,
        }}
      >
        <span>Cláusula 13.2-proof: nenhuma linha do núcleo aberto é fechada para monetizar.</span>
        <span style={{ color: COLORS.sage }}>Serviços gerenciados + SLA + ART-ready Dossiê 2 m</span>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * CENA 6: ENCERRAMENTO & PONTE AO PROTÓTIPO (#0D1B16)
 * ============================================================================ */
const Scene06CtaPontePrototipo: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 22, stiffness: 95 } });
  const s1 = spring({ frame: frame - 14, fps, config: { damping: 20, stiffness: 100 } });
  const s2 = spring({ frame: frame - 26, fps, config: { damping: 20, stiffness: 100 } });

  const cards = [
    {
      eyebrow: "LICENÇA & CONFORMIDADE",
      val: "GPL-3.0-or-later",
      sub: "Cláusula 13.2-proof · Alinhado aos 9 indicadores UN DPGA · Zero lock-in",
    },
    {
      eyebrow: "ENGENHARIA VERIFICADA",
      val: "21 Testes · 2 Biomas",
      sub: "BA (97,7% PRODES · RMSE 2,99 m) + PA (+9,24 m · RMSE 2,17 m · SAR)",
    },
    {
      eyebrow: "PLANO 90 DIAS · FASE 2",
      val: "OEMA + D-21 + EUDR",
      sub: "1 ACT OEMA no QGIS · Tração PIX/MRR pré-01/07 · 3º piloto internacional",
    },
  ];

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        padding: "78px 88px 134px",
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        alignItems: "center",
        textAlign: "center",
      }}
    >
      <TopographicWatermark align="center" />

      <div
        style={{
          position: "relative",
          zIndex: 2,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          opacity: s0,
          transform: `translateY(${interpolate(s0, [0, 1], [16, 0])}px)`,
        }}
      >
        <Eyebrow text="INOVACAR · DESAFIO 2 · PRONTO PARA A FASE 2" dark dotColor={COLORS.brandBright} />
        <div style={{ display: "flex", alignItems: "center", gap: 22, marginTop: 22 }}>
          <OpenDeltaMark size={68} dark />
          <h2
            style={{
              margin: 0,
              fontFamily: FONTS.display,
              fontSize: 74,
              fontWeight: 800,
              color: COLORS.chalk,
              letterSpacing: -2.0,
            }}
          >
            OpenDelta<span style={{ color: COLORS.sage }}>-VHR</span>
          </h2>
        </div>
        <p style={{ margin: "16px 0 0", fontSize: 23, color: COLORS.chalkMuted, maxWidth: 1100 }}>
          Atualização cartográfica soberana pós-NICFI — rigor PEC-PCD e ISO 19157 sem pixels sintéticos.
        </p>
      </div>

      {/* 3 Proof Cards */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          width: "100%",
          display: "grid",
          gridTemplateColumns: "repeat(3, 1fr)",
          gap: 22,
          opacity: s1,
          transform: `translateY(${interpolate(s1, [0, 1], [14, 0])}px)`,
        }}
      >
        {cards.map((c) => (
          <div
            key={c.eyebrow}
            style={{
              background: COLORS.darkSurface,
              border: `1px solid ${COLORS.darkLineStrong}`,
              borderRadius: 16,
              padding: "24px 24px",
              textAlign: "left",
            }}
          >
            <div style={{ fontFamily: FONTS.mono, fontSize: 12, fontWeight: 700, color: COLORS.sage, letterSpacing: 1 }}>
              {c.eyebrow}
            </div>
            <div style={{ fontFamily: FONTS.display, fontSize: 30, fontWeight: 800, color: COLORS.chalk, marginTop: 8 }}>
              {c.val}
            </div>
            <div style={{ fontSize: 15.5, color: COLORS.chalkMuted, marginTop: 8, lineHeight: 1.45 }}>
              {c.sub}
            </div>
          </div>
        ))}
      </div>

      {/* Bridge CTA to Video 2 */}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          background: COLORS.chalk,
          color: COLORS.ink,
          borderRadius: 999,
          padding: "18px 38px",
          display: "inline-flex",
          alignItems: "center",
          gap: 16,
          fontSize: 21,
          fontWeight: 700,
          boxShadow: SHADOWS.caption,
          opacity: s2,
          transform: `translateY(${interpolate(s2, [0, 1], [12, 0])}px)`,
        }}
      >
        <span
          style={{
            background: COLORS.brand,
            color: "#FFFFFF",
            borderRadius: 999,
            padding: "5px 14px",
            fontFamily: FONTS.mono,
            fontSize: 14,
            fontWeight: 700,
          }}
        >
          ▶ VÍDEO 2 · PROTÓTIPO
        </span>
        <span>
          Veja agora o Web Workbench 2 m, Sentinel-1 SAR e Fila HITL SHA-256 ao vivo
        </span>
      </div>
    </AbsoluteFill>
  );
};

/* ============================================================================
 * SHELL PRINCIPAL DO VÍDEO 1 (PITCH EXECUTIVO)
 * ============================================================================ */
const SceneFade: React.FC<{
  durationInFrames: number;
  children: React.ReactNode;
}> = ({ durationInFrames, children }) => {
  const frame = useCurrentFrame();
  const fadeIn = interpolate(frame, [0, 10], [0, 1], { extrapolateRight: "clamp" });
  const fadeOut = interpolate(
    frame,
    [durationInFrames - 8, durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp" }
  );
  return <AbsoluteFill style={{ opacity: Math.min(fadeIn, fadeOut) }}>{children}</AbsoluteFill>;
};

export const OpenDeltaPitchVideo: React.FC<VideoProps> = ({
  voiceEnabled = true,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const curSec = frame / fps;

  const [fontHandle] = useState(() => delayRender("Loading editorial fonts"));
  useEffect(() => {
    let settled = false;
    const done = () => {
      if (!settled) {
        settled = true;
        continueRender(fontHandle);
      }
    };
    const timeout = setTimeout(done, 4000);
    if (typeof document !== "undefined" && document.fonts) {
      Promise.all([
        document.fonts.load('800 48px "Bricolage Grotesque"'),
        document.fonts.load('500 20px "DM Sans"'),
        document.fonts.load('600 20px "JetBrains Mono"'),
        document.fonts.ready,
      ])
        .then(() => {
          clearTimeout(timeout);
          done();
        })
        .catch(() => {
          clearTimeout(timeout);
          done();
        });
    } else {
      clearTimeout(timeout);
      done();
    }
    return () => clearTimeout(timeout);
  }, [fontHandle]);

  const activeScene =
    timeline.scenes.find(
      (s) => frame >= s.start_frame && frame < s.start_frame + s.duration_frames
    ) ||
    (frame < timeline.scenes[0].start_frame
      ? timeline.scenes[0]
      : timeline.scenes[timeline.scenes.length - 1]);

  const isDark = DARK_SCENES.has(activeScene.id);
  const localSec = Math.max(0, curSec - activeScene.start_s);
  const activeCaption = activeScene.captions.find(
    (c) => localSec >= c.start - 0.05 && localSec <= c.end + 0.25
  );

  const fmtTime = (sec: number) => {
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${s.toString().padStart(2, "0")}`;
  };

  const renderScene = (id: string) => {
    switch (id) {
      case "V1_01_apagao_pos_nicfi":
        return <Scene01ApagaoPosNicfi />;
      case "V1_02_cascata_4_sensores":
        return <Scene02Cascata4Sensores />;
      case "V1_03_resultados_ba_pa":
        return <Scene03ResultadosBaPa />;
      case "V1_04_cirurgia_v0_hitl":
        return <Scene04CirurgiaV0Hitl />;
      case "V1_05_land_expand_tco":
        return <Scene05LandExpandTco />;
      case "V1_06_cta_ponte_prototipo":
        return <Scene06CtaPontePrototipo />;
      default:
        return null;
    }
  };

  return (
    <AbsoluteFill style={{ background: COLORS.darkBg, fontFamily: FONTS.body }}>
      <Audio src={staticFile(timeline.bgm_file)} volume={0.44} />

      {timeline.scenes.map((scene) => (
        <Sequence
          key={scene.id}
          from={scene.start_frame}
          durationInFrames={scene.duration_frames}
        >
          <SceneFade durationInFrames={scene.duration_frames}>
            {renderScene(scene.id)}
          </SceneFade>
          {voiceEnabled && <Audio src={staticFile(scene.audio_file)} volume={1.0} />}
        </Sequence>
      ))}

      {/* EDITORIAL CAPTION & CHAPTER BAR */}
      <div
        style={{
          position: "absolute",
          bottom: 22,
          left: 36,
          right: 36,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 18,
          zIndex: 30,
          pointerEvents: "none",
        }}
      >
        <div
          style={{
            background: isDark ? "rgba(19, 38, 31, 0.92)" : "rgba(17, 22, 19, 0.90)",
            border: "1px solid rgba(134, 168, 150, 0.28)",
            borderLeft: `4px solid ${COLORS.brandBright}`,
            borderRadius: 10,
            padding: "9px 15px",
            display: "flex",
            flexDirection: "column",
            gap: 2,
            minWidth: 270,
            flexShrink: 0,
            boxShadow: SHADOWS.caption,
          }}
        >
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              gap: 12,
              fontFamily: FONTS.mono,
              fontSize: 11,
              fontWeight: 700,
              color: COLORS.sage,
              letterSpacing: 0.8,
              textTransform: "uppercase",
            }}
          >
            <span>PITCH · DESAFIO 2</span>
            <span style={{ fontVariantNumeric: "tabular-nums", color: COLORS.chalkMuted }}>
              {fmtTime(curSec)}/{fmtTime(timeline.total_seconds)}
            </span>
          </div>
          <div
            style={{
              fontFamily: FONTS.display,
              fontSize: 15,
              fontWeight: 700,
              color: COLORS.chalk,
              whiteSpace: "nowrap",
            }}
          >
            {activeScene.chapter}
          </div>
        </div>

        {activeCaption && (
          <div style={{ flex: 1, display: "flex", justifyContent: "center" }}>
            <div
              style={{
                background: COLORS.captionBg,
                border: "1px solid rgba(134, 168, 150, 0.24)",
                color: COLORS.captionText,
                fontFamily: FONTS.body,
                fontSize: 19.5,
                fontWeight: 500,
                padding: "10px 24px",
                borderRadius: 10,
                textAlign: "center",
                lineHeight: 1.35,
                maxWidth: 1440,
                boxShadow: SHADOWS.caption,
              }}
            >
              {activeCaption.text}
            </div>
          </div>
        )}
      </div>

      {/* 3PX FOREST GREEN SEGMENTED PROGRESS BAR */}
      <div
        style={{
          position: "absolute",
          bottom: 7,
          left: 36,
          right: 36,
          display: "flex",
          gap: 6,
          zIndex: 35,
        }}
      >
        {timeline.scenes.map((s) => {
          const pct = interpolate(
            frame,
            [s.start_frame, s.start_frame + s.duration_frames],
            [0, 100],
            { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
          );
          return (
            <div
              key={s.id}
              style={{
                flex: s.duration_frames,
                height: 3,
                background: isDark ? "rgba(244, 246, 243, 0.22)" : "rgba(17, 22, 19, 0.16)",
                borderRadius: 2,
                overflow: "hidden",
              }}
            >
              <div
                style={{
                  width: `${pct}%`,
                  height: "100%",
                  background: isDark ? COLORS.brandBright : COLORS.brand,
                }}
              />
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
