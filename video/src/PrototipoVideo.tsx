import React, { useEffect, useState } from "react";
import {
  AbsoluteFill,
  Audio,
  OffthreadVideo,
  Sequence,
  continueRender,
  delayRender,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import timeline from "../public/timeline_prototipo.json";
import capturesManifest from "../public/captures/captures_manifest.json";
import {
  COLORS,
  FONTS,
  OpenDeltaMark,
  SHADOWS,
  TopographicWatermark,
} from "./theme";
import type { VideoProps } from "./PitchVideo";

const BOOKEND_IDS = new Set(["V2_01_abertura", "V2_07_encerramento"]);

const CLIP_MAP: Record<string, string> = {
  V2_02_slider_ba_cerrado: "clip_01_ba_comparator",
  V2_03_slider_pa_amazonia_sar: "clip_02_pa_amazonia_sar",
  V2_04_fila_hitl_sha256: "clip_03_hitl_sha256",
  V2_05_dossie_e_deltapack: "clip_04_dossier_deltapack",
  V2_06_byokey_e_dpg_global: "clip_05_byokey_dpg",
};

const clipMetaByName = new Map(
  capturesManifest.map((item) => [item.name, item])
);

const OpeningCard: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const s1 = spring({ frame: frame - 14, fps, config: { damping: 20, stiffness: 100 } });

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        padding: "70px 100px 135px",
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
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 10,
            fontFamily: FONTS.mono,
            fontSize: 13.5,
            fontWeight: 700,
            letterSpacing: 2,
            textTransform: "uppercase",
            color: COLORS.sage,
          }}
        >
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: 99,
              background: COLORS.brandBright,
            }}
          />
          INOVACAR · DESAFIO 2 · DEMONSTRAÇÃO TÉCNICA AO VIVO
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 22, marginTop: 26 }}>
          <OpenDeltaMark size={68} dark />
          <h1
            style={{
              margin: 0,
              fontFamily: FONTS.display,
              fontSize: 78,
              fontWeight: 800,
              color: COLORS.chalk,
              letterSpacing: -2.2,
              lineHeight: 1.02,
            }}
          >
            OpenDelta<span style={{ color: COLORS.sage }}>-VHR</span>
          </h1>
        </div>

        <p
          style={{
            margin: "22px 0 0",
            fontSize: 25,
            color: COLORS.chalkMuted,
            maxWidth: 1260,
            lineHeight: 1.4,
          }}
        >
          <strong style={{ color: COLORS.chalk }}>Web Workbench Cartográfico 2 m</strong> ·{" "}
          CBERS-4A WPM L4 Pós-NICFI · Sentinel-1 RTC SAR ·{" "}
          <strong style={{ color: COLORS.sage }}>Fila HITL SHA-256</strong>
        </p>
      </div>

      <div
        style={{
          position: "relative",
          zIndex: 2,
          marginTop: 40,
          display: "inline-flex",
          alignItems: "center",
          gap: 18,
          background: COLORS.darkSurface,
          border: `1px solid ${COLORS.darkLineStrong}`,
          borderRadius: 999,
          padding: "13px 32px",
          fontFamily: FONTS.mono,
          fontSize: 16,
          fontWeight: 600,
          color: COLORS.chalk,
          opacity: s1,
          transform: `translateY(${interpolate(s1, [0, 1], [12, 0])}px)`,
        }}
      >
        <span style={{ color: COLORS.brandBright }}>● AO VIVO :8502</span>
        <span style={{ color: COLORS.darkLineStrong }}>·</span>
        <span>GPL-3.0-or-later</span>
        <span style={{ color: COLORS.darkLineStrong }}>·</span>
        <span>São Desidério/BA &amp; Moju/PA</span>
        <span style={{ color: COLORS.darkLineStrong }}>·</span>
        <span>Tela Real 1080p</span>
      </div>
    </AbsoluteFill>
  );
};

