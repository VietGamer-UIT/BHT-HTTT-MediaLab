import React from "react";
import { Img, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { resolveAsset } from "../lib/resolveAsset";
import { BHT } from "./BhtBoard";

/** What tools/video/bht_plot.py sends: a curve chart, a turning 3D wireframe, or a picture file. */
export type PlotFigure = {
  src?: string;
  plot?: Plot2D | Plot3D;
};
type Plot2D = {
  kind: "2d"; equal?: boolean; axes: [string, string]; x: (number | null)[]; xRange: [number, number]; yRange: [number, number];
  curves: { label: string; color: string; y: (number | null)[] }[];
  regions: { label: string; color: string; runs: [number, number, number, number][]; edge?: [number, number][] }[];
};
type Plot3D = {
  kind: "3d"; axes: [string, string, string]; domain?: string | null;
  surfaces: { label: string; color: string; rows: number; cols: number; a: (number | null)[]; b: (number | null)[]; v: (number | null)[] }[];
};

const niceStep = (span: number) => {
  const raw = span / 5;
  const p = Math.pow(10, Math.floor(Math.log10(raw)));
  const m = raw / p;
  return (m < 1.5 ? 1 : m < 3.5 ? 2 : m < 7.5 ? 5 : 10) * p;
};
const fmt = (v: number) => (Math.abs(v) < 1e-9 ? "0" : Number(v.toFixed(2)).toString().replace("-", "−"));

const Legend: React.FC<{ items: { label: string; color: string }[]; fontSize: number }> = ({ items, fontSize }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: fontSize * 0.5, marginBottom: fontSize * 0.4 }}>
      {items.map((item, i) => {
        const s = spring({ frame: frame - 6 - i * 10, fps, config: { damping: 14 } });
        return (
          <div key={i} style={{
            opacity: s, transform: `translateY(${(1 - s) * 16}px)`, display: "flex", alignItems: "center", gap: fontSize * 0.35,
            background: BHT.surface, borderRadius: 999, padding: `${fontSize * 0.2}px ${fontSize * 0.55}px`,
            border: `2px solid ${item.color}`, fontSize, fontWeight: 700, color: BHT.text,
          }}>
            <span style={{ width: fontSize * 0.6, height: fontSize * 0.6, borderRadius: "50%", background: item.color, flex: "none" }} />
            {item.label}
          </div>
        );
      })}
    </div>
  );
};

