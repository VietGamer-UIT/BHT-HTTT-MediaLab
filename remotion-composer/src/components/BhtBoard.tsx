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
  const enter = spring({ frame, fps, config: { damping: 15, stiffness: 120 } });
  const exit = interpolate(frame, [durationInFrames - 8, durationInFrames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  // Push in on arrival and keep pushing through on the way out: the cut reads as one camera move.
  return {
    enter, exit,
    style: {
      opacity: Math.min(enter * 1.3, exit),
      transform: `translateY(${interpolate(enter, [0, 1], [36, 0])}px) scale(${interpolate(enter, [0, 1], [1.12, 1]) * interpolate(exit, [0, 1], [1.06, 1])})`,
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
  return 1 + 0.06 * Math.max(0, 1 - d / 8) * (d < 2 ? d / 2 : 1);
};

/** Which sentence of the card is being read, for moves that alternate direction on every beat. */
export const useBeatIndex = (beats?: number[]): number => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return beatFrames(beats, fps).filter((b) => b <= frame).length;
};

/** Words slam in one by one, big and amber: the opening question that stops the scroll. */
export const SlamText: React.FC<{ text: string; size: number; step?: number; align?: "center" | "left" }> = ({ text, size, step = 4, align = "center" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = text.split(/\s+/).filter(Boolean);
  return (
    <div style={{ display: "flex", flexWrap: "wrap", justifyContent: align === "center" ? "center" : "flex-start", columnGap: size * 0.26, rowGap: size * 0.06, lineHeight: 1.1 }}>
      {words.map((word, i) => {
        const f = frame - 2 - i * step;
        const s = spring({ frame: f, fps, config: { damping: 9, stiffness: 230 } });
        const jolt = f >= 0 && f < 6 ? Math.sin(f * 2.5) * (6 - f) * 0.9 : 0;
        const key = /[?!]$/.test(word) || i === words.length - 1;
        return (
          <span key={i} style={{
            display: "inline-block", fontSize: size, fontWeight: 900, whiteSpace: "nowrap", color: key ? BHT.accent : BHT.text,
            textShadow: "0 5px 0 rgba(0,0,0,0.35)", opacity: Math.min(1, s * 2),
            transform: `translate(${jolt}px, 0) scale(${interpolate(s, [0, 1], [2.3, 1])}) rotate(${interpolate(s, [0, 1], [i % 2 ? 7 : -7, 0])}deg)`,
          }}>{word}</span>
        );
      })}
    </div>
  );
};

/** Episode label as a small pill, e.g. "Tập 1/2 · X-quang RAM". */
export const EpisodeChip: React.FC<{ text: string }> = ({ text }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useBhtLayout();
  const s = spring({ frame: frame - 10, fps, config: { damping: 12 } });
  return (
    <div style={{
      display: "inline-block", padding: `${5 * L.unit}px ${16 * L.unit}px`, borderRadius: 999, background: BHT.accent, color: BHT.bg,
      fontWeight: 900, fontSize: (L.vertical ? 24 : 20) * L.unit, transform: `scale(${s})`, whiteSpace: "nowrap",
    }}>{text}</div>
  );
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
export const BhtBoard: React.FC<{ title?: string; kicker?: string; children: React.ReactNode; align?: "center" | "start"; beats?: number[]; progress?: [number, number]; episode?: string; hook?: boolean }> = ({ title, kicker, children, align = "center", beats, progress, episode, hook }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useBhtLayout();
  const { style } = useSceneMotion();
  const punch = usePunch(beats);
  const tilt = (useBeatIndex(beats) % 2 ? 0.5 : -0.5) * (punch - 1) / 0.06;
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
            <div style={{ display: "flex", gap: 12 * L.unit, alignItems: "center", justifyContent: L.vertical ? "center" : "flex-start", flexWrap: "wrap" }}>
              {kicker && (
                <div style={{ display: "inline-block", color: BHT.primary, fontWeight: 800, letterSpacing: 2, fontSize: (L.vertical ? 24 : 20) * L.unit, textTransform: "uppercase" }}>{kicker}</div>
              )}
              {episode && <EpisodeChip text={episode} />}
            </div>
            {title && hook && (
              <div style={{ marginTop: 6 * L.unit }}><SlamText text={title} size={(L.vertical ? 66 : 56) * L.unit} align={L.vertical ? "center" : "left"} /></div>
            )}
            {title && !hook && (
              <div style={{ fontWeight: 800, fontSize: (L.vertical ? 58 : 50) * L.unit, lineHeight: 1.18, marginTop: 6 * L.unit }}>{title}</div>
            )}
            <div style={{
              height: 5 * L.unit, borderRadius: 3, background: `linear-gradient(90deg, ${BHT.primary}, ${BHT.accent})`,
              width: `${interpolate(bar, [0, 1], [0, L.vertical ? 40 : 18])}%`, marginTop: 12 * L.unit,
              marginLeft: L.vertical ? "auto" : 0, marginRight: L.vertical ? "auto" : 0,
            }} />
          </div>
        )}
        <div style={{ flex: 1, minHeight: 0, display: "flex", flexDirection: "column", justifyContent: align === "center" ? "center" : "flex-start", transform: `scale(${punch}) rotate(${tilt}deg)` }}>{children}</div>
      </div>
    </AbsoluteFill>
  );
};

/**
 * A swipe between scenes: two angled bands in the brand colours cross the screen right on the cut,
 * hiding it, with a short flash. Cheap divs only, so rendering stays fast.
 */
export const BhtTransitions: React.FC<{ cuts: { in_seconds: number }[] }> = ({ cuts }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const cut = cuts.slice(1).map((c) => Math.round(c.in_seconds * fps)).find((at) => frame >= at - 7 && frame < at + 7);
  if (cut === undefined) return null;
  const p = (frame - (cut - 7)) / 14;
  const diag = Math.hypot(width, height);
  const main = Math.max(width, height) * 0.75;
  // Each band's centre crosses from off-screen left to off-screen right; the wide one covers the cut.
  const band = (offset: number, color: string, thick: number) => {
    const reach = width / 2 + thick / 2 + diag * 0.35;
    const centre = width / 2 + interpolate(p, [0, 1], [-reach, reach]) + offset;
    return (
      <div style={{
        position: "absolute", left: centre - thick / 2, top: height / 2 - diag * 0.6, width: thick, height: diag * 1.2,
        background: color, transform: "rotate(18deg)", boxShadow: `0 0 60px ${color}`,
      }} />
    );
  };
  const flash = Math.max(0, 1 - Math.abs(frame - cut) / 3) * 0.12;
  return (
    <AbsoluteFill style={{ pointerEvents: "none", overflow: "hidden" }}>
      {band(0, BHT.surface, main)}
      {band(main * 0.5, BHT.primary, main * 0.05)}
      {band(-main * 0.58, BHT.accent, main * 0.08)}
      <AbsoluteFill style={{ background: "#fff", opacity: flash }} />
    </AbsoluteFill>
  );
};

/** A word of the narration and when it is said, in seconds from the card's start. */
export type SpokenWord = { w: string; t: number };

const plain = (s: string) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/gi, "d").toLowerCase();
const LINK_WORDS = new Set(["la", "va", "cua", "thi", "co", "mot", "cac", "nhung", "de", "o", "tu", "cho", "khi", "voi", "trong", "nay", "do", "ra", "vao", "len"]);

