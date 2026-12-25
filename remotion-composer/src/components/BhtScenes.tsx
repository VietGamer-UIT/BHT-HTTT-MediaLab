import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BHT, BhtBoard, BhtBackdrop, EpisodeChip, SlamText, SpokenWord, beatFrames, revealFrame, spokenFrames, useBhtLayout, useSceneMotion } from "./BhtBoard";
import { MemeScene, QuizCard, Trap, TrapCard, trapFrame } from "./BhtBeats";
import { CodeBlock, LabResult, LabScene, MemorySegment, QuizOptions, TeaserCard } from "./BhtLab";
import { WithFigure } from "./FlowScene";
import { PlotFigure, PlotView } from "./PlotView";

export type BhtSceneCut = {
  bhtKind: "hero" | "statement" | "formula" | "recap" | "stat" | "bars" | "figure" | "meme" | "quiz" | "lab" | "teaser";
  code?: CodeBlock[] | null; memory?: { segments: MemorySegment[] } | null; result?: LabResult | null;
  options?: string[] | null; episode?: string; snap?: boolean; words?: SpokenWord[];
  beats?: number[]; progress?: [number, number]; trap?: Trap | null; stamp?: string;
  figure?: PlotFigure | null;
  hook?: boolean;
  kicker?: string; title?: string; subtitle?: string | null; text?: string;
  items?: string[] | null; value?: string; unit?: string | null; opening?: boolean;
  bars?: { label: string; value: number }[]; highlight?: "min" | "max" | null;
};

