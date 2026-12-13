import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BHT, bhtLayout } from "./BhtBoard";

/**
 * Bít, the Ban Học tập mascot: a stick figure with a round head and a graduation cap,
 * drawn here so it scales cleanly and costs nothing to render. Poses follow the scene.
 */
export type MascotPose = "idle" | "wave" | "point" | "explain" | "think" | "cheer";

// Arm angles in degrees, SVG space (0 = out to the right, 90 = down, -90 = up). [upper, fore]
const POSES: Record<MascotPose, { l: [number, number]; r: [number, number] }> = {
  idle: { l: [112, 100], r: [68, 80] },
  wave: { l: [112, 100], r: [-35, -95] },
  point: { l: [118, 105], r: [-12, -22] },
  explain: { l: [150, 175], r: [35, -5] },
  think: { l: [112, 100], r: [115, -128] },
  cheer: { l: [-140, -110], r: [-40, -70] },
};

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

const Arm: React.FC<{ x: number; y: number; a: [number, number]; stick?: boolean }> = ({ x, y, a, stick }) => {
  const rad = (d: number) => (d * Math.PI) / 180;
  const ex = x + 34 * Math.cos(rad(a[0])), ey = y + 34 * Math.sin(rad(a[0]));
  const hx = ex + 30 * Math.cos(rad(a[1])), hy = ey + 30 * Math.sin(rad(a[1]));
  return (
    <g>
      <polyline points={`${x},${y} ${ex},${ey} ${hx},${hy}`} fill="none" stroke={BHT.text} strokeWidth={8} strokeLinecap="round" strokeLinejoin="round" />
      <circle cx={hx} cy={hy} r={7} fill={BHT.text} />
      {stick && <line x1={hx} y1={hy} x2={hx + 46 * Math.cos(rad(a[1]))} y2={hy + 46 * Math.sin(rad(a[1]))} stroke={BHT.accent} strokeWidth={5} strokeLinecap="round" />}
    </g>
  );
};

export const BhtMascotFigure: React.FC<{ pose: MascotPose; prev?: MascotPose; t: number; frame: number; mirror?: boolean }> = ({ pose, prev = pose, t, frame, mirror }) => {
  const from = POSES[prev] ?? POSES.idle;
  const to = POSES[pose] ?? POSES.idle;
  const k = Math.min(1, Math.max(0, t));
  const wave = pose === "wave" ? 22 * Math.sin(frame / 4) * k : 0;
  const cheer = pose === "cheer" ? 10 * Math.sin(frame / 5) * k : 0;
  const l: [number, number] = [lerp(from.l[0], to.l[0], k) - cheer, lerp(from.l[1], to.l[1], k) - cheer];
  const r: [number, number] = [lerp(from.r[0], to.r[0], k) + cheer, lerp(from.r[1], to.r[1], k) + wave];
  const blink = frame % 96 < 4 ? 0.15 : 1;
  const bob = 4 * Math.sin(frame / 12) + (pose === "cheer" ? -8 * Math.abs(Math.sin(frame / 6)) : 0);
  const tassel = 10 * Math.sin(frame / 10);
  const mouth = pose === "cheer" || pose === "wave" ? "M84,84 Q100,100 116,84" : pose === "think" ? "M88,88 L112,86" : "M86,85 Q100,95 114,85";
  return (
    <svg viewBox="0 0 200 270" width="100%" height="100%" style={{ overflow: "visible" }}>
      <ellipse cx={100} cy={262} rx={48} ry={7} fill="rgba(0,0,0,0.35)" />
      <g transform={`translate(0 ${bob})`}>
        <line x1={100} y1={185} x2={76} y2={252} stroke={BHT.text} strokeWidth={8} strokeLinecap="round" />
        <line x1={100} y1={185} x2={124} y2={252} stroke={BHT.text} strokeWidth={8} strokeLinecap="round" />
        <line x1={100} y1={116} x2={100} y2={186} stroke={BHT.text} strokeWidth={8} strokeLinecap="round" />
        <Arm x={100} y={134} a={l} />
        <Arm x={100} y={134} a={r} stick={pose === "point"} />
        <circle cx={100} cy={72} r={44} fill={BHT.surface} stroke={BHT.primary} strokeWidth={6} />
        <ellipse cx={84} cy={68} rx={6} ry={8 * blink} fill={BHT.text} />
        <ellipse cx={116} cy={68} rx={6} ry={8 * blink} fill={BHT.text} />
        <path d={mouth} fill="none" stroke={BHT.accent} strokeWidth={5} strokeLinecap="round" />
        <polygon points="100,14 152,30 100,46 48,30" fill={BHT.primary} />
        <rect x={80} y={34} width={40} height={14} rx={3} fill={BHT.primary} />
        <line x1={148} y1={30} x2={150 + tassel * 0.3} y2={56} stroke={BHT.accent} strokeWidth={4} strokeLinecap="round" />
        <circle cx={150 + tassel * 0.3} cy={58} r={5} fill={BHT.accent} />
        {pose === "think" && (
          <g opacity={k}>
            <circle cx={150} cy={2} r={6} fill={BHT.text} opacity={0.7} />
            <circle cx={166} cy={-14} r={9} fill={BHT.text} opacity={0.8} />
            <text x={186} y={-22} fontSize={44} fontWeight={900} fill={BHT.accent} transform={mirror ? "translate(398 0) scale(-1 1)" : undefined}>?</text>
          </g>
        )}
        {pose === "cheer" && [0, 1, 2].map((i) => (
          <text key={i} x={30 + i * 70} y={-10 - 12 * Math.abs(Math.sin(frame / 6 + i))} fontSize={30} fill={BHT.accent} opacity={k}>✦</text>
        ))}
      </g>
    </svg>
  );
};

type CutLike = { in_seconds: number; out_seconds: number; mascotPose?: MascotPose };

/** One mascot for the whole video, so it changes pose instead of reappearing every scene. */
export const BhtMascotLayer: React.FC<{ cuts: CutLike[] }> = ({ cuts }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const L = bhtLayout(width, height);
  const now = frame / fps;
  const index = cuts.findIndex((c) => now >= c.in_seconds && now < c.out_seconds);
  if (index < 0) return null;
  const cut = cuts[index];
  const pose = cut.mascotPose ?? "idle";
  const prev = index > 0 ? cuts[index - 1].mascotPose ?? "idle" : "idle";
  const t = (now - cut.in_seconds) * fps / 10;
  const enter = spring({ frame, fps, config: { damping: 12 } });
  const end = cuts[cuts.length - 1].out_seconds * fps;
  const leave = interpolate(frame, [end - 12, end], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const w = (L.mascot.size * 200) / 270;
  return (
    <div style={{
      position: "absolute", left: L.mascot.x, top: L.mascot.y, width: w, height: L.mascot.size,
      transform: `scale(${enter * leave}) scaleX(${L.mascot.mirror ? -1 : 1})`, transformOrigin: "50% 100%",
    }}>
      <BhtMascotFigure pose={pose} prev={index > 0 ? prev : "idle"} t={t} frame={frame} mirror={L.mascot.mirror} />
    </div>
  );
};
