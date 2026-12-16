import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

/** Ban Học tập palette (assets/branding/ban-hoc-tap-httt/brand.yaml). */
export const BHT = {
  bg: "#0B1B33", surface: "#14294A", primary: "#4CC2FF", accent: "#FFB84D",
  text: "#F5F8FC", muted: "#9DB2CE", good: "#4ADE9B", bad: "#FF6B81", line: "rgba(157,178,206,0.22)",
  font: "'Be Vietnam Pro', 'Segoe UI', 'Noto Sans', sans-serif",
};

/**
 * Where content may go. The logo watermark sits top-center, subtitles sit low, the mascot stands
 * under the content in 9:16 and in the bottom-right corner in 16:9. Everything here keeps clear.
 */
export type BhtLayout = {
  vertical: boolean; unit: number; width: number; height: number;
  top: number; bottom: number; left: number; right: number;
  mascot: { x: number; y: number; size: number; mirror: boolean };
};

export const bhtLayout = (width: number, height: number): BhtLayout => {
  const vertical = height > width;
  const unit = Math.min(width, height) / 1080;
  if (vertical) {
    // 9:16, top to bottom: logo (lib/branding.py: 30% of the width, 7% margin), the content box,
    // the mascot centred under it, then captions about 13% above the bottom edge.
    const logoBottom = Math.round(width * 0.07) + Math.round((width * 0.3 * 346) / 1221);
    const size = 330 * unit;
    return {
      vertical, unit, width, height,
      top: logoBottom + 50 * unit, bottom: height * 0.6, left: width * 0.06, right: width * 0.06,
      mascot: { x: (width - (size * 210) / 225) / 2, y: height * 0.605, size, mirror: false },
    };
  }
  const logoBottom = Math.round(width * 0.045) + Math.round((width * 0.2 * 346) / 1221);
  const size = 300 * unit;
  return {
    vertical, unit, width, height,
    top: logoBottom + 36 * unit, bottom: height * 0.80, left: width * 0.06, right: width * 0.06,
    mascot: { x: width - 290 * unit, y: height - 330 * unit, size, mirror: true },
  };
};

export const useBhtLayout = (): BhtLayout => {
  const { width, height } = useVideoConfig();
  return bhtLayout(width, height);
};

/** Navy stage: drifting grid, two slow glows and a few rising bits. Keeps every frame moving. */
export const BhtBackdrop: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const drift = (frame * 0.35) % 60;
  const t = frame / 30;
  const bits = Array.from({ length: 14 }, (_, i) => {
    const speed = 18 + (i * 7) % 23;
    const y = height - ((t * speed + i * 137) % (height + 80));
    const x = (((i * 389) % 1000) / 1000) * width;
    return { x, y, char: i % 3 === 0 ? "1" : i % 3 === 1 ? "0" : "▢", size: 18 + (i % 4) * 6, o: 0.08 + (i % 5) * 0.025 };
  });
  return (
    <AbsoluteFill style={{ background: BHT.bg, overflow: "hidden" }}>
      <AbsoluteFill style={{
        backgroundImage: `linear-gradient(${BHT.line} 1px, transparent 1px), linear-gradient(90deg, ${BHT.line} 1px, transparent 1px)`,
        backgroundSize: "60px 60px", backgroundPosition: `${drift}px ${drift}px`, opacity: 0.5,
      }} />
      <div style={{
        position: "absolute", width: width * 0.7, height: width * 0.7, borderRadius: "50%",
        left: width * (0.1 + 0.08 * Math.sin(t * 0.3)), top: height * (0.15 + 0.06 * Math.cos(t * 0.25)),
        background: "radial-gradient(circle, rgba(76,194,255,0.16), transparent 65%)",
      }} />
      <div style={{
        position: "absolute", width: width * 0.55, height: width * 0.55, borderRadius: "50%",
        left: width * (0.45 + 0.07 * Math.cos(t * 0.22)), top: height * (0.45 + 0.05 * Math.sin(t * 0.31)),
        background: "radial-gradient(circle, rgba(255,184,77,0.09), transparent 65%)",
      }} />
      {bits.map((b, i) => (
        <div key={i} style={{
          position: "absolute", left: b.x, top: b.y, fontSize: b.size, fontWeight: 800,
          color: i % 2 ? BHT.primary : BHT.accent, opacity: b.o, fontFamily: "monospace",
        }}>{b.char}</div>
      ))}
    </AbsoluteFill>
  );
};

