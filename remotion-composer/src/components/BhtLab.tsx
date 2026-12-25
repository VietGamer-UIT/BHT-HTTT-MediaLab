import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BHT, BhtBackdrop, BhtBoard, SpokenWord, beatFrames, revealFrame, spokenFrames, useBhtLayout, useSceneMotion } from "./BhtBoard";
import { Trap, TrapCard } from "./BhtBeats";

export type CodeBlock = { file: string; lang?: string; lines: string[]; focus?: number[]; verdict?: "good" | "bad" };
export type MemorySegment = { label: string; size: number; pad?: boolean };
export type LabResult = { text: string; verdict?: "good" | "bad" };

const MONO = "'JetBrains Mono', 'Cascadia Code', Consolas, 'Courier New', monospace";
const KEYWORDS = new Set([
  "struct", "union", "class", "enum", "typedef", "int", "double", "float", "char", "short", "long", "void", "bool",
  "unsigned", "signed", "const", "static", "return", "if", "else", "for", "while", "do", "switch", "case", "break",
  "include", "define", "sizeof", "public", "private", "new", "delete", "auto", "true", "false", "NULL", "nullptr",
  "SELECT", "FROM", "WHERE", "JOIN", "GROUP", "BY", "ORDER", "INSERT", "UPDATE", "DELETE", "NOT", "EXISTS", "AND", "OR",
  "def", "import", "print", "in", "None",
]);
const verdictColor = (v?: "good" | "bad") => (v === "good" ? BHT.good : v === "bad" ? BHT.bad : BHT.line);

