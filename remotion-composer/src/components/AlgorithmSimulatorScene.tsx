import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BHT, BhtBoard, useBhtLayout } from "./BhtBoard";

export type AlgorithmSimulatorSceneProps = {
  algorithmMode: "paging" | "bankers" | "working_set";
  algorithmData: Record<string, any>;
  algorithmTitle?: string;
  algorithmFilter?: string[];
  caption?: string;
  kicker?: string;
};

const fmt = (value: unknown): string =>
  Array.isArray(value) ? value.map((item) => item === null ? "—" : String(item)).join(" · ")
    : typeof value === "object" && value !== null ? JSON.stringify(value)
    : String(value ?? "—");

const Cell: React.FC<{ w: number; h: number; style?: React.CSSProperties; children?: React.ReactNode }> = ({ w, h, style, children }) => (
  <div style={{ width: w, height: h, display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, ...style }}>{children}</div>
);

/**
 * One algorithm at a time, big enough to read on a phone. Columns slide when the string is
 * longer than the screen, so the first columns are never cut off. Data comes from the Python
 * trace; nothing is recomputed here.
 */
const PagingTables: React.FC<{ data: Record<string, any>; names: string[]; progress: number }> = ({ data, names, progress }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useBhtLayout();
  const refs: unknown[] = data?.inputs?.reference_string ?? [];
  const frames: number = data?.inputs?.frame_count ?? 1;
  const algorithms = data?.results?.algorithms ?? {};
  const n = Math.max(1, refs.length);
  const share = 1 / Math.max(1, names.length);
  const which = Math.min(names.length - 1, Math.floor(progress / share));
  const local = (progress - which * share) / share;
  const active = Math.min(n - 1, Math.floor(Math.min(1, local / 0.8) * n));
  const name = names[which];
  const steps = algorithms[name]?.steps ?? [];
  const done = steps[Math.min(active, steps.length - 1)];

  const aw = L.width - L.left - L.right;
  const ah = (L.bottom - L.top) * (L.vertical ? 0.78 : 0.72);
  const minCol = 64 * L.unit;
  const fitAll = aw / (n + 1.2) >= minCol;
  const visible = fitAll ? n : Math.max(4, Math.floor(aw / minCol - 1.2));
  const cw = Math.min(110 * L.unit, aw / (visible + 1.2));
  const ch = Math.min(84 * L.unit, ah / (frames + 3.4));
  const font = Math.min(cw, ch) * 0.5;
  const startTarget = fitAll ? 0 : Math.min(Math.max(0, active - visible + 3), n - visible);
  const start = startTarget;
  const cols = Array.from({ length: visible }, (_, i) => start + i);
  const swap = spring({ frame: frame - Math.round(which * share * 0), fps, config: { damping: 18 } });

  const cell = (key: React.Key, style: React.CSSProperties, content: React.ReactNode) => (
    <div key={key} style={{ width: cw, height: ch, flex: "none", display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: font, ...style }}>{content}</div>
  );
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 18 * L.unit, opacity: swap }}>
      <div style={{ display: "flex", gap: 14 * L.unit }}>
        {names.map((other, i) => {
          const finished = i < which || (i === which && active === n - 1);
          const last = algorithms[other]?.steps?.[n - 1];
          return (
            <div key={other} style={{
              padding: `${8 * L.unit}px ${18 * L.unit}px`, borderRadius: 999, fontWeight: 800, fontSize: 28 * L.unit,
              background: i === which ? BHT.accent : BHT.surface, color: i === which ? BHT.bg : BHT.text,
              border: `2px solid ${i === which ? BHT.accent : BHT.line}`,
            }}>{other}{finished && last ? ` · ${last.faults_so_far} lỗi` : ""}</div>
          );
        })}
      </div>
      <div style={{ display: "flex", flexDirection: "column" }}>
        <div style={{ display: "flex" }}>
          {cell("h", { width: cw * 1.2, color: BHT.muted, fontSize: font * 0.62, justifyContent: "flex-start" }, "Trang")}
          {cols.map((c) => cell(c, {
            color: c === active ? BHT.bg : c < active ? BHT.text : BHT.muted,
            background: c === active ? BHT.accent : "transparent", borderRadius: 12,
            boxShadow: c === active ? "0 0 24px rgba(255,184,77,0.55)" : "none",
          }, String(refs[c])))}
        </div>
        {Array.from({ length: frames }, (_, r) => (
          <div key={r} style={{ display: "flex" }}>
            {cell("l", { width: cw * 1.2, color: BHT.muted, fontSize: font * 0.62, justifyContent: "flex-start" }, `F${r + 1}`)}
            {cols.map((c) => {
              const step = steps[c];
              const value = c <= active ? step?.frames?.[r] : undefined;
              const changed = c <= active && !step?.hit && step?.frames?.[r] === step?.page && (c === 0 || steps[c - 1]?.frames?.[r] !== step?.page);
              const pop = c === active && changed ? 1 + 0.12 * Math.max(0, Math.sin(frame / 3)) : 1;
              return cell(c, {
                border: `1px solid ${BHT.line}`, transform: `scale(${pop})`,
                background: changed ? (c === active ? BHT.primary : "rgba(76,194,255,0.18)") : c === active ? "rgba(255,184,77,0.12)" : BHT.surface,
                color: changed && c === active ? BHT.bg : BHT.text,
              }, value === null || value === undefined ? "" : String(value));
            })}
          </div>
        ))}
        <div style={{ display: "flex" }}>
          {cell("l", { width: cw * 1.2, color: BHT.muted, fontSize: font * 0.62, justifyContent: "flex-start" }, "Lỗi")}
          {cols.map((c) => {
            const step = steps[c];
            return cell(c, { color: step?.hit ? BHT.good : BHT.bad, fontSize: font * 0.9 }, c <= active ? (step?.hit ? "✓" : "F") : "");
          })}
        </div>
      </div>
      <div style={{ fontSize: 34 * L.unit, fontWeight: 800, color: BHT.accent, textAlign: "center" }}>
        {name}: {done?.faults_so_far ?? 0} lỗi trang
        {done?.evicted !== null && done?.evicted !== undefined && <span style={{ color: BHT.bad }}> · thay trang {done.evicted}</span>}
        {done?.hit && <span style={{ color: BHT.good }}> · page hit</span>}
      </div>
      {!fitAll && (
        <div style={{ fontSize: 22 * L.unit, color: BHT.muted }}>Cột {start + 1}–{start + visible} / {n}</div>
      )}
    </div>
  );
};