const Plane: React.FC<{ plot: Plot2D }> = ({ plot }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const W = 1000, H = 720, ml = 70, mr = 30, mt = 24, mb = 56;
  let [x0, x1] = plot.xRange;
  let [y0, y1] = plot.yRange;
  if (plot.equal) {
    // Same unit on both axes, so a circle stays round: widen whichever range is too short for the box.
    const pw = W - ml - mr, ph = H - mt - mb;
    const unit = Math.min(pw / (x1 - x0), ph / (y1 - y0));
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    [x0, x1] = [cx - pw / unit / 2, cx + pw / unit / 2];
    [y0, y1] = [cy - ph / unit / 2, cy + ph / unit / 2];
  }
  const px = (x: number) => ml + ((x - x0) / (x1 - x0)) * (W - ml - mr);
  const py = (y: number) => H - mb - ((y - y0) / (y1 - y0)) * (H - mt - mb);
  const xs = niceStep(x1 - x0), ys = niceStep(y1 - y0);
  const ticksX: number[] = [], ticksY: number[] = [];
  for (let v = Math.ceil(x0 / xs) * xs; v <= x1 + 1e-9; v += xs) ticksX.push(v);
  for (let v = Math.ceil(y0 / ys) * ys; v <= y1 + 1e-9; v += ys) ticksY.push(v);
  const axisY = y0 <= 0 && y1 >= 0 ? py(0) : H - mb;
  const axisX = x0 <= 0 && x1 >= 0 ? px(0) : ml;
  const span = y1 - y0;
  const grid = spring({ frame, fps, config: { damping: 30 } });
  const paths = plot.curves.map((c) => {
    let d = "", pen = false, prev: number | null = null;
    plot.x.forEach((x, i) => {
      const y = c.y[i];
      if (x === null || y === null || y < y0 - span || y > y1 + span) {
        pen = false;
        prev = null;
        return;
      }
      if (prev !== null && Math.abs(y - prev) > span * 0.6) pen = false;
      d += `${pen ? "L" : "M"}${px(x).toFixed(1)},${py(y).toFixed(1)}`;
      pen = true;
      prev = y;
    });
    return d;
  });
  return (
    <svg viewBox={`0 0 ${W} ${H}`} style={{ width: "100%", height: "100%" }} preserveAspectRatio="xMidYMid meet">
      <defs><clipPath id="plot-area"><rect x={ml} y={mt} width={W - ml - mr} height={H - mt - mb} /></clipPath></defs>
      <g opacity={grid}>
        <rect x={ml} y={mt} width={W - ml - mr} height={H - mt - mb} rx={14} fill="rgba(20,41,74,0.55)" stroke={BHT.line} />
        {ticksX.map((v) => <line key={`gx${v}`} x1={px(v)} x2={px(v)} y1={mt} y2={H - mb} stroke={BHT.line} />)}
        {ticksY.map((v) => <line key={`gy${v}`} y1={py(v)} y2={py(v)} x1={ml} x2={W - mr} stroke={BHT.line} />)}
        <line x1={ml} x2={W - mr} y1={axisY} y2={axisY} stroke={BHT.muted} strokeWidth={3} />
        <line x1={axisX} x2={axisX} y1={mt} y2={H - mb} stroke={BHT.muted} strokeWidth={3} />
        {ticksX.map((v) => <text key={`tx${v}`} x={px(v)} y={H - mb + 34} fill={BHT.muted} fontSize={24} textAnchor="middle">{fmt(v)}</text>)}
        {ticksY.map((v) => <text key={`ty${v}`} x={ml - 12} y={py(v) + 8} fill={BHT.muted} fontSize={24} textAnchor="end">{fmt(v)}</text>)}
        <text x={W - mr - 6} y={axisY - 12} fill={BHT.text} fontSize={30} fontWeight={800} textAnchor="end">{plot.axes[0]}</text>
        <text x={axisX + 12} y={mt + 32} fill={BHT.text} fontSize={30} fontWeight={800}>{plot.axes[1]}</text>
      </g>
      <g clipPath="url(#plot-area)">
        {plot.regions.map((r, i) => {
          const o = spring({ frame: frame - 10 - i * 12, fps, config: { damping: 20 } });
          return (
            <g key={`r${i}`}>
              <g opacity={0.5 * o}>
                {r.runs.map(([a, b, c, d], j) => (
                  <rect key={j} x={px(a)} y={py(d)} width={Math.max(0.5, px(b) - px(a)) + 0.6} height={Math.max(0.5, py(c) - py(d)) + 0.6} fill={r.color} />
                ))}
              </g>
              <g opacity={o} fill={r.color}>
                {(r.edge ?? []).map(([a, b], j) => <circle key={j} cx={px(a)} cy={py(b)} r={3.4} />)}
              </g>
            </g>
          );
        })}
        {paths.map((d, i) => {
          const draw = interpolate(frame, [12 + i * 18, 52 + i * 18], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          return (
            <path key={`c${i}`} d={d} fill="none" stroke={plot.curves[i].color} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round"
              pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - draw}
              style={{ filter: `drop-shadow(0 0 8px ${plot.curves[i].color})` }} />
          );
        })}
      </g>
    </svg>
  );
};

const polyline = (points: (number[] | null)[]) => {
  let d = "", pen = false;
  for (const p of points) {
    if (!p) {
      pen = false;
      continue;
    }
    d += `${pen ? "L" : "M"}${p[0].toFixed(1)},${p[1].toFixed(1)}`;
    pen = true;
  }
  return d;
};