/** Keywords blue, numbers amber, strings green, comments grey: enough colour to read code at a glance. */
const CodeLine: React.FC<{ text: string }> = ({ text }) => {
  const at = text.search(/\/\/|--\s|#\s/);
  const body = at >= 0 ? text.slice(0, at) : text;
  const note = at >= 0 ? text.slice(at) : "";
  const parts = body.split(/("[^"]*"|'[^']*'|\b\d+(?:\.\d+)?\b|\b[A-Za-z_]\w*\b)/);
  return (
    <>
      {parts.map((p, i) => {
        if (!p) return null;
        const color = /^["']/.test(p) ? BHT.good : /^\d/.test(p) ? BHT.accent : KEYWORDS.has(p) ? BHT.primary : BHT.text;
        return <span key={i} style={{ color, fontWeight: KEYWORDS.has(p) ? 700 : 500 }}>{p}</span>;
      })}
      {note && <span style={{ color: BHT.muted, fontStyle: "italic" }}>{note}</span>}
    </>
  );
};

/** An editor window: three dots, the file tab, line numbers, and the line being explained lit up. */
const CodeCard: React.FC<{ block: CodeBlock; font: number; focus: number | null; verdictOn: boolean; delay: number }> = ({ block, font, focus, verdictOn, delay }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useBhtLayout();
  const pop = spring({ frame: frame - delay, fps, config: { damping: 14 } });
  const mark = spring({ frame: verdictOn ? 999 : 0, fps, config: { damping: 9 } });
  const border = verdictOn && block.verdict ? verdictColor(block.verdict) : "rgba(76,194,255,0.35)";
  return (
    <div style={{
      flex: 1, minWidth: 0, borderRadius: 16 * L.unit, background: "rgba(8,18,36,0.92)", border: `2px solid ${border}`,
      boxShadow: verdictOn && block.verdict ? `0 0 34px ${block.verdict === "good" ? "rgba(74,222,155,0.35)" : "rgba(255,107,129,0.35)"}` : "0 12px 30px rgba(0,0,0,0.35)",
      opacity: pop, transform: `translateY(${interpolate(pop, [0, 1], [30, 0])}px)`, overflow: "hidden",
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8 * L.unit, padding: `${8 * L.unit}px ${14 * L.unit}px`, background: "rgba(255,255,255,0.04)" }}>
        {["#FF5F57", "#FEBC2E", "#28C840"].map((c) => <div key={c} style={{ width: 11 * L.unit, height: 11 * L.unit, borderRadius: "50%", background: c }} />)}
        <div style={{ flex: 1, textAlign: "center", color: BHT.muted, fontSize: font * 0.62, fontFamily: MONO, whiteSpace: "nowrap", overflow: "hidden" }}>{block.file}</div>
        {verdictOn && block.verdict && (
          <div style={{ color: verdictColor(block.verdict), fontWeight: 900, fontSize: font * 0.9, transform: `scale(${mark})` }}>{block.verdict === "good" ? "✓" : "✗"}</div>
        )}
      </div>
      <div style={{ padding: `${8 * L.unit}px 0` }}>
        {block.lines.map((line, i) => {
          const lit = focus === i;
          const dim = focus !== null && !lit;
          return (
            <div key={i} style={{
              display: "flex", fontFamily: MONO, fontSize: font, lineHeight: 1.42, whiteSpace: "pre",
              background: lit ? "rgba(76,194,255,0.16)" : "transparent", borderLeft: `${4 * L.unit}px solid ${lit ? BHT.accent : "transparent"}`,
              opacity: dim ? 0.5 : 1,
            }}>
              <span style={{ width: font * 1.7, textAlign: "right", paddingRight: font * 0.6, color: "rgba(157,178,206,0.45)", flex: "none" }}>{i + 1}</span>
              <span><CodeLine text={line} /></span>
            </div>
          );
        })}
      </div>
    </div>
  );
};

const blockColor = (seg: MemorySegment, i: number) => {
  const name = seg.label.toLowerCase();
  if (name.includes("double") || name.includes("long")) return "#A78BFA";
  if (name.includes("char") || name.includes("bool")) return "#F9A8D4";
  if (name.includes("short")) return "#86EFAC";
  return i % 2 ? "#7DD3FC" : "#67D4FF";
};

/** Byte cells in rows of 8. Each block drops in on its sentence; padding is striped amber. */
const MemoryGrid: React.FC<{ segments: MemorySegment[]; shown: number[]; width: number }> = ({ segments, shown, width }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useBhtLayout();
  const total = segments.reduce((n, s) => n + s.size, 0);
  const rows = Math.max(1, Math.ceil(total / 8));
  const cell = width / 8;
  const h = Math.min(cell * 0.62, 70 * L.unit);
  const small = Math.min(18 * L.unit, h * 0.32);
  let offset = 0;
  const pieces: React.ReactNode[] = [];
  segments.forEach((seg, i) => {
    const start = offset;
    offset += seg.size;
    const at = shown[i];
    if (at === undefined || frame < at) return;
    const drop = spring({ frame: frame - at, fps, config: { damping: 11, stiffness: 150 } });
    const end = start + seg.size - 1;
    let pos = start;
    let first = true;
    while (pos <= end) {
      const row = Math.floor(pos / 8);
      const col = pos % 8;
      const len = Math.min(8 - col, end - pos + 1);
      const color = blockColor(seg, i);
      const label = seg.pad ? `${seg.label} ${seg.size}B` : `${seg.label} · ${start}..${end}`;
      pieces.push(
        <div key={`${i}-${pos}`} style={{
          position: "absolute", left: col * cell + 2, top: row * h + 2, width: len * cell - 4, height: h - 4, borderRadius: 8 * L.unit,
          background: seg.pad ? `repeating-linear-gradient(135deg, rgba(255,184,77,0.85) 0 ${6 * L.unit}px, rgba(60,40,10,0.9) ${6 * L.unit}px ${12 * L.unit}px)` : color,
          border: seg.pad ? `2px solid ${BHT.accent}` : "none", boxShadow: seg.pad ? "none" : `0 ${5 * L.unit}px 0 rgba(0,0,0,0.28), inset 0 ${3 * L.unit}px 0 rgba(255,255,255,0.35)`,
          display: "flex", alignItems: "center", justifyContent: "center", overflow: "hidden",
          opacity: Math.min(1, drop * 1.5), transform: `translateY(${interpolate(drop, [0, 1], [-h * 1.4, 0])}px)`,
        }}>
          {first && (
            <span style={{
              fontFamily: MONO, fontWeight: 800, fontSize: Math.min(h * 0.4, (len * cell) / Math.max(6, label.length) * 1.55),
              color: seg.pad ? "#fff" : BHT.bg, whiteSpace: "nowrap", padding: "0 6px",
              background: seg.pad ? "rgba(11,27,51,0.75)" : "transparent", borderRadius: 6,
            }}>{label}</span>
          )}
        </div>,
      );
      first = false;
      pos += len;
    }
  });
  return (
    <div style={{ position: "relative", width, height: rows * h, alignSelf: "center" }}>
      {Array.from({ length: rows * 8 }, (_, k) => (
        <div key={k} style={{
          position: "absolute", left: (k % 8) * cell + 2, top: Math.floor(k / 8) * h + 2, width: cell - 4, height: h - 4,
          borderRadius: 8 * L.unit, border: `1px solid ${BHT.line}`, background: k < total ? "rgba(20,41,74,0.7)" : "rgba(20,41,74,0.25)",
          color: "rgba(157,178,206,0.55)", fontSize: small, fontFamily: MONO, display: "flex", alignItems: "center", justifyContent: "center",
        }}>{k}</div>
      ))}
      {pieces}
    </div>
  );
};

/** The number the part lands on, slammed in big: green when right, red when it is the trap. */
const ResultChip: React.FC<{ result: LabResult; at: number; font: number }> = ({ result, at, font }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useBhtLayout();
  const f = frame - at;
  if (f < 0) return null;
  const pop = spring({ frame: f, fps, config: { damping: 8, stiffness: 200 } });
  const color = result.verdict === "good" ? BHT.good : result.verdict === "bad" ? BHT.bad : BHT.accent;
  return (
    <div style={{
      alignSelf: "center", fontFamily: MONO, fontWeight: 900, fontSize: font, color, whiteSpace: "nowrap",
      padding: `${8 * L.unit}px ${26 * L.unit}px`, borderRadius: 999, border: `3px solid ${color}`, background: "rgba(11,27,51,0.8)",
      boxShadow: `0 0 ${30 + 12 * Math.sin(frame / 6)}px ${color}55`,
      transform: `scale(${interpolate(pop, [0, 1], [1.8, 1])}) rotate(${interpolate(pop, [0, 1], [-6, 0])}deg)`, opacity: Math.min(1, pop * 2),
    }}>{result.text}{result.verdict ? (result.verdict === "good" ? " ✓" : " ✗") : ""}</div>
  );
};

export type LabCut = {
  title?: string; kicker?: string; beats?: number[]; progress?: [number, number]; episode?: string;
  code?: CodeBlock[] | null; memory?: { segments: MemorySegment[] } | null; result?: LabResult | null;
  items?: string[] | null; trap?: Trap | null; hook?: boolean; words?: SpokenWord[];
};

/**
 * One card that builds up with the voice: the code first, then one step per sentence (light the next
 * marked line and drop the next block of bytes), then the side notes, the result and the trap.
 */
export const LabScene: React.FC<{ cut: LabCut }> = ({ cut }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const L = useBhtLayout();
  const code = cut.code ?? [];
  const segments = cut.memory?.segments ?? [];
  const items = cut.items ?? [];
  const pair = code.length > 1;
  const focus = !pair && code[0] ? code[0].focus ?? [] : [];
  const steps = Math.max(focus.length, segments.length);
  const verdicts = code.some((c) => c.verdict) ? 1 : 0;
  const events = steps + verdicts + items.length + (cut.result ? 1 : 0) + (cut.trap ? 1 : 0);
  const B = beatFrames(cut.beats, fps);
  const at = (i: number) => (B.length > 1 ? revealFrame(i, events, B, durationInFrames, 0.1, 0.82) : Math.round(12 + (i * durationInFrames * 0.72) / Math.max(1, events)));
  // Each event lands on the word that names it (a block's variable, an item, the number), else on its beat.
  const stepText = (k: number) => (segments[k] ? segments[k].label : code[0]?.lines[focus[k]] ?? "");
  const texts = [
    ...Array.from({ length: steps }, (_, k) => stepText(k)),
    ...(verdicts ? [""] : []),
    ...items,
    ...(cut.result ? [cut.result.text] : []),
    ...(cut.trap ? [cut.trap.wrong] : []),
  ];
  const when = spokenFrames(texts, cut.words, fps, at, 8);
  const stepAt = when.slice(0, steps);
  const verdictAt = verdicts ? when[steps] : Infinity;
  const itemAt = (i: number) => when[steps + verdicts + i];
  const resultAt = when[steps + verdicts + items.length];
  const trapAt = when[steps + verdicts + items.length + (cut.result ? 1 : 0)];
  const step = stepAt.filter((f) => f <= frame).length - 1;
  // With byte blocks, a variable's line lights with its block; padding lights the variable that needs it.
  const focusFor = (k: number): number | null => {
    if (k < 0) return null;
    if (!segments.length) return k < focus.length ? focus[k] : null;
    const before = segments.slice(0, k).filter((s) => !s.pad).length;
    return before < focus.length ? focus[before] : null;
  };
  const lit = focusFor(step);

  const vertical = L.vertical;
  const inner = L.width - L.left - L.right;
  const lines = Math.max(0, ...code.map((c) => c.lines.length));
  const longest = Math.max(10, ...code.flatMap((c) => c.lines.map((l) => l.length + 4)));
  const codeWidth = pair && vertical ? inner / 2 - 8 * L.unit : vertical ? inner : inner * (segments.length ? 0.5 : 0.8);
  let font = Math.min((pair ? 24 : 34) * L.unit, (codeWidth / longest) * 1.62);
  const gridWidth = vertical ? inner * 0.96 : segments.length && code.length ? inner * 0.46 : inner * 0.7;
  const rows = Math.ceil(segments.reduce((n, s) => n + s.size, 0) / 8);
  const gridH = rows * Math.min((gridWidth / 8) * 0.62, 70 * L.unit);
  const avail = L.bottom - L.top - 190 * L.unit;
  const est = (code.length ? (lines * font * 1.42 + 60 * L.unit) * (pair && !vertical ? 1 : 1) : 0) + (vertical ? gridH : 0)
    + (items.length ? 60 * L.unit : 0) + (cut.result ? 90 * L.unit : 0) + (cut.trap ? 120 * L.unit : 0) + 60 * L.unit;
  const fit = Math.min(1, avail / Math.max(1, est));
  font *= fit;

  const body = (
    <div style={{ display: "flex", flexDirection: vertical ? "column" : "row", gap: 18 * L.unit, alignItems: vertical ? "stretch" : "center" }}>
      {code.length > 0 && (
        <div style={{ display: "flex", gap: 14 * L.unit, flex: vertical ? "none" : 1, minWidth: 0 }}>
          {code.map((block, b) => (
            <CodeCard key={b} block={block} font={font} focus={b === 0 ? lit : null} verdictOn={frame >= verdictAt} delay={2 + b * 6} />
          ))}
        </div>
      )}
      {segments.length > 0 && (
        <MemoryGrid segments={segments} shown={segments.map((_, k) => stepAt[k] ?? at(k))} width={gridWidth * (vertical ? fit : 1)} />
      )}
    </div>
  );
  return (
    <BhtBoard kicker={cut.kicker} title={cut.title} beats={cut.beats} progress={cut.progress} episode={cut.episode} hook={cut.hook}>
      <div style={{ display: "flex", flexDirection: "column", gap: 16 * L.unit }}>
        {body}
        {items.length > 0 && (
          <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 10 * L.unit }}>
            {items.map((item, i) => {
              const s = spring({ frame: frame - itemAt(i), fps, config: { damping: 12 } });
              if (frame < itemAt(i)) return null;
              return (
                <div key={i} style={{
                  padding: `${6 * L.unit}px ${18 * L.unit}px`, borderRadius: 999, border: `2px solid ${BHT.primary}`,
                  background: "rgba(76,194,255,0.12)", fontSize: 26 * L.unit * Math.max(0.8, fit), fontWeight: 800, fontFamily: MONO,
                  color: BHT.text, transform: `scale(${interpolate(s, [0, 1], [0.5, 1])})`, opacity: s,
                }}>{item}</div>
              );
            })}
          </div>
        )}
        {cut.result && <ResultChip result={cut.result} at={resultAt} font={(vertical ? 56 : 46) * L.unit * Math.max(0.8, fit)} />}
        {cut.trap && <TrapCard trap={cut.trap} font={30 * L.unit * Math.max(0.8, fit)} at={trapAt} />}
      </div>
    </BhtBoard>
  );
};

/** Quiz answers as buttons, then a mock comment box so the viewer knows to answer below. */
export const QuizOptions: React.FC<{ options: string[]; beats?: number[] }> = ({ options, beats }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const L = useBhtLayout();
  const B = beatFrames(beats, fps);
  const at = (i: number) => (i + 1 < B.length ? B[i + 1] : Math.round(durationInFrames * (0.25 + 0.12 * i)));
  const box = spring({ frame: frame - Math.round(durationInFrames * 0.62), fps, config: { damping: 12 } });
  const caret = Math.floor(frame / 15) % 2 ? "|" : " ";
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 22 * L.unit, width: "100%" }}>
      <div style={{ display: "flex", gap: 14 * L.unit, justifyContent: "center", flexWrap: "wrap" }}>
        {options.map((option, i) => {
          const s = spring({ frame: frame - at(i), fps, config: { damping: 10, stiffness: 170 } });
          return (
            <div key={i} style={{
              minWidth: 150 * L.unit, padding: `${14 * L.unit}px ${22 * L.unit}px`, borderRadius: 16 * L.unit, textAlign: "center",
              border: `3px solid ${BHT.accent}`, background: "rgba(255,184,77,0.10)", color: BHT.accent, fontWeight: 900,
              fontSize: 36 * L.unit, opacity: s, transform: `translateY(${interpolate(s, [0, 1], [40, 0])}px) scale(${interpolate(s, [0, 1], [0.7, 1])})`,
            }}>{option}</div>
          );
        })}
      </div>
      <div style={{
        display: "flex", alignItems: "center", gap: 12 * L.unit, width: "92%", padding: `${10 * L.unit}px ${12 * L.unit}px`,
        borderRadius: 999, border: `2px solid ${BHT.good}`, background: "rgba(11,27,51,0.85)", opacity: box,
        transform: `translateY(${interpolate(box, [0, 1], [30, 0])}px)`,
      }}>
        <div style={{ width: 44 * L.unit, height: 44 * L.unit, borderRadius: "50%", background: BHT.accent, color: BHT.bg, fontWeight: 900, fontSize: 18 * L.unit, display: "flex", alignItems: "center", justifyContent: "center" }}>Bạn</div>
        <div style={{ flex: 1, color: BHT.muted, fontSize: 28 * L.unit, fontWeight: 600 }}>Đáp án là ___ vì...{caret}</div>
        <div style={{ padding: `${8 * L.unit}px ${18 * L.unit}px`, borderRadius: 999, background: BHT.good, color: BHT.bg, fontWeight: 900, fontSize: 26 * L.unit }}>Bình luận</div>
      </div>
    </div>
  );
};

