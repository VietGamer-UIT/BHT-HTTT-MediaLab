import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BHT, BhtBackdrop, BhtBoard, beatFrames, useBhtLayout, useSceneMotion } from "./BhtBoard";

export type Trap = { wrong: string; right?: string };

/** "Bẫy": the red tag shakes in, the usual mistake gets struck through, then the right way lands. */
export const TrapCard: React.FC<{ trap: Trap; at: number; font: number }> = ({ trap, at, font }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useBhtLayout();
  const f = frame - at;
  if (f < 0) return null;
  const tag = spring({ frame: f, fps, config: { damping: 9, stiffness: 180 } });
  const shake = f < 14 ? Math.sin(f * 2.2) * (14 - f) * 0.5 : 0;
  const strike = interpolate(f, [10, 22], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const cross = spring({ frame: f - 20, fps, config: { damping: 8 } });
  const right = spring({ frame: f - 34, fps, config: { damping: 13 } });
  return (
    <div style={{
      display: "flex", flexDirection: "column", gap: 10 * L.unit, padding: `${14 * L.unit}px ${20 * L.unit}px`,
      borderRadius: 18 * L.unit, background: "rgba(255,107,129,0.10)", border: `2px solid ${BHT.bad}`,
      opacity: Math.min(1, tag * 1.4), transform: `translateX(${shake}px) scale(${interpolate(tag, [0, 1], [0.85, 1])})`,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 14 * L.unit, flexWrap: "wrap" }}>
        <span style={{
          background: BHT.bad, color: "#fff", fontWeight: 900, fontSize: font * 0.8, letterSpacing: 2,
          padding: `${4 * L.unit}px ${14 * L.unit}px`, borderRadius: 10 * L.unit, transform: `rotate(${-4 * tag}deg)`,
        }}>BẪY</span>
        <span style={{ position: "relative", fontSize: font, fontWeight: 700, color: BHT.muted }}>
          {trap.wrong}
          <span style={{ position: "absolute", left: 0, top: "52%", height: 4 * L.unit, width: `${strike * 100}%`, background: BHT.bad, borderRadius: 2 }} />
        </span>
        <span style={{ fontSize: font * 1.1, fontWeight: 900, color: BHT.bad, transform: `scale(${cross})` }}>✗</span>
      </div>
      {trap.right && (
        <div style={{
          display: "flex", alignItems: "center", gap: 14 * L.unit, opacity: right,
          transform: `translateY(${interpolate(right, [0, 1], [16, 0])}px)`,
        }}>
          <span style={{ fontSize: font * 1.1, fontWeight: 900, color: BHT.good }}>✓</span>
          <span style={{ fontSize: font, fontWeight: 800, color: BHT.good }}>{trap.right}</span>
        </div>
      )}
    </div>
  );
};

/** Frame where the trap lands: its own sentence when there is one, else shortly after the last item. */
export const trapFrame = (items: number, beats: number[], duration: number, lastItem: number): number =>
  items + 1 < beats.length ? beats[items + 1] : Math.round(Math.min(duration * 0.85, Math.max(duration * 0.62, lastItem + 45)));

const chatLine = (line: string): { who: string; say: string } | null => {
  const m = line.match(/^([^:]{1,18}):\s*(.+)$/);
  return m ? { who: m[1].trim(), say: m[2].trim() } : null;
};

/**
 * The hook, told on the beat: a shout that slams in, then the joke one line per sentence (chat bubbles
 * for "Ai: lời", punchlines otherwise), then the stamp with a screen shake.
 */
export const MemeScene: React.FC<{ shout: string; lines: string[]; stamp?: string; beats?: number[] }> = ({ shout, lines, stamp, beats }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const L = useBhtLayout();
  const { exit } = useSceneMotion();
  const B = beatFrames(beats, fps);
  const n = lines.length;
  const lineAt = (i: number) => (i + 1 < B.length ? B[i + 1] : Math.round(durationInFrames * (0.12 + (0.6 * i) / Math.max(1, n))));
  const stampAt = stamp ? (n + 1 < B.length ? B[n + 1] : Math.round(Math.max(lineAt(n - 1) + 30, durationInFrames * 0.8))) : Infinity;
  const slam = spring({ frame, fps, config: { damping: 7, stiffness: 220 } });
  const sf = frame - stampAt;
  const quake = (f: number) => (f >= 0 && f < 12 ? Math.sin(f * 2.7) * (12 - f) * 1.6 : 0);
  const shakeX = quake(frame) * 0.6 + quake(sf);
  const names = Array.from(new Set(lines.map((l) => chatLine(l)?.who).filter(Boolean)));
  const big = (L.vertical ? 118 : 96) * L.unit;
  const font = (L.vertical ? 40 : 34) * L.unit;
  const after = lines.length > 0 && frame >= lineAt(0);
  return (
    <AbsoluteFill style={{ color: BHT.text, fontFamily: BHT.font }}>
      <BhtBackdrop />
      <div style={{
        position: "absolute", left: L.left, right: L.right, top: L.top, height: L.bottom - L.top,
        display: "flex", flexDirection: "column", alignItems: "center", justifyContent: after ? "flex-start" : "center",
        gap: 22 * L.unit, opacity: exit, transform: `translate(${shakeX}px, ${quake(sf) * 0.4}px)`,
      }}>
        <div style={{
          fontSize: after ? big * 0.62 : big, fontWeight: 900, color: BHT.accent, textAlign: "center", lineHeight: 1.05,
          textShadow: "0 6px 0 rgba(0,0,0,0.35)", transform: `scale(${interpolate(slam, [0, 1], [2.4, 1])}) rotate(${interpolate(slam, [0, 1], [-8, 0])}deg)`,
          opacity: Math.min(1, slam * 2),
        }}>{shout}</div>
        <div style={{ width: "100%", display: "flex", flexDirection: "column", gap: 16 * L.unit }}>
          {lines.map((line, i) => {
            const f = frame - lineAt(i);
            if (f < 0) return null;
            const pop = spring({ frame: f, fps, config: { damping: 11, stiffness: 170 } });
            const chat = chatLine(line);
            const right = chat ? names.indexOf(chat.who) % 2 === 1 : false;
            const older = frame >= (i + 1 < n ? lineAt(i + 1) : Infinity) ? 0.72 : 1;
            if (!chat) {
              return (
                <div key={i} style={{
                  alignSelf: "center", textAlign: "center", fontSize: font * 1.15, fontWeight: 800, opacity: pop * older,
                  transform: `scale(${interpolate(pop, [0, 1], [0.6, 1])})`,
                }}>{line}</div>
              );
            }
            return (
              <div key={i} style={{
                alignSelf: right ? "flex-end" : "flex-start", maxWidth: "86%", display: "flex", flexDirection: "column",
                alignItems: right ? "flex-end" : "flex-start", gap: 6 * L.unit, opacity: pop * older,
                transform: `translateY(${interpolate(pop, [0, 1], [40, 0])}px) scale(${interpolate(pop, [0, 1], [0.7, 1])})`,
                transformOrigin: right ? "right bottom" : "left bottom",
              }}>
                <div style={{ fontSize: font * 0.62, fontWeight: 800, color: right ? BHT.accent : BHT.primary, letterSpacing: 1 }}>{chat.who}</div>
                <div style={{
                  fontSize: font, fontWeight: 700, lineHeight: 1.3, padding: `${14 * L.unit}px ${22 * L.unit}px`,
                  borderRadius: 26 * L.unit, borderBottomLeftRadius: right ? 26 * L.unit : 6 * L.unit, borderBottomRightRadius: right ? 6 * L.unit : 26 * L.unit,
                  background: right ? "rgba(255,184,77,0.16)" : "rgba(76,194,255,0.16)", border: `2px solid ${right ? BHT.accent : BHT.primary}`,
                }}>{chat.say}</div>
              </div>
            );
          })}
        </div>
      </div>
      {stamp && sf >= 0 && (
        <div style={{
          position: "absolute", left: 0, right: 0, top: (L.top + L.bottom) / 2, display: "flex", justifyContent: "center",
        }}>
          <div style={{
            fontSize: big * 0.95, fontWeight: 900, color: BHT.bad, border: `${8 * L.unit}px solid ${BHT.bad}`, borderRadius: 18 * L.unit,
            padding: `${4 * L.unit}px ${34 * L.unit}px`, background: "rgba(11,27,51,0.55)", letterSpacing: 4,
            transform: `translateY(-50%) rotate(-12deg) scale(${interpolate(spring({ frame: sf, fps, config: { damping: 12, stiffness: 260 } }), [0, 1], [3.2, 1])})`,
            opacity: Math.min(1, sf / 3), boxShadow: "0 0 50px rgba(255,107,129,0.35)",
          }}>{stamp}</div>
        </div>
      )}
    </AbsoluteFill>
  );
};

/** "Đố nhanh": one question to answer in the comments. */
export const QuizCard: React.FC<{ question: string; kicker?: string; progress?: [number, number]; beats?: number[]; extra?: React.ReactNode }> = ({ question, kicker, progress, beats, extra }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const L = useBhtLayout();
  const q = spring({ frame: frame - 2, fps, config: { damping: 8, stiffness: 160 } });
  const text = spring({ frame: frame - 10, fps, config: { damping: 14 } });
  const ask = spring({ frame: frame - Math.round(durationInFrames * 0.4), fps, config: { damping: 10 } });
  const bob = Math.sin(frame / 7) * 8 * L.unit;
  return (
    <BhtBoard kicker={kicker} title="Đố nhanh" progress={progress} beats={beats}>
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 30 * L.unit }}>
        <div style={{
          width: (extra ? 110 : 150) * L.unit, height: (extra ? 110 : 150) * L.unit, borderRadius: "50%", border: `5px solid ${BHT.accent}`, color: BHT.accent,
          display: "flex", alignItems: "center", justifyContent: "center", fontSize: 110 * L.unit, fontWeight: 900,
          transform: `translateY(${bob}px) scale(${q}) rotate(${interpolate(q, [0, 1], [-90, 0])}deg)`,
          boxShadow: `0 0 ${40 + 16 * Math.sin(frame / 6)}px rgba(255,184,77,0.35)`,
        }}>?</div>
        <div style={{
          fontSize: (extra ? 44 : L.vertical ? 52 : 46) * L.unit, fontWeight: 800, textAlign: "center", lineHeight: 1.25, opacity: text,
          transform: `translateY(${interpolate(text, [0, 1], [30, 0])}px)`,
        }}>{question}</div>
        {extra ?? (
          <div style={{
            padding: `${10 * L.unit}px ${26 * L.unit}px`, borderRadius: 999, background: BHT.good, color: BHT.bg,
            fontWeight: 900, fontSize: 32 * L.unit, transform: `scale(${ask})`,
          }}>Ghi đáp án ở bình luận nha!</div>
        )}
      </div>
    </BhtBoard>
  );
};
