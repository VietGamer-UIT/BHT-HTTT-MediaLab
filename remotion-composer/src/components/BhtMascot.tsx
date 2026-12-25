import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { bhtLayout } from "./BhtBoard";

/**
 * MediaLab, the Ban Học tập mascot: a chubby round character with soft 3D shading, big glossy
 * eyes and a graduation cap. Drawn as SVG so it scales cleanly and costs nothing to render.
 * Poses follow the scene; all motion is driven by the frame number so renders are deterministic.
 */
export type MascotPose = "idle" | "wave" | "point" | "explain" | "think" | "surprise" | "cheer" | "trap" | "snap";

const ARM = "#2F55D6";
const INK = "#14183D";
const MOUTH = "#3A1636";
const TONGUE = "#FF7A9A";

const Hand: React.FC<{ cx: number; cy: number; rot?: number; id: string; rx?: number; ry?: number }> = ({ cx, cy, rot = 0, id, rx = 11.5, ry = 18 }) => (
  <ellipse cx={cx} cy={cy} rx={rx} ry={ry} fill={`url(#${id}arm)`} transform={`rotate(${rot} ${cx} ${cy})`} />
);

const BODY = ["M100,66", "C150,66 172,104 172,140", "C172,180 142,202 100,202", "C58,202 28,180 28,140", "C28,104 50,66 100,66Z"].join(" ");