const ClosingCard: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s0 = spring({ frame, fps, config: { damping: 22, stiffness: 100 } });
  const s1 = spring({ frame: frame - 14, fps, config: { damping: 20, stiffness: 100 } });

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        fontFamily: FONTS.body,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        padding: "70px 100px 135px",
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
        <div
          style={{
            fontFamily: FONTS.mono,
            fontSize: 13.5,
            fontWeight: 700,
            letterSpacing: 2,
            textTransform: "uppercase",
            color: COLORS.sage,
          }}
        >
          100% CÓDIGO ABERTO GPL-3.0-OR-LATER · PÓS-NICFI SOBERANO · ZERO OCR JURÍDICO
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 22, marginTop: 24 }}>
          <OpenDeltaMark size={66} dark />
          <h1
            style={{
              margin: 0,
              fontFamily: FONTS.display,
              fontSize: 76,
              fontWeight: 800,
              color: COLORS.chalk,
              letterSpacing: -2.0,
              lineHeight: 1.02,
            }}
          >
            OpenDelta<span style={{ color: COLORS.sage }}>-VHR</span>
          </h1>
        </div>

        <p
          style={{
            margin: "20px 0 0",
            fontSize: 23,
            color: COLORS.chalkMuted,
            maxWidth: 1260,
            lineHeight: 1.42,
          }}
        >
          CBERS-4A WPM L4 (2 m real) · Corregistro PEC-PCD · Fallback Sentinel-1 SAR · DeltaPack v1 · Plugin PyQGIS HITL · UN DPGA
        </p>
      </div>

      <div
        style={{
          position: "relative",
          zIndex: 2,
          marginTop: 40,
          display: "inline-flex",
          alignItems: "center",
          gap: 18,
          background: COLORS.chalk,
          color: COLORS.ink,
          borderRadius: 999,
          padding: "16px 38px",
          fontSize: 19,
          fontWeight: 700,
          opacity: s1,
          transform: `translateY(${interpolate(s1, [0, 1], [12, 0])}px)`,
        }}
      >
        <span style={{ fontFamily: FONTS.mono, color: COLORS.brand }}>21 Testes Passando</span>
        <span style={{ color: COLORS.lineStrong }}>|</span>
        <span>ISO 19157: 100/100 (BA &amp; PA)</span>
        <span style={{ color: COLORS.lineStrong }}>|</span>
        <span style={{ color: COLORS.inkMuted, fontWeight: 600 }}>InovaCAR · Desafio 2</span>
      </div>
    </AbsoluteFill>
  );
};

const FullScreenCapture: React.FC<{
  videoSrc: string;
  playbackRate: number;
}> = ({ videoSrc, playbackRate }) => (
  <AbsoluteFill style={{ background: COLORS.paper }}>
    <OffthreadVideo
      src={staticFile(videoSrc)}
      startFrom={0}
      playbackRate={playbackRate}
      muted
      style={{
        width: "100%",
        height: "100%",
        objectFit: "cover",
      }}
    />
  </AbsoluteFill>
);