/** English terms, acronyms and symbols stand out inside Vietnamese text. */
const isTerm = (word: string) => {
  const bare = word.replace(/[?.,!:;()"“”]/g, "");
  return /[Δ=]/.test(bare) || (/^[A-Za-z0-9-]+$/.test(bare) && /[A-Z]/.test(bare)) || /^\d+$/.test(bare);
};

/** Words rise one by one and wrap only between words. */
const KineticText: React.FC<{ text: string; size: number; delay?: number; step?: number; align?: "center" | "left"; weight?: number; color?: string }> = ({ text, size, delay = 0, step = 3, align = "center", weight = 800, color = BHT.text }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div style={{ display: "flex", flexWrap: "wrap", justifyContent: align === "center" ? "center" : "flex-start", columnGap: size * 0.28, rowGap: size * 0.1, lineHeight: 1.18 }}>
      {text.split(/\s+/).filter(Boolean).map((word, i) => {
        const s = spring({ frame: frame - delay - i * step, fps, config: { damping: 13, stiffness: 140 } });
        return (
          <span key={i} style={{
            display: "inline-block", fontSize: size, fontWeight: weight, whiteSpace: "nowrap",
            color: isTerm(word) ? BHT.primary : color, opacity: s,
            transform: `translateY(${interpolate(s, [0, 1], [size * 0.6, 0])}px) rotate(${interpolate(s, [0, 1], [4, 0])}deg)`,
          }}>{word}</span>
        );
      })}
    </div>
  );
};

const Hero: React.FC<{ cut: BhtSceneCut }> = ({ cut }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useBhtLayout();
  const { style } = useSceneMotion();
  const ring = spring({ frame: frame - 4, fps, config: { damping: 30 } });
  const words = (cut.title ?? "").split(/\s+/).length;
  const sub = spring({ frame: frame - 8 - words * 3, fps, config: { damping: 18 } });
  const pulse = 1 + 0.03 * Math.sin(frame / 9);
  return (
    <div style={{ position: "absolute", inset: 0, fontFamily: BHT.font, color: BHT.text }}>
      <BhtBackdrop />
      <div style={{
        position: "absolute", left: "50%", top: (L.top + L.bottom) / 2, width: (L.vertical ? 0.9 : 0.5) * L.width,
        aspectRatio: "1", borderRadius: "50%", border: `2px solid rgba(76,194,255,${0.35 * ring})`,
        transform: `translate(-50%, -50%) scale(${interpolate(ring, [0, 1], [0.4, 1]) * pulse})`,
        boxShadow: `0 0 80px rgba(76,194,255,${0.15 * ring})`,
      }} />
      <div style={{
        position: "absolute", left: L.left, right: L.right, top: L.top, height: L.bottom - L.top,
        display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", gap: 28 * L.unit, ...style,
      }}>
        {cut.kicker && (
          <div style={{
            padding: `${8 * L.unit}px ${20 * L.unit}px`, borderRadius: 999, border: `2px solid ${BHT.accent}`,
            color: BHT.accent, fontWeight: 800, letterSpacing: 2, fontSize: (L.vertical ? 26 : 22) * L.unit, textTransform: "uppercase",
            transform: `scale(${interpolate(ring, [0, 1], [0.7, 1])})`, textAlign: "center",
          }}>{cut.kicker}</div>
        )}
        {cut.episode && <EpisodeChip text={cut.episode} />}
        {cut.hook
          ? <SlamText text={cut.title ?? ""} size={(words <= 7 ? 90 : words <= 12 ? 74 : 60) * L.unit} />
          : <KineticText text={cut.title ?? ""} size={(L.vertical ? 84 : (cut.opening ? 84 : 76)) * L.unit} delay={6} />}
        {cut.subtitle && (
          <div style={{
            opacity: sub, transform: `translateY(${interpolate(sub, [0, 1], [20, 0])}px)`,
            color: BHT.muted, fontSize: (L.vertical ? 38 : 32) * L.unit, fontWeight: 600, textAlign: "center", maxWidth: "90%",
          }}>{cut.subtitle}</div>
        )}
        <div style={{ height: 6 * L.unit, width: `${interpolate(sub, [0, 1], [0, 30])}%`, borderRadius: 3, background: `linear-gradient(90deg, ${BHT.primary}, ${BHT.accent})` }} />
      </div>
    </div>
  );
};

const Statement: React.FC<{ cut: BhtSceneCut }> = ({ cut }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const L = useBhtLayout();
  const items = cut.items ?? [];
  const B = beatFrames(cut.beats, fps);
  const beat = (i: number) => (B.length > 1 ? revealFrame(i, items.length, B, durationInFrames) : 20 + (i * durationInFrames * 0.7) / Math.max(1, items.length));
  const when = spokenFrames(items, cut.words, fps, beat, 8);
  const at = (i: number) => when[i] ?? beat(i);
  const icon = spring({ frame: frame - 2, fps, config: { damping: 10 } });
  return (
    <BhtBoard kicker={cut.kicker} title={cut.title} beats={cut.beats} progress={cut.progress}>
      <WithFigure figure={cut.figure} font={36 * L.unit}>
      <div style={{ display: "flex", flexDirection: L.vertical && !cut.figure ? "column" : "row", alignItems: "center", gap: (cut.figure ? 24 : 40) * L.unit }}>
        <div style={{
          flex: "none", width: (cut.figure ? 90 : 130) * L.unit, height: (cut.figure ? 90 : 130) * L.unit, borderRadius: 34 * L.unit, background: BHT.surface,
          border: `3px solid ${BHT.primary}`, display: "flex", alignItems: "center", justifyContent: "center",
          fontSize: 70 * L.unit, transform: `scale(${icon}) rotate(${interpolate(icon, [0, 1], [-30, 0])}deg)`,
          boxShadow: `0 0 ${30 + 14 * Math.sin(frame / 8)}px rgba(76,194,255,0.35)`, color: BHT.accent, fontWeight: 900,
        }}>!</div>
        <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 22 * L.unit }}>
          {cut.text && !(cut.figure && cut.text === cut.title) && <KineticText text={cut.text} size={(cut.figure ? 38 : L.vertical ? 50 : 46) * L.unit} delay={6} step={2} align={L.vertical && !cut.figure ? "center" : "left"} weight={700} />}
          {items.map((item, i) => {
            const s = spring({ frame: frame - at(i), fps, config: { damping: 14 } });
            return (
              <div key={i} style={{
                opacity: s, transform: `translateX(${interpolate(s, [0, 1], [-40, 0])}px)`,
                display: "flex", gap: 16 * L.unit, alignItems: "center", fontSize: (cut.figure ? 30 : 36) * L.unit, fontWeight: 700,
                background: BHT.surface, borderRadius: 18, padding: `${(cut.figure ? 8 : 14) * L.unit}px ${22 * L.unit}px`, borderLeft: `6px solid ${BHT.accent}`,
              }}><span style={{ color: BHT.accent }}>{i + 1}</span>{item}</div>
            );
          })}
          {cut.trap && <TrapCard trap={cut.trap} font={(cut.figure ? 28 : 34) * L.unit} at={trapFrame(items.length, B, durationInFrames, items.length ? at(items.length - 1) : 0)} />}
        </div>
      </div>
      </WithFigure>
    </BhtBoard>
  );
};