export const BhtMascotFigure: React.FC<{ pose: MascotPose; prev?: MascotPose; t: number; frame: number; mirror?: boolean }> = ({ pose, t, frame, mirror }) => {
  const id = "mlm" + React.useId().replace(/[^a-zA-Z0-9]/g, "");
  const k = Math.min(1, Math.max(0, t));
  const happy = pose === "cheer";
  const surprised = pose === "surprise" || pose === "trap";
  const jump = happy ? Math.abs(Math.sin(frame / 7)) : 0;
  const bob = happy ? -30 * jump * k : -5 * (0.5 + 0.5 * Math.sin(frame / 12));
  const squash = happy ? 1 + 0.05 * (1 - jump) : 1 + 0.015 * Math.sin(frame / 12);
  const blink = frame % 110 < 4 ? 0.12 : 1;
  const tassel = 9 * Math.sin(frame / 11);
  const look = pose === "point" ? 6 : pose === "think" ? 3 : 0;
  const lookY = pose === "think" ? -4 : 0;
  const wave = 22 * Math.sin(frame / 4);
  const rest = <Hand cx={32} cy={152} rot={25} id={id} />;
  const arms: Record<MascotPose, [React.ReactNode, React.ReactNode]> = {
    idle: [rest, <Hand key="r" cx={168} cy={152} rot={-25} id={id} />],
    wave: [rest, <Hand key="r" cx={172} cy={108} rot={30 + wave} id={id} />],
    point: [rest, <Hand key="r" cx={182} cy={136} id={id} rx={19} ry={11} />],
    explain: [rest, <Hand key="r" cx={174} cy={110} rot={40 + 8 * Math.sin(frame / 9)} id={id} />],
    think: [rest, <Hand key="r" cx={126} cy={160} id={id} rx={12} ry={11} />],
    surprise: [<Hand key="l" cx={26} cy={124} rot={-55} id={id} />, <Hand key="r" cx={174} cy={124} rot={55} id={id} />],
    cheer: [<Hand key="l" cx={34} cy={100} rot={-35 - 10 * Math.sin(frame / 5)} id={id} />, <Hand key="r" cx={166} cy={100} rot={35 + 10 * Math.sin(frame / 5)} id={id} />],
    // Both hands hold a prop in front of the belly: the "BẪY!" sign or a camera (drawn after the body).
    trap: [rest, <Hand key="r" cx={168} cy={152} rot={-25} id={id} />],
    snap: [rest, <Hand key="r" cx={168} cy={152} rot={-25} id={id} />],
  };
  const [back, front] = arms[pose] ?? arms.idle;
  const eye = (cx: number) => happy ? (
    <path d={`M${cx - 12} 122 Q${cx} 108 ${cx + 12} 122`} stroke={INK} strokeWidth={6} fill="none" strokeLinecap="round" />
  ) : (
    <g transform={`translate(0 ${120 * (1 - blink)}) scale(1 ${blink})`}>
      <ellipse cx={cx} cy={120} rx={surprised ? 15 : 13.5} ry={surprised ? 18.5 : 17} fill={`url(#${id}eye)`} />
      <circle cx={cx + 5 + look / 2} cy={112 + lookY / 2} r={5.6} fill="#fff" />
      <circle cx={cx - 5 + look / 2} cy={127 + lookY / 2} r={2.6} fill="#fff" opacity={0.9} />
    </g>
  );
  const mouth = happy ? (
    <><path d="M86 140 Q100 160 114 140 Z" fill={MOUTH} /><path d="M92 149 Q100 156 108 149" fill={TONGUE} /></>
  ) : surprised ? (
    <><ellipse cx={100} cy={146} rx={7} ry={9} fill={MOUTH} /><ellipse cx={100} cy={150} rx={4} ry={3} fill={TONGUE} /></>
  ) : pose === "explain" || pose === "wave" ? (
    <><path d="M89 142 Q100 156 111 142 Z" fill={MOUTH} /><path d="M94 148 Q100 153 106 148" fill={TONGUE} /></>
  ) : pose === "think" ? (
    <path d="M92 146 Q98 143 108 146" stroke={MOUTH} strokeWidth={3.5} fill="none" strokeLinecap="round" />
  ) : (
    <path d="M90 142 Q95 149 100 142 Q105 149 110 142" stroke={MOUTH} strokeWidth={3.5} fill="none" strokeLinecap="round" strokeLinejoin="round" />
  );
  const fx = (x: number) => (mirror ? 210 - x : x);
  const float = 4 * Math.sin(frame / 8);
  return (
    <svg viewBox="0 0 210 225" width="100%" height="100%" style={{ overflow: "visible" }}>
      <defs>
        <radialGradient id={`${id}body`} cx="38%" cy="30%" r="75%"><stop offset="0" stopColor="#B8E9FF" /><stop offset=".35" stopColor="#5DB8FF" /><stop offset=".75" stopColor="#3567E8" /><stop offset="1" stopColor="#2236A8" /></radialGradient>
        <radialGradient id={`${id}shade`} cx="70%" cy="85%" r="60%"><stop offset="0" stopColor="#121C6E" stopOpacity={0.55} /><stop offset="1" stopColor="#121C6E" stopOpacity={0} /></radialGradient>
        <radialGradient id={`${id}belly`} cx="45%" cy="35%" r="70%"><stop offset="0" stopColor="#FFFFFF" /><stop offset="1" stopColor="#CFE6FF" /></radialGradient>
        <radialGradient id={`${id}arm`} cx="35%" cy="30%" r="80%"><stop offset="0" stopColor="#8FD3FF" /><stop offset="1" stopColor={ARM} /></radialGradient>
        <radialGradient id={`${id}eye`} cx="45%" cy="40%" r="70%"><stop offset="0" stopColor="#3A4FB8" /><stop offset=".55" stopColor="#1A1F55" /><stop offset="1" stopColor="#0D0F2E" /></radialGradient>
        <linearGradient id={`${id}cap`} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#3A4FA8" /><stop offset="1" stopColor="#141B4D" /></linearGradient>
        <radialGradient id={`${id}gold`} cx="35%" cy="30%" r="70%"><stop offset="0" stopColor="#FFF1B8" /><stop offset="1" stopColor="#F0A21F" /></radialGradient>
        <filter id={`${id}soft`} x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation={3} /></filter>
      </defs>
      <ellipse cx={105} cy={212} rx={52 * (1 - 0.35 * jump * k)} ry={8} fill="#000" opacity={0.28} />
      <g opacity={k}>
        {pose === "think" && (
          <g transform={`translate(0 ${float})`}>
            <circle cx={fx(172)} cy={40} r={20} fill="#fff" /><circle cx={fx(152)} cy={66} r={6} fill="#fff" />
            <text x={fx(172)} y={49} textAnchor="middle" fontSize={26} fontWeight={800} fill="#2D4BD8">?</text>
          </g>
        )}
        {pose === "explain" && (
          <g transform={`translate(0 ${float})`}>
            <rect x={fx(176) - 22} y={22} width={44} height={30} rx={9} fill="#fff" />
            <text x={fx(176)} y={43} textAnchor="middle" fontSize={16} fontWeight={800} fill="#2D4BD8">Δ</text>
          </g>
        )}
        {surprised && (
          <text x={fx(170)} y={58 + float} fontSize={44} fontWeight={900} fill="#FFC95C">!</text>
        )}
        {happy && [[30, 50, 1], [176, 40, 0.7], [184, 96, 0.9], [22, 104, 0.6]].map(([x, y, s], i) => (
          <path key={i} transform={`translate(${x} ${y}) scale(${s * (0.5 + 0.5 * Math.abs(Math.sin(frame / 8 + i)))})`} d="M0 -12 L3 -3 L12 0 L3 3 L0 12 L-3 3 L-12 0 L-3 -3Z" fill="#FFC95C" />
        ))}
      </g>
      <g transform={mirror ? "translate(210 0) scale(-1 1)" : undefined}>
        <g transform={`translate(105 205) scale(${2 - squash} ${squash}) translate(-100 ${-205 + bob})`}>
          <ellipse cx={76} cy={196} rx={18} ry={11} fill={`url(#${id}arm)`} />
          <ellipse cx={124} cy={196} rx={18} ry={11} fill={`url(#${id}arm)`} />
          {back}
          <path d={BODY} fill={`url(#${id}body)`} />
          <path d={BODY} fill={`url(#${id}shade)`} />
          <ellipse cx={70} cy={88} rx={22} ry={11} fill="#fff" opacity={0.55} filter={`url(#${id}soft)`} transform="rotate(-25 70 88)" />
          <ellipse cx={100} cy={176} rx={34} ry={20} fill={`url(#${id}belly)`} opacity={0.92} />
          <ellipse cx={58} cy={142} rx={12} ry={7} fill="#FF8FB1" opacity={0.6} />
          <ellipse cx={142} cy={142} rx={12} ry={7} fill="#FF8FB1" opacity={0.6} />
          {eye(76)}{eye(124)}
          {mouth}
          {front}
          <g transform="rotate(-8 100 64)">
            <path d="M68 70 Q100 52 132 70 L130 82 Q100 70 70 82Z" fill="#1B2462" />
            <path d="M100 34 L152 54 L100 74 L48 54Z" fill={`url(#${id}cap)`} />
            <path d="M100 34 L152 54 L100 46 L48 54Z" fill="#fff" opacity={0.12} />
            <circle cx={100} cy={54} r={5} fill={`url(#${id}gold)`} />
            <g transform={`rotate(${tassel} 100 54)`}>
              <path d="M100 54 Q128 58 140 70" stroke="#F0A21F" strokeWidth={3} fill="none" />
              <path d="M136 68 L146 68 L148 90 L134 90Z" fill={`url(#${id}gold)`} />
            </g>
          </g>
        </g>
      </g>
      {(pose === "trap" || pose === "snap") && (
        <g opacity={k} transform={`translate(0 ${bob + (pose === "trap" ? -3 * Math.abs(Math.sin(frame / 5)) : 0)})`}>
          {pose === "trap" ? (
            <g transform={`rotate(${-6 + 3 * Math.sin(frame / 6)} 105 168)`}>
              <rect x={58} y={146} width={94} height={44} rx={8} fill="#FF6B81" stroke="#fff" strokeWidth={3} />
              <text x={105} y={177} textAnchor="middle" fontSize={25} fontWeight={900} fill="#fff">BẪY!</text>
            </g>
          ) : (
            <g>
              <rect x={66} y={150} width={78} height={48} rx={9} fill="#1B2462" stroke="#9DB2CE" strokeWidth={2.5} />
              <rect x={78} y={143} width={22} height={10} rx={3} fill="#1B2462" />
              <circle cx={105} cy={174} r={15} fill="#0D0F2E" stroke="#4CC2FF" strokeWidth={4} />
              <circle cx={100} cy={169} r={4} fill="#fff" opacity={0.8} />
              {frame % 45 < 4 && <circle cx={130} cy={160} r={26} fill="#fff" opacity={0.85} />}
            </g>
          )}
          <ellipse cx={58} cy={170} rx={11} ry={15} fill={`url(#${id}arm)`} />
          <ellipse cx={152} cy={170} rx={11} ry={15} fill={`url(#${id}arm)`} />
        </g>
      )}
    </svg>
  );
};