/** Enter by sliding up, leave by fading; used by every BHT scene. No blur: it slows rendering a lot. */
export const useSceneMotion = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 16, stiffness: 110 } });
  const exit = interpolate(frame, [durationInFrames - 9, durationInFrames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return {
    enter, exit,
    style: {
      opacity: Math.min(enter, exit),
      transform: `translateY(${interpolate(enter, [0, 1], [46, 0])}px) scale(${interpolate(exit, [0, 1], [0.97, 1])})`,
    } as React.CSSProperties,
  };
};

/** Sentence starts (seconds from the card's start) as frames. */
export const beatFrames = (beats: number[] | undefined, fps: number): number[] => (beats ?? []).map((b) => Math.round(b * fps));

/**
 * When item i shows. The first sentence of a card introduces it, so item i lands on sentence i + 1;
 * with fewer sentences than items, the rest spread over the card.
 */
export const revealFrame = (i: number, count: number, beats: number[], duration: number, from = 0.08, to = 0.75): number => {
  if (i + 1 < beats.length) return beats[i + 1];
  const known = Math.max(0, Math.min(count, beats.length - 1));
  const start = known > 0 ? beats[known] + 24 : duration * from;
  const left = Math.max(1, count - known);
  const span = Math.max(0, duration * to - start);
  return Math.round(start + ((i - known) * span) / left);
};

/** A quick bump on every new sentence, so the picture moves with the voice instead of sitting still. */
export const usePunch = (beats?: number[]): number => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const last = beatFrames(beats, fps).filter((b) => b > 0 && b <= frame).pop();
  if (last === undefined) return 1;
  const d = frame - last;
  return 1 + 0.045 * Math.max(0, 1 - d / 7) * (d < 2 ? d / 2 : 1);
};

/** Part n of m as segments under the logo: done parts green, the current one fills amber. */
export const PartBar: React.FC<{ progress?: [number, number] }> = ({ progress }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const L = useBhtLayout();
  if (!progress || progress[1] < 2) return null;
  const [at, of] = progress;
  const fill = Math.min(1, frame / Math.max(1, durationInFrames - 10));
  return (
    <div style={{ display: "flex", gap: 8 * L.unit, justifyContent: L.vertical ? "center" : "flex-start", marginBottom: 10 * L.unit }}>
      {Array.from({ length: of }, (_, i) => (
        <div key={i} style={{ width: (L.vertical ? 70 : 56) * L.unit, height: 9 * L.unit, borderRadius: 5, background: BHT.line, overflow: "hidden" }}>
          <div style={{
            height: "100%", borderRadius: 5, width: i + 1 < at ? "100%" : i + 1 === at ? `${fill * 100}%` : "0%",
            background: i + 1 < at ? BHT.good : BHT.accent,
          }} />
        </div>
      ))}
    </div>
  );
};

/** Kicker + title under the logo band, content in the safe box. */
export const BhtBoard: React.FC<{ title?: string; kicker?: string; children: React.ReactNode; align?: "center" | "start"; beats?: number[]; progress?: [number, number] }> = ({ title, kicker, children, align = "center", beats, progress }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useBhtLayout();
  const { style } = useSceneMotion();
  const punch = usePunch(beats);
  const bar = spring({ frame: frame - 6, fps, config: { damping: 20 } });
  return (
    <AbsoluteFill style={{ color: BHT.text, fontFamily: BHT.font }}>
      <BhtBackdrop />
      <div style={{
        position: "absolute", left: L.left, right: L.right, top: L.top, height: L.bottom - L.top,
        display: "flex", flexDirection: "column", gap: 22 * L.unit, ...style,
      }}>
        <PartBar progress={progress} />
        {(kicker || title) && (
          <div style={{ textAlign: L.vertical ? "center" : "left" }}>
            {kicker && (
              <div style={{ display: "inline-block", color: BHT.primary, fontWeight: 800, letterSpacing: 2, fontSize: (L.vertical ? 24 : 20) * L.unit, textTransform: "uppercase" }}>{kicker}</div>
            )}
            {title && (
              <div style={{ fontWeight: 800, fontSize: (L.vertical ? 58 : 50) * L.unit, lineHeight: 1.18, marginTop: 6 * L.unit }}>{title}</div>
            )}
            <div style={{
              height: 5 * L.unit, borderRadius: 3, background: `linear-gradient(90deg, ${BHT.primary}, ${BHT.accent})`,
              width: `${interpolate(bar, [0, 1], [0, L.vertical ? 40 : 18])}%`, marginTop: 12 * L.unit,
              marginLeft: L.vertical ? "auto" : 0, marginRight: L.vertical ? "auto" : 0,
            }} />
          </div>
        )}
        <div style={{ flex: 1, minHeight: 0, display: "flex", flexDirection: "column", justifyContent: align === "center" ? "center" : "flex-start", transform: `scale(${punch})` }}>{children}</div>
      </div>
    </AbsoluteFill>
  );
};