/** Window slides to the last Δ references, duplicates fade, then the set and (optionally) D vs m. */
const WorkingSet: React.FC<{ data: Record<string, any>; progress: number }> = ({ data, progress }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const L = useBhtLayout();
  const unit = L.unit * (L.vertical ? 0.9 : 1);
  const width = L.width - L.left - L.right;
  const refs: unknown[] = data?.inputs?.reference_string ?? [];
  const delta: number = data?.inputs?.delta ?? 1;
  const r = data?.results ?? {};
  const demand = r.process_wss as Record<string, number> | undefined;
  const chip = Math.min(130 * L.unit, (width * 0.96) / Math.max(1, refs.length));
  const startPos = 0;
  const endPos = Math.max(0, refs.length - delta);
  const slide = interpolate(progress, [0.05, 0.3], [startPos, endPos], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const dedupe = progress > 0.4;
  const showSet = progress > (demand ? 0.25 : 0.55);
  const seen = new Set<string>();
  const firstInWindow = refs.map((page, i) => {
    if (i < endPos) return false;
    const key = String(page);
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
  const setPop = spring({ frame: frame - fps * 2, fps, config: { damping: 12 } });
  const wssRow = (
    <div style={{ display: "flex", flexWrap: "wrap", gap: 24 * unit, alignItems: "center", justifyContent: "center", fontSize: 46 * unit, fontWeight: 800 }}>
      <span>WS = {"{"} {(r.working_set ?? []).join(", ")} {"}"}</span>
      <span style={{ color: BHT.accent }}>WSS = {r.wss}</span>
    </div>
  );
  if (demand) {
    const names = Object.keys(demand);
    const total: number = r.total_demand ?? 0;
    const m: number = r.total_frames ?? total;
    const scale = (width * 0.85) / Math.max(total, m, 1);
    const colors = [BHT.primary, BHT.accent, BHT.good, "#B48CFF", BHT.bad];
    const grow = interpolate(progress, [0.1, 0.55], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    let acc = 0;
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: 36 * unit, alignItems: "center" }}>
        <div style={{ display: "flex", gap: 40 * unit, fontSize: 40 * unit, fontWeight: 800 }}>
          {names.map((n, i) => <span key={n} style={{ color: colors[i % colors.length] }}>{n}: {demand[n]}</span>)}
        </div>
        <div style={{ position: "relative", width: Math.max(total, m) * scale, height: 90 * unit }}>
          {names.map((n, i) => {
            const left = acc * scale; acc += demand[n];
            return <div key={n} style={{ position: "absolute", left, top: 0, height: "100%", width: demand[n] * scale * grow,
              background: colors[i % colors.length], opacity: 0.85, borderRight: `3px solid ${BHT.bg}` }} />;
          })}
          {r.total_frames !== undefined && (
            <div style={{ position: "absolute", left: m * scale, top: -30 * unit, bottom: -30 * unit, width: 5, background: BHT.text }}>
              <div style={{ position: "absolute", top: -44 * unit, left: -40 * unit, fontSize: 30 * unit, fontWeight: 800, whiteSpace: "nowrap" }}>m = {m}</div>
            </div>
          )}
        </div>
        <div style={{ fontSize: 50 * unit, fontWeight: 800, opacity: interpolate(progress, [0.55, 0.65], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }}>
          D = {names.map((n) => demand[n]).join(" + ")} = {total}
          {r.total_frames !== undefined && <span style={{ color: r.thrashing_risk ? BHT.bad : BHT.good }}> {r.thrashing_risk ? ">" : "≤"} m = {m}</span>}
        </div>
        {r.total_frames !== undefined && (
          <div style={{ fontSize: 34 * unit, color: r.thrashing_risk ? BHT.bad : BHT.good, opacity: progress > 0.7 ? 1 : 0 }}>
            {r.thrashing_risk ? `Thiếu ${r.frames_short} frame · nguy cơ Thrashing` : "Đủ frame cho mọi tiến trình"}
          </div>
        )}
      </div>
    );
  }
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 50 * unit, alignItems: "center" }}>
      <div style={{ position: "relative", display: "flex" }}>
        {refs.map((page, i) => {
          const inWindow = i >= Math.round(slide) && i < Math.round(slide) + delta;
          const faded = dedupe && i >= endPos && !firstInWindow[i];
          return (
            <div key={i} style={{ width: chip, height: chip, display: "flex", alignItems: "center", justifyContent: "center",
              fontSize: chip * 0.45, fontWeight: 800, color: inWindow ? BHT.text : BHT.muted,
              opacity: faded ? 0.3 : 1, textDecoration: faded ? "line-through" : "none" }}>{String(page)}</div>
          );
        })}
        <div style={{ position: "absolute", top: -8, height: chip + 16, left: slide * chip - 6, width: delta * chip + 12,
          border: `4px solid ${BHT.accent}`, borderRadius: 18, boxShadow: "0 0 30px rgba(255,184,77,0.35)" }}>
          <div style={{ position: "absolute", top: -48 * unit, left: 0, right: 0, textAlign: "center", color: BHT.accent, fontWeight: 800, fontSize: 32 * unit }}>Δ = {delta}</div>
        </div>
      </div>
      <div style={{ opacity: showSet ? setPop : 0, transform: `scale(${interpolate(setPop, [0, 1], [0.8, 1])})` }}>{wssRow}</div>
    </div>
  );
};