type CutLike = { in_seconds: number; out_seconds: number; mascotPose?: MascotPose; mascotThen?: MascotPose };

/** One mascot for the whole video, so it changes pose instead of reappearing every scene. */
export const BhtMascotLayer: React.FC<{ cuts: CutLike[] }> = ({ cuts }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const L = bhtLayout(width, height);
  const now = frame / fps;
  const index = cuts.findIndex((c) => now >= c.in_seconds && now < c.out_seconds);
  if (index < 0) return null;
  const cut = cuts[index];
  // A cut may change expression halfway, e.g. wave to open the video, then think about the question.
  const half = (cut.in_seconds + cut.out_seconds) / 2;
  const second = cut.mascotThen && now >= half;
  const pose = (second ? cut.mascotThen : cut.mascotPose) ?? "idle";
  const prevCut = index > 0 ? cuts[index - 1] : undefined;
  const prev = second ? cut.mascotPose ?? "idle" : (prevCut?.mascotThen ?? prevCut?.mascotPose ?? "idle");
  const t = (now - (second ? half : cut.in_seconds)) * fps / 10;
  const enter = spring({ frame, fps, config: { damping: 12 } });
  const end = cuts[cuts.length - 1].out_seconds * fps;
  const leave = interpolate(frame, [end - 12, end], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const w = (L.mascot.size * 210) / 225;
  return (
    <div style={{
      position: "absolute", left: L.mascot.x, top: L.mascot.y, width: w, height: L.mascot.size,
      transform: `scale(${enter * leave})`, transformOrigin: "50% 100%",
    }}>
      <BhtMascotFigure pose={pose} prev={prev} t={t} frame={frame} mirror={L.mascot.mirror} />
    </div>
  );
};
