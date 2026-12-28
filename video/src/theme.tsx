import React from "react";

export const COLORS = {
  // Cartographic Monochrome — Light Editorial Paper
  paper: "#F6F7F5",
  surface: "#FFFFFF",
  surfaceTint: "#EEF1ED",
  line: "#DCE2DC",
  lineStrong: "#C4CFC5",
  ink: "#111613",
  inkMid: "#36443D",
  inkMuted: "#5A6961",

  // Dark Editorial Bookends (Deep Matte Forest)
  darkBg: "#0D1B16",
  darkSurface: "#13261F",
  darkCard: "#172E26",
  darkLine: "rgba(244, 246, 243, 0.13)",
  darkLineStrong: "rgba(134, 168, 150, 0.32)",
  chalk: "#F4F6F3",
  chalkMuted: "#B8C7BF",
  sage: "#86A896",

  // Forest Brand Accent
  brand: "#166534",
  brandBright: "#22C55E",
  brandTint: "#EAF4EE",
  brandLine: "rgba(22, 101, 52, 0.30)",

  // Crimson Alert / Discrepancy / Forbidden Sources
  alert: "#B91C1C",
  alertTint: "#FEF2F2",
  alertLine: "rgba(185, 28, 28, 0.28)",

  // Amber Caveat (SAR Transparent Warning)
  amber: "#B45309",
  amberTint: "#FFFBEB",
  amberLine: "rgba(180, 83, 9, 0.30)",

  // Captions
  captionBg: "rgba(17, 22, 19, 0.92)",
  captionText: "#F6F7F5",
} as const;

export const FONTS = {
  display: '"Bricolage Grotesque", "DM Sans", system-ui, sans-serif',
  body: '"DM Sans", system-ui, -apple-system, sans-serif',
  mono: '"JetBrains Mono", ui-monospace, SFMono-Regular, monospace',
} as const;

export const SHADOWS = {
  card: "0 6px 20px rgba(17, 22, 19, 0.055)",
  cardElevated: "0 14px 36px rgba(17, 22, 19, 0.09)",
  caption: "0 8px 24px rgba(13, 27, 22, 0.28)",
} as const;

/**
 * OpenDelta-VHR optical split-curtain brand mark (consistent with Web Workbench :8502).
 */
export const OpenDeltaMark: React.FC<{ size?: number; dark?: boolean }> = ({
  size = 40,
  dark = false,
}) => (
  <div
    style={{
      width: size,
      height: size,
      borderRadius: Math.round(size * 0.24),
      background: dark ? COLORS.darkSurface : COLORS.surface,
      border: `1.5px solid ${dark ? COLORS.darkLineStrong : COLORS.lineStrong}`,
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      flexShrink: 0,
    }}
  >
    <svg
      width={Math.round(size * 0.68)}
      height={Math.round(size * 0.68)}
      viewBox="0 0 28 28"
      fill="none"
    >
      <rect
        x="2"
        y="2"
        width="24"
        height="24"
        rx="4"
        stroke={dark ? COLORS.chalk : COLORS.ink}
        strokeWidth="1.9"
      />
      <line
        x1="14"
        y1="2"
        x2="14"
        y2="26"
        stroke={dark ? COLORS.brandBright : COLORS.brand}
        strokeWidth="2.2"
      />
      <path
        d="M5 19 L11 11 L17 15 L23 8"
        stroke={dark ? COLORS.chalk : COLORS.ink}
        strokeWidth="1.9"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle
        cx="14"
        cy="13"
        r="2.4"
        fill={dark ? COLORS.brandBright : COLORS.brand}
      />
    </svg>
  </div>
);

/**
 * Subtle cartographic contour watermark for dark editorial scenes.
 */
export const TopographicWatermark: React.FC<{ align?: "right" | "center" }> = ({
  align = "right",
}) => (
  <svg
    width="1920"
    height="1080"
    viewBox="0 0 1920 1080"
    fill="none"
    style={{
      position: "absolute",
      inset: 0,
      pointerEvents: "none",
      opacity: 0.08,
    }}
  >
    <g
      stroke={COLORS.sage}
      strokeWidth="1"
      transform={align === "right" ? "translate(420, -40)" : "translate(0, 0)"}
    >
      <ellipse cx="960" cy="540" rx="760" ry="440" />
      <ellipse cx="960" cy="540" rx="640" ry="360" />
      <ellipse cx="960" cy="540" rx="520" ry="285" />
      <ellipse cx="960" cy="540" rx="400" ry="215" />
      <ellipse cx="960" cy="540" rx="285" ry="150" />
      <ellipse cx="960" cy="540" rx="175" ry="92" />
      <line x1="120" y1="540" x2="1800" y2="540" strokeDasharray="4 8" />
      <line x1="960" y1="60" x2="960" y2="1020" strokeDasharray="4 8" />
    </g>
  </svg>
);