const Formula: React.FC<{ cut: BhtSceneCut }> = ({ cut }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useBhtLayout();
  const text = cut.text ?? "";
  const at = text.indexOf("=");
  const left = at > 0 ? text.slice(0, at).trim() : text;
  const right = at > 0 ? text.slice(at + 1).trim() : "";
  const lhs = spring({ frame: frame - 4, fps, config: { damping: 12 } });
  const eq = spring({ frame: frame - 16, fps, config: { damping: 9 } });
  const glow = 0.35 + 0.2 * Math.sin(frame / 10);
  return (
    <BhtBoard kicker={cut.kicker} title={cut.title} beats={cut.beats} progress={cut.progress}>
      <div style={{
        alignSelf: "center", maxWidth: "100%", background: "rgba(20,41,74,0.85)", borderRadius: 28, border: `3px solid ${BHT.primary}`,
        boxShadow: `0 0 60px rgba(76,194,255,${glow})`, padding: `${40 * L.unit}px ${48 * L.unit}px`,
        display: "flex", flexDirection: "column", alignItems: "center", gap: 22 * L.unit,
      }}>
        <div style={{ display: "flex", flexDirection: L.vertical ? "column" : "row", alignItems: "center", gap: 24 * L.unit }}>
          <div style={{ fontSize: 72 * L.unit, fontWeight: 900, color: BHT.accent, transform: `scale(${lhs})`, textAlign: "center" }}>{left}</div>
          {right && <div style={{ fontSize: 80 * L.unit, fontWeight: 900, color: BHT.text, transform: `scale(${eq}) rotate(${interpolate(eq, [0, 1], [180, 0])}deg)` }}>=</div>}
        </div>
        {right && <KineticText text={right} size={(L.vertical ? 50 : 48) * L.unit} delay={22} step={3} weight={700} />}
      </div>
    </BhtBoard>
  );
};