export const AlgorithmSimulatorScene: React.FC<AlgorithmSimulatorSceneProps> = ({
  algorithmMode, algorithmData, algorithmTitle, algorithmFilter, caption, kicker,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames, width, height } = useVideoConfig();
  const progress = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [0, 1], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp",
  });
  const fontScale = Math.min(width, height) / 1080;
  const text: React.CSSProperties = { fontSize: Math.max(16, 24 * fontScale), lineHeight: 1.35 };
  const card: React.CSSProperties = { background: BHT.surface, border: `2px solid ${BHT.line}`, borderRadius: 18, padding: 20 * fontScale };

  if (algorithmMode === "paging") {
    const all = Object.keys(algorithmData?.results?.algorithms ?? {});
    const names = algorithmFilter?.length ? algorithmFilter.filter((n) => all.includes(n)) : all;
    return (
      <BhtBoard kicker={kicker ?? `${algorithmData?.inputs?.frame_count ?? ""} khung trang`} title={algorithmTitle || names.join(" · ")}>
        <PagingTables data={algorithmData} names={names} progress={progress} />
      </BhtBoard>
    );
  }
  if (algorithmMode === "working_set") {
    return (
      <BhtBoard kicker={kicker ?? "Working Set"} title={caption || algorithmTitle}>
        <WorkingSet data={algorithmData} progress={progress} />
      </BhtBoard>
    );
  }
  const safe = algorithmData?.results?.safety;
  const safetySteps = safe?.steps ?? [];
  const visibleSafetySteps = safetySteps.slice(
    0, Math.min(safetySteps.length, Math.floor(progress * Math.max(1, safetySteps.length)) + 1),
  );
  return (
    <BhtBoard kicker={kicker ?? "Banker"} title={algorithmTitle || "Banker's Algorithm"}>
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div style={card}>
              <div style={{ ...text, fontWeight: 800 }}>Need Matrix</div>
              {(algorithmData?.results?.need_matrix ?? []).map((row: number[], index: number) => (
                <div key={index} style={{ ...text, marginTop: 6 }}>P{index}: {fmt(row)}</div>
              ))}
            </div>
            <div style={card}>
              <div style={{ ...text, fontWeight: 800, color: safe?.safe ? "#4ADE9B" : "#FF6B81" }}>
                {safe?.safe ? "SAFE STATE" : "UNSAFE STATE"}
              </div>
              <div style={{ ...text, marginTop: 8 }}>
                {safe?.safe ? "Safe sequence: " + fmt(safe?.safe_sequence) : "Processes chưa hoàn tất: " + fmt(safe?.unfinished_processes)}
              </div>
              {visibleSafetySteps.map((step: any, index: number) => (
                <div key={index} style={{ ...text, marginTop: 5 }}>
                  {step.process}: Work {fmt(step.work_before)} → {fmt(step.work_after)}
                </div>
              ))}
            </div>
            {algorithmData?.results?.request_result && (
              <div style={card}>
                <div style={{ ...text, fontWeight: 800 }}>Request {fmt(algorithmData.results.request_result.request)}</div>
                <div style={{ ...text, marginTop: 6 }}>{algorithmData.results.request_result.status}</div>
              </div>
            )}
          </div>
    </BhtBoard>
  );
};