/**
 * Signature element: Photogrammetric optical registration frame & scale ticks
 * grounding every light editorial scene in real 2m cartographic metrology.
 */
export const OpticalRegistrationFrame: React.FC<{
  sceneTag: string;
  scaleLabel?: string;
}> = ({ sceneTag, scaleLabel = "GSD 2,0 m · EPSG:4326 · GPL-3.0-or-later" }) => (
  <svg
    width="1920"
    height="1080"
    viewBox="0 0 1920 1080"
    fill="none"
    style={{
      position: "absolute",
      inset: 0,
      pointerEvents: "none",
    }}
  >
    {/* Top editorial hairline */}
    <line x1="68" y1="62" x2="1852" y2="62" stroke={COLORS.line} strokeWidth="1" />
    {/* Corner photogrammetric fiducial crosshairs */}
    <g stroke={COLORS.lineStrong} strokeWidth="1.2">
      <line x1="60" y1="62" x2="76" y2="62" />
      <line x1="68" y1="54" x2="68" y2="70" />
      <line x1="1844" y1="62" x2="1860" y2="62" />
      <line x1="1852" y1="54" x2="1852" y2="70" />
    </g>
    {/* Micro 2m scale ruler ticks top-center */}
    <g stroke={COLORS.lineStrong} strokeWidth="1">
      {[0, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => (
        <line
          key={i}
          x1={880 + i * 20}
          y1="56"
          x2={880 + i * 20}
          y2={i % 4 === 0 ? "62" : "59"}
        />
      ))}
    </g>
    {/* Top-left & top-right mono telemetry labels */}
    <text
      x="88"
      y="46"
      fill={COLORS.inkMuted}
      fontFamily={FONTS.mono}
      fontSize="12"
      fontWeight="600"
      letterSpacing="1.3"
    >
      OPENDELTA-VHR · {sceneTag.toUpperCase()}
    </text>
    <text
      x="1832"
      y="46"
      textAnchor="end"
      fill={COLORS.inkMuted}
      fontFamily={FONTS.mono}
      fontSize="12"
      fontWeight="500"
      letterSpacing="0.6"
    >
      {scaleLabel}
    </text>
  </svg>
);

export const Eyebrow: React.FC<{
  text: string;
  dark?: boolean;
  dotColor?: string;
}> = ({ text, dark = false, dotColor }) => (
  <div
    style={{
      display: "inline-flex",
      alignItems: "center",
      gap: 9,
      fontFamily: FONTS.mono,
      fontSize: 13,
      fontWeight: 700,
      letterSpacing: 1.6,
      textTransform: "uppercase",
      color: dark ? COLORS.sage : COLORS.brand,
    }}
  >
    {dotColor && (
      <span
        style={{
          width: 7,
          height: 7,
          borderRadius: 99,
          background: dotColor,
          display: "inline-block",
          flexShrink: 0,
        }}
      />
    )}
    {text}
  </div>
);

export const Badge: React.FC<{
  children: React.ReactNode;
  tone?: "forest" | "alert" | "amber" | "neutral" | "dark";
}> = ({ children, tone = "neutral" }) => {
  const map = {
    forest: { bg: COLORS.brandTint, fg: COLORS.brand, bd: COLORS.brandLine },
    alert: { bg: COLORS.alertTint, fg: COLORS.alert, bd: COLORS.alertLine },
    amber: { bg: COLORS.amberTint, fg: COLORS.amber, bd: COLORS.amberLine },
    neutral: { bg: COLORS.surfaceTint, fg: COLORS.inkMid, bd: COLORS.lineStrong },
    dark: { bg: COLORS.darkSurface, fg: COLORS.sage, bd: COLORS.darkLineStrong },
  }[tone];
  return (
    <span
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 6,
        padding: "5px 12px",
        borderRadius: 999,
        background: map.bg,
        color: map.fg,
        border: `1px solid ${map.bd}`,
        fontFamily: FONTS.mono,
        fontSize: 12.5,
        fontWeight: 600,
        whiteSpace: "nowrap",
      }}
    >
      {children}
    </span>
  );
};