const Recap: React.FC<{ cut: BhtSceneCut }> = ({ cut }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const L = useBhtLayout();
  const items = cut.items ?? [];
  const B = beatFrames(cut.beats, fps);
  const beat = (i: number) => (B.length > 1 ? revealFrame(i, items.length, B, durationInFrames) : 8 + (i * durationInFrames * 0.75) / Math.max(1, items.length));
  const when = spokenFrames(items, cut.words, fps, beat, 8);
  const at = (i: number) => when[i] ?? beat(i);
  return (
    <BhtBoard kicker={cut.kicker} title={cut.title} beats={cut.beats} progress={cut.progress}>
      <WithFigure figure={cut.figure} font={36 * L.unit}>
      <div style={{ display: "flex", flexDirection: "column", gap: (cut.figure ? 10 : 20) * L.unit }}>
        {items.map((item, i) => {
          const s = spring({ frame: frame - at(i), fps, config: { damping: 14 } });
          const tick = spring({ frame: frame - at(i) - 12, fps, config: { damping: 8 } });
          return (
            <div key={i} style={{
              opacity: s, transform: `translateY(${interpolate(s, [0, 1], [30, 0])}px)`, display: "flex", alignItems: "center", gap: 22 * L.unit,
              background: BHT.surface, borderRadius: 20, padding: `${(cut.figure ? 10 : 18) * L.unit}px ${24 * L.unit}px`, border: `2px solid ${BHT.line}`,
            }}>
              <div style={{
                flex: "none", width: 54 * L.unit, height: 54 * L.unit, borderRadius: "50%", background: BHT.good, color: BHT.bg,
                display: "flex", alignItems: "center", justifyContent: "center", fontSize: 34 * L.unit, fontWeight: 900, transform: `scale(${tick})`,
              }}>✓</div>
              <div style={{ fontSize: (cut.figure ? 30 : L.vertical ? 40 : 36) * L.unit, fontWeight: 700 }}>{item}</div>
            </div>
          );
        })}
        {cut.trap && <TrapCard trap={cut.trap} font={(cut.figure ? 28 : 34) * L.unit} at={trapFrame(items.length, B, durationInFrames, items.length ? at(items.length - 1) : 0)} />}
        {cut.snap && (
          <div style={{
            alignSelf: "center", marginTop: 6 * L.unit, padding: `${8 * L.unit}px ${24 * L.unit}px`, borderRadius: 999,
            border: `2px solid ${BHT.accent}`, color: BHT.accent, fontWeight: 900, fontSize: 30 * L.unit,
            transform: `scale(${spring({ frame: frame - Math.round(durationInFrames * 0.6), fps, config: { damping: 9 } })})`,
          }}>Chụp màn hình lại nha!</div>
        )}
      </div>
      </WithFigure>
    </BhtBoard>
  );
};

const Stat: React.FC<{ cut: BhtSceneCut }> = ({ cut }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useBhtLayout();
  const target = Number(cut.value);
  const grow = spring({ frame: frame - 6, fps, config: { damping: 30, mass: 1.4 } });
  const shown = Number.isFinite(target) ? (Number.isInteger(target) ? Math.round(target * grow) : (target * grow).toFixed(1)) : cut.value;
  return (
    <BhtBoard kicker={cut.kicker} title={cut.title} beats={cut.beats} progress={cut.progress}>
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 20 * L.unit }}>
        <div style={{ fontSize: 190 * L.unit, fontWeight: 900, color: BHT.accent, textShadow: "0 0 60px rgba(255,184,77,0.45)" }}>
          {shown}{cut.unit ? <span style={{ fontSize: 70 * L.unit, color: BHT.text }}> {cut.unit}</span> : null}
        </div>
        {cut.subtitle && <KineticText text={cut.subtitle} size={40 * L.unit} delay={20} step={2} weight={600} />}
      </div>
    </BhtBoard>
  );
};