/**
 * When the voice says the thing on screen: the first time after `after` that a key word of `text`
 * (a number first, else the longest word) is spoken. Falls back to the sentence beat when not said.
 */
export const spokenFrame = (text: string, words: SpokenWord[] | undefined, fps: number, after: number, fallback: number): number => {
  if (!words || !words.length) return Math.max(after, fallback);
  const tokens = plain(text).split(/[^a-z0-9]+/).filter((t) => t && !LINK_WORDS.has(t));
  const order = [...new Set(tokens)].sort((a, b) => Number(/\d/.test(b)) - Number(/\d/.test(a)) || b.length - a.length);
  const from = Math.max(after, fallback - 3 * fps);
  for (const token of order.slice(0, 3)) {
    const hit = words.find((x) => x.w === token && Math.round(x.t * fps) >= from);
    if (hit) return Math.max(after, Math.round(hit.t * fps) - 2);
  }
  return Math.max(after, fallback);
};

/** Reveal frames for a list of things, each on the word that names it, never out of order. */
export const spokenFrames = (texts: string[], words: SpokenWord[] | undefined, fps: number, fallback: (i: number) => number, start = 0): number[] => {
  const out: number[] = [];
  let after = start;
  texts.forEach((text, i) => {
    const f = spokenFrame(text, words, fps, after, fallback(i));
    out.push(f);
    after = f + 6;
  });
  return out;
};