const Space: React.FC<{ plot: Plot3D }> = ({ plot }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const S = 800;
  // Points in drawing order: X = first input, Y = output (up), Z = second input.
  const pts = plot.surfaces.map((s) => s.a.map((a, i) => (a === null || s.b[i] === null || s.v[i] === null ? null : [a, s.v[i] as number, s.b[i] as number])));
  const all = pts.flat().filter((p): p is number[] => p !== null);
  const lo = [0, 1, 2].map((k) => Math.min(...all.map((p) => p[k])));
  const hi = [0, 1, 2].map((k) => Math.max(...all.map((p) => p[k])));
  const c = lo.map((v, k) => (v + hi[k]) / 2);
  const radius = Math.max(1e-6, ...all.map((p) => Math.hypot(p[0] - c[0], p[1] - c[1], p[2] - c[2])));
  const scale = (S * 0.46) / radius;
  const theta = -0.7 + frame * 0.012;
  const phi = 0.42;
  const project = (p: number[]) => {
    const x = p[0] - c[0], y = p[1] - c[1], z = p[2] - c[2];
    const x1 = x * Math.cos(theta) - z * Math.sin(theta);
    const z1 = x * Math.sin(theta) + z * Math.cos(theta);
    const y2 = y * Math.cos(phi) - z1 * Math.sin(phi);
    const depth = y * Math.sin(phi) + z1 * Math.cos(phi);
    return [S / 2 + x1 * scale, S / 2 - y2 * scale, depth];
  };
  type Quad = { d: string; depth: number; color: string; o: number };
  const quads: Quad[] = [];
  const lines: { d: string; color: string; o: number }[] = [];
  plot.surfaces.forEach((s, si) => {
    const grow = spring({ frame: frame - 8 - si * 16, fps, config: { damping: 18 } });
    const at = (r: number, q: number) => pts[si][r * s.cols + q];
    const pr = pts[si].map((p) => (p ? project(p) : null));
    const P = (r: number, q: number) => pr[r * s.cols + q];
    for (let r = 0; r < s.rows - 1; r++) {
      for (let q = 0; q < s.cols - 1; q++) {
        const corners = [P(r, q), P(r, q + 1), P(r + 1, q + 1), P(r + 1, q)];
        if (corners.some((k) => k === null) || [at(r, q), at(r, q + 1), at(r + 1, q + 1), at(r + 1, q)].some((k) => k === null)) continue;
        const k = corners as number[][];
        quads.push({
          d: `M${k.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join("L")}Z`,
          depth: (k[0][2] + k[1][2] + k[2][2] + k[3][2]) / 4, color: s.color, o: grow,
        });
      }
    }
    for (let r = 0; r < s.rows; r++) {
      lines.push({ d: polyline(Array.from({ length: s.cols }, (_, q) => P(r, q))), color: s.color, o: grow });
    }
    for (let q = 0; q < s.cols; q += 2) {
      lines.push({ d: polyline(Array.from({ length: s.rows }, (_, r) => P(r, q))), color: s.color, o: grow });
    }
  });
  quads.sort((a, b) => a.depth - b.depth);
  const axisLen = radius * 1.05;
  const axes = [0, 1, 2].map((k) => {
    const a = [...c], b = [...c];
    a[k] = c[k] - axisLen;
    b[k] = c[k] + axisLen;
    return { from: project(a), to: project(b), name: plot.axes[k] };
  });
  const show = spring({ frame, fps, config: { damping: 30 } });
  return (
    <svg viewBox={`0 0 ${S} ${S}`} style={{ width: "100%", height: "100%" }} preserveAspectRatio="xMidYMid meet">
      <g opacity={show}>
        {axes.map((ax, i) => (
          <g key={i}>
            <line x1={ax.from[0]} y1={ax.from[1]} x2={ax.to[0]} y2={ax.to[1]} stroke={BHT.muted} strokeWidth={2.5} strokeDasharray="10 8" />
            <text x={ax.to[0]} y={ax.to[1] - 10} fill={BHT.text} fontSize={34} fontWeight={800} textAnchor="middle">{ax.name}</text>
          </g>
        ))}
      </g>
      {quads.map((q, i) => <path key={`q${i}`} d={q.d} fill={q.color} opacity={0.16 * q.o} />)}
      {lines.map((l, i) => <path key={`l${i}`} d={l.d} fill="none" stroke={l.color} strokeWidth={1.8} opacity={0.85 * l.o} />)}
    </svg>
  );
};

/** A figure under the list on a lesson card: a graph the video draws, or the user's own picture. */
export const PlotView: React.FC<{ figure: PlotFigure; fontSize: number }> = ({ figure, fontSize }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame: frame - 4, fps, config: { damping: 18 } });
  const plot = figure.plot;
  const legend = plot
    ? plot.kind === "2d"
      ? [...plot.curves, ...plot.regions].map((c) => ({ label: c.label, color: c.color }))
      : [...plot.surfaces.map((s) => ({ label: s.label, color: s.color })),
         ...(plot.domain ? [{ label: `Miền: ${plot.domain}`, color: BHT.muted }] : [])]
    : [];
  return (
    <div style={{ flex: 1, minHeight: 0, display: "flex", flexDirection: "column", opacity: enter, transform: `scale(${0.94 + 0.06 * enter})` }}>
      {legend.length > 0 && <Legend items={legend} fontSize={fontSize} />}
      <div style={{ flex: 1, minHeight: 0, display: "flex", justifyContent: "center" }}>
        {plot?.kind === "2d" && <Plane plot={plot} />}
        {plot?.kind === "3d" && <Space plot={plot} />}
        {!plot && figure.src && (
          <Img src={resolveAsset(figure.src)} style={{ maxWidth: "100%", maxHeight: "100%", objectFit: "contain", borderRadius: 18 }} />
        )}
      </div>
    </div>
  );
};
