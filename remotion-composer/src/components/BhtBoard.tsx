import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

/** Ban Học tập palette (assets/branding/ban-hoc-tap-httt/brand.yaml). */
export const BHT = {
  bg: "#0B1B33", surface: "#14294A", primary: "#4CC2FF", accent: "#FFB84D",
  text: "#F5F8FC", muted: "#9DB2CE", good: "#4ADE9B", bad: "#FF6B81", line: "rgba(157,178,206,0.22)",
  font: "'Be Vietnam Pro', 'Segoe UI', 'Noto Sans', sans-serif",
};

/** Navy board with a moving grid; leaves the top-center band free for the logo watermark. */
export const BhtBoard: React.FC<{ title?: string; kicker?: string; children: React.ReactNode }> = ({ title, kicker, children }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const unit = Math.min(width, height) / 1080;
  const enter = spring({ frame, fps, config: { damping: 18 } });
  const drift = (frame * 0.4) % 60;
  return (
    <AbsoluteFill style={{ background: BHT.bg, color: BHT.text, fontFamily: BHT.font }}>
      <AbsoluteFill style={{
        backgroundImage: `linear-gradient(${BHT.line} 1px, transparent 1px), linear-gradient(90deg, ${BHT.line} 1px, transparent 1px)`,
        backgroundSize: "60px 60px", backgroundPosition: `${drift}px ${drift}px`, opacity: 0.55,
      }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 40%, rgba(76,194,255,0.10), transparent 65%)" }} />
      <div style={{
        position: "absolute", left: "6%", right: "6%", top: height > width ? "13%" : "15%", bottom: "17%",
        display: "flex", flexDirection: "column", gap: 22 * unit,
        opacity: enter, transform: `translateY(${interpolate(enter, [0, 1], [24, 0])}px)`,
      }}>
        {(kicker || title) && (
          <div>
            {kicker && <div style={{ color: BHT.primary, fontWeight: 700, letterSpacing: 2, fontSize: 20 * unit }}>{kicker}</div>}
            {title && <div style={{ fontWeight: 800, fontSize: 52 * unit, lineHeight: 1.15, marginTop: 6 * unit }}>{title}</div>}
          </div>
        )}
        <div style={{ flex: 1, minHeight: 0, display: "flex", flexDirection: "column", justifyContent: "center" }}>{children}</div>
      </div>
    </AbsoluteFill>
  );
};