const SceneFade: React.FC<{
  durationInFrames: number;
  children: React.ReactNode;
}> = ({ durationInFrames, children }) => {
  const frame = useCurrentFrame();
  const fadeIn = interpolate(frame, [0, 8], [0, 1], { extrapolateRight: "clamp" });
  const fadeOut = interpolate(
    frame,
    [durationInFrames - 6, durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp" }
  );
  return <AbsoluteFill style={{ opacity: Math.min(fadeIn, fadeOut) }}>{children}</AbsoluteFill>;
};

export const OpenDeltaPrototipoVideo: React.FC<VideoProps> = ({
  voiceEnabled = true,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const curSec = frame / fps;
  const liveDotOpacity = 0.45 + 0.55 * (0.5 + 0.5 * Math.sin(frame / 10));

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

  const isBookend = BOOKEND_IDS.has(activeScene.id);
  const localSec = Math.max(0, curSec - activeScene.start_s);
  const activeCaption = activeScene.captions.find(
    (c) => localSec >= c.start - 0.05 && localSec <= c.end + 0.25
  );

  const fmtTime = (sec: number) => {
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${s.toString().padStart(2, "0")}`;
  };

  const renderScene = (id: string, durationInFrames: number) => {
    if (id === "V2_01_abertura") return <OpeningCard />;
    if (id === "V2_07_encerramento") return <ClosingCard />;

    const clipName = CLIP_MAP[id];
    const meta = clipMetaByName.get(clipName);
    const durSec = durationInFrames / fps;
    const clipDur = meta ? Math.max(4.0, meta.duration_s - 0.35) : durSec;
    // Scale playback rate smoothly so the entire recorded flow maps cleanly into the scene window
    const rate = Math.max(0.55, Math.min(1.65, clipDur / Math.max(1, durSec)));
    return (
      <FullScreenCapture
        videoSrc={meta ? meta.file : `captures/${clipName}.mp4`}
        playbackRate={rate}
      />
    );
  };

  return (
    <AbsoluteFill
      style={{
        background: COLORS.darkBg,
        fontFamily: FONTS.body,
        color: COLORS.chalk,
      }}
    >
      <Audio src={staticFile(timeline.bgm_file)} volume={0.44} />

      {timeline.scenes.map((scene) => (
        <Sequence
          key={scene.id}
          from={scene.start_frame}
          durationInFrames={scene.duration_frames}
        >
          <SceneFade durationInFrames={scene.duration_frames}>
            {renderScene(scene.id, scene.duration_frames)}
          </SceneFade>
          {voiceEnabled && <Audio src={staticFile(scene.audio_file)} volume={1.0} />}
        </Sequence>
      ))}

      {/* DISCREET BROADCAST LOWER-THIRD & CLEAN CAPTIONS */}
      <div
        style={{
          position: "absolute",
          bottom: 20,
          left: 24,
          right: 24,
          display: "flex",
          alignItems: "flex-end",
          justifyContent: "space-between",
          gap: 16,
          zIndex: 30,
          pointerEvents: "none",
        }}
      >
        {!isBookend ? (
          <div
            style={{
              background: "rgba(17, 22, 19, 0.91)",
              border: "1px solid rgba(134, 168, 150, 0.28)",
              borderLeft: `4px solid ${COLORS.brandBright}`,
              borderRadius: 10,
              padding: "9px 16px",
              display: "flex",
              flexDirection: "column",
              gap: 3,
              minWidth: 420,
              maxWidth: 560,
              overflow: "hidden",
              boxShadow: SHADOWS.caption,
              flexShrink: 0,
            }}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: 12,
                fontFamily: FONTS.mono,
                fontSize: 11,
                fontWeight: 700,
                letterSpacing: 0.7,
                color: COLORS.sage,
                textTransform: "uppercase",
                whiteSpace: "nowrap",
                overflow: "hidden",
              }}
            >
              <span
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 6,
                  minWidth: 0,
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                }}
              >
                <span
                  style={{
                    width: 6,
                    height: 6,
                    borderRadius: 99,
                    background: COLORS.brandBright,
                    opacity: liveDotOpacity,
                    flexShrink: 0,
                  }}
                />
                <span style={{ overflow: "hidden", textOverflow: "ellipsis" }}>
                  WORKBENCH :8502 · {activeScene.chapter}
                </span>
              </span>
              <span
                style={{
                  fontVariantNumeric: "tabular-nums",
                  color: COLORS.chalkMuted,
                  flexShrink: 0,
                }}
              >
                {fmtTime(curSec)}/{fmtTime(timeline.total_seconds)}
              </span>
            </div>
            <div
              style={{
                fontFamily: FONTS.display,
                fontSize: 15,
                fontWeight: 700,
                color: COLORS.chalk,
                letterSpacing: -0.25,
                lineHeight: 1.2,
                whiteSpace: "nowrap",
                overflow: "hidden",
                textOverflow: "ellipsis",
              }}
            >
              {activeScene.title}
            </div>
          </div>
        ) : (
          <div />
        )}

        {activeCaption && (
          <div
            style={{
              flex: 1,
              display: "flex",
              justifyContent: isBookend ? "center" : "flex-end",
            }}
          >
            <div
              style={{
                background: COLORS.captionBg,
                border: "1px solid rgba(134, 168, 150, 0.24)",
                color: COLORS.captionText,
                fontFamily: FONTS.body,
                fontSize: 19.5,
                fontWeight: 500,
                padding: "10px 22px",
                borderRadius: 10,
                textAlign: isBookend ? "center" : "left",
                lineHeight: 1.35,
                maxWidth: isBookend ? 1420 : 1340,
                boxShadow: SHADOWS.caption,
                letterSpacing: -0.1,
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
          left: 24,
          right: 24,
          display: "flex",
          gap: 5,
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
                background: "rgba(244, 246, 243, 0.22)",
                borderRadius: 2,
                overflow: "hidden",
              }}
            >
              <div style={{ width: `${pct}%`, height: "100%", background: COLORS.brandBright }} />
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