/** "Tập sau": a glowing card with what the next episode covers, so viewers follow the page. */
export const TeaserCard: React.FC<{ title: string; items: string[]; beats?: number[] }> = ({ title, items, beats }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const L = useBhtLayout();
  const { style } = useSceneMotion();
  const B = beatFrames(beats, fps);
  const pop = spring({ frame: frame - 2, fps, config: { damping: 12 } });
  const at = (i: number) => (i + 1 < B.length ? B[i + 1] : Math.round(10 + (i + 1) * Math.min(14, (durationInFrames * 0.6) / Math.max(1, items.length + 1))));
  return (
    <AbsoluteFill style={{ color: BHT.text, fontFamily: BHT.font }}>
      <BhtBackdrop />
      <div style={{ position: "absolute", left: L.left, right: L.right, top: L.top, height: L.bottom - L.top, display: "flex", alignItems: "center", justifyContent: "center", ...style }}>
        <div style={{
          width: "100%", borderRadius: 28 * L.unit, border: `3px solid ${BHT.primary}`, background: "rgba(20,41,74,0.9)",
          padding: `${34 * L.unit}px ${38 * L.unit}px`, display: "flex", flexDirection: "column", gap: 18 * L.unit,
          boxShadow: `0 0 ${50 + 20 * Math.sin(frame / 8)}px rgba(76,194,255,0.35)`, transform: `scale(${interpolate(pop, [0, 1], [0.8, 1])})`, opacity: pop,
        }}>
          <div style={{ color: BHT.primary, fontWeight: 900, fontSize: 52 * L.unit, textAlign: "center", letterSpacing: 1 }}>TẬP SAU ▶ {title.toUpperCase()}</div>
          {items.map((item, i) => {
            const s = spring({ frame: frame - at(i), fps, config: { damping: 13 } });
            return (
              <div key={i} style={{ fontSize: 36 * L.unit, fontWeight: 700, opacity: s, transform: `translateX(${interpolate(s, [0, 1], [-40, 0])}px)` }}>
                <span style={{ color: BHT.accent, marginRight: 12 * L.unit }}>•</span>{item}
              </div>
            );
          })}
          <div style={{ marginTop: 6 * L.unit, textAlign: "center", color: BHT.accent, fontWeight: 900, fontSize: 32 * L.unit, opacity: spring({ frame: frame - Math.round(durationInFrames * 0.55), fps }) }}>Theo dõi để không lỡ tập sau nha!</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