const Bars: React.FC<{ cut: BhtSceneCut }> = ({ cut }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useBhtLayout();
  const bars = cut.bars ?? [];
  const max = Math.max(1, ...bars.map((b) => b.value));
  const pick = cut.highlight === "min" ? Math.min(...bars.map((b) => b.value)) : cut.highlight === "max" ? max : NaN;
  const areaH = (L.bottom - L.top) * (L.vertical ? 0.62 : 0.55);
  const barW = Math.min(220 * L.unit, ((L.width - L.left - L.right) * 0.8) / Math.max(1, bars.length) - 30 * L.unit);
  return (
    <BhtBoard kicker={cut.kicker} title={cut.title} beats={cut.beats} progress={cut.progress}>
      <div style={{ display: "flex", alignItems: "flex-end", justifyContent: "center", gap: 40 * L.unit, height: areaH + 120 * L.unit }}>
        {bars.map((bar, i) => {
          const g = spring({ frame: frame - 10 - i * 10, fps, config: { damping: 15, mass: 1.2 } });
          const best = bar.value === pick;
          const badge = spring({ frame: frame - 40 - bars.length * 10, fps, config: { damping: 9 } });
          return (
            <div key={i} style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 12 * L.unit }}>
              {best && (
                <div style={{
                  transform: `scale(${badge})`, background: BHT.good, color: BHT.bg, fontWeight: 900, borderRadius: 999,
                  padding: `${6 * L.unit}px ${16 * L.unit}px`, fontSize: 24 * L.unit, whiteSpace: "nowrap",
                }}>{cut.highlight === "min" ? "ít nhất" : "nhiều nhất"}</div>
              )}
              <div style={{ fontSize: 54 * L.unit, fontWeight: 900, color: best ? BHT.good : BHT.text }}>{Math.round(bar.value * g)}</div>
              <div style={{
                width: barW, height: Math.max(4, (areaH * bar.value * g) / max), borderRadius: "18px 18px 6px 6px",
                background: best ? `linear-gradient(180deg, ${BHT.good}, #1f9d6a)` : `linear-gradient(180deg, ${BHT.primary}, #1d6fa3)`,
                boxShadow: best ? `0 0 ${30 + 10 * Math.sin(frame / 7)}px rgba(74,222,155,0.5)` : "none",
              }} />
              <div style={{ fontSize: 36 * L.unit, fontWeight: 800, color: BHT.accent }}>{bar.label}</div>
            </div>
          );
        })}
      </div>
      {cut.unit && <div style={{ textAlign: "center", color: BHT.muted, fontSize: 28 * L.unit, marginTop: 10 * L.unit }}>Đơn vị: {cut.unit}</div>}
    </BhtBoard>
  );
};

/** A card that is mostly the figure: a graph the video draws, or the user's picture, under the title. */
const FigureCard: React.FC<{ cut: BhtSceneCut }> = ({ cut }) => {
  const L = useBhtLayout();
  return (
    <BhtBoard kicker={cut.kicker} title={cut.title} beats={cut.beats} progress={cut.progress}>
      <div style={{ height: "100%", display: "flex", flexDirection: "column", gap: 14 * L.unit }}>
        {cut.figure && <PlotView figure={cut.figure} fontSize={28 * L.unit} />}
        {cut.trap && <FigureTrap trap={cut.trap} beats={cut.beats} />}
      </div>
    </BhtBoard>
  );
};

const FigureTrap: React.FC<{ trap: Trap; beats?: number[] }> = ({ trap, beats }) => {
  const { fps, durationInFrames } = useVideoConfig();
  const L = useBhtLayout();
  return <div style={{ flex: "none" }}><TrapCard trap={trap} font={28 * L.unit} at={trapFrame(0, beatFrames(beats, fps), durationInFrames, 0)} /></div>;
};

export const BhtScene: React.FC<{ cut: BhtSceneCut }> = ({ cut }) => {
  switch (cut.bhtKind) {
    case "meme": return <MemeScene shout={cut.title ?? ""} lines={cut.items ?? []} stamp={cut.stamp} beats={cut.beats} />;
    case "quiz": return <QuizCard question={cut.text ?? ""} kicker={cut.kicker} progress={cut.progress} beats={cut.beats}
      extra={cut.options && cut.options.length ? <QuizOptions options={cut.options} beats={cut.beats} /> : undefined} />;
    case "lab": return <LabScene cut={cut} />;
    case "teaser": return <TeaserCard title={cut.title ?? ""} items={cut.items ?? []} beats={cut.beats} />;
    case "hero": return <Hero cut={cut} />;
    case "formula": return <Formula cut={cut} />;
    case "recap": return <Recap cut={cut} />;
    case "stat": return <Stat cut={cut} />;
    case "bars": return <Bars cut={cut} />;
    case "figure": return <FigureCard cut={cut} />;
    default: return <Statement cut={cut} />;
  }
};
