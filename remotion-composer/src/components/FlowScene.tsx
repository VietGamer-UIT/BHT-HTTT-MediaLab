import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BHT, BhtBoard, SpokenWord, beatFrames, revealFrame, spokenFrames, useBhtLayout } from "./BhtBoard";
import { Trap, TrapCard, trapFrame } from "./BhtBeats";
import { PlotFigure, PlotView } from "./PlotView";

/** Steps appear one at a time, joined by a drawing connector; the current step glows. */
export const FlowScene: React.FC<{ title?: string; steps: string[]; caption?: string; kicker?: string; figure?: PlotFigure | null; beats?: number[]; progress?: [number, number]; trap?: Trap | null; words?: SpokenWord[] }> = ({ title, steps, caption, kicker, figure, beats, progress, trap, words }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const L = useBhtLayout();
  const n = Math.max(1, steps.length);
  const column = L.vertical || n > 4 || !!figure;
  const per = (durationInFrames * 0.8) / n;
  const B = beatFrames(beats, fps);
  // Each step lands on its own sentence when the voice gives one; otherwise steps share the card evenly.
  const beat = (i: number) => (B.length > 1 ? revealFrame(i, n, B, durationInFrames, 0.05, 0.8) : i * per);
  const when = spokenFrames(steps, words, fps, beat, 0);
  const at = (i: number) => when[i] ?? beat(i);
  const current = Math.max(0, steps.reduce((c, _, i) => (frame >= at(i) ? i : c), 0));
  const slots = n + (trap ? 1.3 : 0);
  const aw = L.width - L.left - L.right;
  const ah = (L.bottom - L.top) * (figure ? (L.vertical ? 0.3 : 0.6) : 0.7);
  const font = (column ? Math.min(figure ? 34 : 40, (ah / slots) * 0.42 / L.unit) : 34) * L.unit;
  return (
    <BhtBoard kicker={kicker ?? "Từng bước"} title={title || caption} beats={beats} progress={progress}>
      <WithFigure figure={figure} font={font}>
      <div style={{
        display: "flex", flexDirection: column ? "column" : "row", alignItems: column ? "stretch" : "center",
        justifyContent: "center", gap: (column ? 14 : 0) * L.unit, width: column ? Math.min(aw, 900 * L.unit) : aw, margin: "0 auto",
      }}>
        {steps.map((step, i) => {
          const start = at(i);
          const enter = spring({ frame: frame - start, fps, config: { damping: 15, mass: 0.8 } });
          const on = i === current;
          const glow = on ? 0.5 + 0.5 * Math.sin(frame / 6) : 0;
          const line = interpolate(frame - start, [0, per * 0.5], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          return (
            <React.Fragment key={i}>
              {i > 0 && !column && (
                <div style={{ width: 46 * L.unit, height: 5 * L.unit, background: BHT.line, position: "relative", flex: "none" }}>
                  <div style={{ position: "absolute", inset: 0, width: `${line * 100}%`, background: BHT.primary }} />
                </div>
              )}
              <div style={{
                display: "flex", alignItems: "center", gap: 18 * L.unit, flex: column ? "none" : 1,
                padding: `${16 * L.unit}px ${22 * L.unit}px`, borderRadius: 20 * L.unit,
                background: on ? "rgba(76,194,255,0.16)" : BHT.surface,
                border: `2px solid ${on ? BHT.primary : BHT.line}`,
                boxShadow: on ? `0 0 ${30 + 20 * glow}px rgba(76,194,255,0.45)` : "none",
                opacity: enter,
                transform: `translate${column ? "X" : "Y"}(${(1 - enter) * 60}px) scale(${0.92 + 0.08 * enter})`,
              }}>
                <div style={{
                  width: 58 * L.unit, height: 58 * L.unit, borderRadius: "50%", flex: "none", display: "flex",
                  alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: 30 * L.unit,
                  background: i <= current ? BHT.accent : BHT.line, color: BHT.bg,
                }}>{i < current ? "✓" : i + 1}</div>
                <div style={{ fontSize: font, fontWeight: 700, lineHeight: 1.3, color: BHT.text }}>{step}</div>
              </div>
            </React.Fragment>
          );
        })}
        {trap && column && <TrapCard trap={trap} font={font * 0.85} at={trapFrame(n, B, durationInFrames, at(n - 1))} />}
      </div>
      {trap && !column && <div style={{ marginTop: 18 * L.unit }}><TrapCard trap={trap} font={font * 0.85} at={trapFrame(n, B, durationInFrames, at(n - 1))} /></div>}
      </WithFigure>
    </BhtBoard>
  );
};

/** Puts the list above the figure in 9:16 and beside it in 16:9; without a figure it changes nothing. */
export const WithFigure: React.FC<{ figure?: PlotFigure | null; font: number; children: React.ReactNode }> = ({ figure, font, children }) => {
  const L = useBhtLayout();
  if (!figure) return <>{children}</>;
  return (
    <div style={{ height: "100%", display: "flex", flexDirection: L.vertical ? "column" : "row", gap: 20 * L.unit, alignItems: "stretch" }}>
      <div style={{ flex: "none", width: L.vertical ? "100%" : "44%", display: "flex", flexDirection: "column", justifyContent: "center" }}>{children}</div>
      <PlotView figure={figure} fontSize={font * 0.72} />
    </div>
  );
};
