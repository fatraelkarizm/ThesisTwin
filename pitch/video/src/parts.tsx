import type { CSSProperties, ReactNode } from "react";
import { AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { FPS, LINES, SPEAKERS } from "./script";
import { C, SANS, SERIF } from "./theme";

/** Muncul halus: naik sedikit dan memudar masuk, mulai `delay` detik setelah adegan dimulai. */
export function useEnter(delay = 0) {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - delay * fps, fps, config: { damping: 200 } });
  return { opacity: p, transform: `translateY(${(1 - p) * 24}px)` } satisfies CSSProperties;
}

export function Paper({ children }: { children: ReactNode }) {
  return (
    <AbsoluteFill style={{ background: C.paper, fontFamily: SANS, color: C.ink }}>{children}</AbsoluteFill>
  );
}

/** Subtitle global: siapa yang bicara dan kalimatnya, sesuai timeline di script.ts. */
export function Subtitles() {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const line = LINES.find((l) => t >= l.from && t < l.to);
  if (!line) return null;
  const local = (t - line.from) * FPS;
  const fade = interpolate(local, [0, 6], [0, 1], { extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 44 }}>
      <div
        style={{
          opacity: fade,
          maxWidth: 1500,
          display: "flex",
          gap: 18,
          alignItems: "baseline",
          background: "rgba(29,31,36,0.88)",
          color: "#fff",
          padding: "18px 28px",
          borderRadius: 12,
          fontFamily: SANS,
          fontSize: 34,
          lineHeight: 1.35,
        }}
      >
        <span
          style={{
            flexShrink: 0,
            fontSize: 22,
            fontWeight: 600,
            letterSpacing: 0.3,
            color: line.speaker === "A" ? "#a7d7c0" : "#f2c9a5",
          }}
        >
          {SPEAKERS[line.speaker]}
        </span>
        <span>{line.text}</span>
      </div>
    </AbsoluteFill>
  );
}

export function Kicker({ children, delay = 0 }: { children: ReactNode; delay?: number }) {
  return (
    <div style={{ ...useEnter(delay), fontSize: 26, fontWeight: 600, color: C.brand, marginBottom: 14 }}>
      {children}
    </div>
  );
}

export function Heading({ children, delay = 0, size = 72 }: { children: ReactNode; delay?: number; size?: number }) {
  return (
    <div style={{ ...useEnter(delay), fontFamily: SERIF, fontSize: size, fontWeight: 600, lineHeight: 1.15 }}>
      {children}
    </div>
  );
}

export interface Highlight {
  x: number; // koordinat piksel pada tangkapan layar asli (1920×893)
  y: number;
  w: number;
  h: number;
  at: number; // detik sejak adegan dimulai
  label?: string;
  labelSide?: "top" | "below" | "right"; // posisi label agar tidak menutupi teks penting
}

const SHOT_W = 1920;
const SHOT_H = 893;
const FRAME_W = 1600;
const SCALE = FRAME_W / SHOT_W;

/** Tangkapan layar aplikasi asli dalam bingkai, sedikit zoom, dengan sorotan bertahap. */
export function Screen({
  src,
  title,
  highlights = [],
  zoomTo = 1.05,
  origin = "50% 50%",
}: {
  src: string;
  title: string;
  highlights?: Highlight[];
  zoomTo?: number;
  origin?: string;
}) {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const zoom = interpolate(frame, [0, durationInFrames], [1, zoomTo], { extrapolateRight: "clamp" });
  const enter = useEnter(0);
  return (
    <Paper>
      <div style={{ position: "absolute", top: 28, left: 160, ...useEnter(0.1) }}>
        <span
          style={{
            fontSize: 24,
            fontWeight: 600,
            color: C.brand,
            background: C.brandSoft,
            padding: "6px 14px",
            borderRadius: 6,
          }}
        >
          {title}
        </span>
        <span style={{ marginLeft: 14, fontSize: 20, color: C.muted }}>Demo aplikasi · data simulasi</span>
      </div>
      <div
        style={{
          position: "absolute",
          top: 84,
          left: 160,
          width: FRAME_W,
          height: SHOT_H * SCALE,
          borderRadius: 14,
          overflow: "hidden",
          border: `1px solid ${C.line}`,
          boxShadow: "0 24px 60px rgba(29,31,36,0.12)",
          background: C.surface,
          ...enter,
        }}
      >
        <div style={{ transform: `scale(${zoom})`, transformOrigin: origin, width: "100%", height: "100%" }}>
          <Img src={staticFile(src)} style={{ width: FRAME_W, height: SHOT_H * SCALE, display: "block" }} />
          {highlights.map((h, i) => {
            const p = spring({ frame: frame - h.at * fps, fps, config: { damping: 200 } });
            return (
              <div
                key={i}
                style={{
                  position: "absolute",
                  left: h.x * SCALE - 6,
                  top: h.y * SCALE - 6,
                  width: h.w * SCALE + 12,
                  height: h.h * SCALE + 12,
                  border: `4px solid ${C.warn}`,
                  borderRadius: 10,
                  opacity: p,
                  transform: `scale(${1.04 - 0.04 * p})`,
                }}
              >
                {h.label ? (
                  <span
                    style={{
                      position: "absolute",
                      top: h.labelSide === "below" ? h.h * SCALE + 18 : h.labelSide === "right" ? 0 : -40,
                      left: h.labelSide === "right" ? h.w * SCALE + 22 : 0,
                      whiteSpace: "nowrap",
                      background: C.warn,
                      color: "#fff",
                      fontSize: 20,
                      fontWeight: 600,
                      padding: "4px 12px",
                      borderRadius: 6,
                    }}
                  >
                    {h.label}
                  </span>
                ) : null}
              </div>
            );
          })}
        </div>
      </div>
    </Paper>
  );
}
