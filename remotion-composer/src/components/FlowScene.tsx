import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BHT, BhtBoard } from "./BhtBoard";

/** Steps appear one by one, linked by arrows; the newest step is lit. */
export const FlowScene: React.FC<{ title?: string; steps: string[]; caption?: string }> = ({ title, steps, caption }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const unit = Math.min(width, height) / 1080;
  const vertical = height > width || steps.length > 4;
  const per = (durationInFrames * 0.8) / Math.max(1, steps.length);
  const shown = Math.min(steps.length, Math.floor(frame / per) + 1);
  return (
    <BhtBoard kicker="BHT HTTT · TỪNG BƯỚC" title={title}>
      <div style={{
        display: "flex", flexDirection: vertical && height > width ? "column" : "row", flexWrap: "wrap",
        alignItems: "center", justifyContent: "center", gap: 14 * unit,
      }}>
        {steps.map((step, i) => {
          const s = spring({ frame: frame - i * per, fps, config: { damping: 14 } });
          const active = i === shown - 1;
          return (
            <React.Fragment key={i}>
              {i > 0 && (
                <div style={{ color: i < shown ? BHT.primary : "transparent", fontSize: 44 * unit, fontWeight: 800 }}>→</div>
              )}
              <div style={{
                opacity: i < shown ? s : 0, transform: `scale(${interpolate(s, [0, 1], [0.85, active ? 1.06 : 1])})`,
                background: active ? BHT.primary : BHT.surface, color: active ? BHT.bg : BHT.text,
                border: `3px solid ${active ? BHT.primary : BHT.line}`, borderRadius: 20,
                padding: `${22 * unit}px ${26 * unit}px`, fontSize: 34 * unit, fontWeight: 700,
                maxWidth: (vertical ? 0.3 : 0.38) * width, textAlign: "center",
                boxShadow: active ? "0 0 40px rgba(76,194,255,0.45)" : "none",
              }}>
                <div style={{ fontSize: 20 * unit, opacity: 0.75, marginBottom: 4 }}>{i + 1}</div>
                {step}
              </div>
            </React.Fragment>
          );
        })}
      </div>
      {caption && <div style={{ marginTop: 28 * unit, textAlign: "center", color: BHT.muted, fontSize: 26 * unit }}>{caption}</div>}
    </BhtBoard>
  );
};
