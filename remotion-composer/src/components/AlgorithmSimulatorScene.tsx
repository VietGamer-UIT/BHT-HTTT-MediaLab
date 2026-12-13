import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BHT, BhtBoard } from "./BhtBoard";

export type AlgorithmSimulatorSceneProps = {
  algorithmMode: "paging" | "bankers" | "working_set";
  algorithmData: Record<string, any>;
  algorithmTitle?: string;
  algorithmFilter?: string[];
  caption?: string;
};

const fmt = (value: unknown): string =>
  Array.isArray(value) ? value.map((item) => item === null ? "—" : String(item)).join(" · ")
    : typeof value === "object" && value !== null ? JSON.stringify(value)
    : String(value ?? "—");

const Cell: React.FC<{ w: number; h: number; style?: React.CSSProperties; children?: React.ReactNode }> = ({ w, h, style, children }) => (
  <div style={{ width: w, height: h, display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, ...style }}>{children}</div>
);

/** Frame table filled column by column from the Python trace; this component does not recompute anything. */
const PagingTables: React.FC<{ data: Record<string, any>; names: string[]; active: number }> = ({ data, names, active }) => {
  const { width, height } = useVideoConfig();
  const refs: unknown[] = data?.inputs?.reference_string ?? [];
  const frames: number = data?.inputs?.frame_count ?? 1;
  const algorithms = data?.results?.algorithms ?? {};
  const cols = refs.length + 1;
  const cw = Math.min(110, (width * 0.88) / cols);
  const rows = names.length * (frames + 2);
  const ch = Math.min(78, (height * 0.62) / rows - 2);
  const font = Math.max(16, Math.min(cw, ch) * 0.48);
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: ch * 0.35, alignItems: "center" }}>
      {names.map((name) => {
        const steps = algorithms[name]?.steps ?? [];
        const done = steps[Math.min(active, steps.length - 1)];
        return (
          <div key={name} style={{ display: "flex", flexDirection: "column" }}>
            <div style={{ display: "flex" }}>
              <Cell w={cw} h={ch} style={{ color: BHT.accent, fontSize: font * 0.9, justifyContent: "flex-start" }}>{name}</Cell>
              {refs.map((page, c) => (
                <Cell key={c} w={cw} h={ch} style={{
                  fontSize: font, color: c === active ? BHT.bg : c < active ? BHT.text : BHT.muted,
                  background: c === active ? BHT.accent : "transparent", borderRadius: 10,
                }}>{String(page)}</Cell>
              ))}
            </div>
            {Array.from({ length: frames }, (_, r) => (
              <div key={r} style={{ display: "flex" }}>
                <Cell w={cw} h={ch} style={{ color: BHT.muted, fontSize: font * 0.7, justifyContent: "flex-start" }}>F{r + 1}</Cell>
                {refs.map((_, c) => {
                  const step = steps[c];
                  const value = c <= active ? step?.frames?.[r] : undefined;
                  const changed = c <= active && !step?.hit && step?.frames?.[r] === step?.page && (c === 0 || steps[c - 1]?.frames?.[r] !== step?.page);
                  return (
                    <Cell key={c} w={cw} h={ch} style={{
                      fontSize: font, border: `1px solid ${BHT.line}`,
                      background: changed ? (c === active ? BHT.primary : "rgba(76,194,255,0.18)") : c === active ? "rgba(255,184,77,0.10)" : BHT.surface,
                      color: changed && c === active ? BHT.bg : BHT.text,
                    }}>{value === null || value === undefined ? "" : String(value)}</Cell>
                  );
                })}
              </div>
            ))}
            <div style={{ display: "flex" }}>
              <Cell w={cw} h={ch} style={{ color: BHT.muted, fontSize: font * 0.7, justifyContent: "flex-start" }}>Lỗi</Cell>
              {refs.map((_, c) => {
                const step = steps[c];
                return (
                  <Cell key={c} w={cw} h={ch} style={{ fontSize: font * 0.85, color: step?.hit ? BHT.good : BHT.bad }}>
                    {c <= active ? (step?.hit ? "✓" : "F") : ""}
                  </Cell>
                );
              })}
              <Cell w={cw * 2.6} h={ch} style={{ fontSize: font * 0.85, color: BHT.accent, justifyContent: "flex-start", paddingLeft: 12 }}>
                {done?.faults_so_far ?? 0} lỗi trang{done?.evicted !== null && done?.evicted !== undefined ? ` · thay ${done.evicted}` : ""}
              </Cell>
            </div>
          </div>
        );
      })}
    </div>
  );
};

/** Window slides to the last Δ references, duplicates fade, then the set and (optionally) D vs m. */
const WorkingSet: React.FC<{ data: Record<string, any>; progress: number }> = ({ data, progress }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const unit = Math.min(width, height) / 1080;
  const refs: unknown[] = data?.inputs?.reference_string ?? [];
  const delta: number = data?.inputs?.delta ?? 1;
  const r = data?.results ?? {};
  const demand = r.process_wss as Record<string, number> | undefined;
  const chip = Math.min(130, (width * 0.8) / Math.max(1, refs.length));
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
    <div style={{ display: "flex", gap: 24 * unit, alignItems: "center", justifyContent: "center", fontSize: 46 * unit, fontWeight: 800 }}>
      <span>WS = {"{"} {(r.working_set ?? []).join(", ")} {"}"}</span>
      <span style={{ color: BHT.accent }}>WSS = {r.wss}</span>
    </div>
  );
  if (demand) {
    const names = Object.keys(demand);
    const total: number = r.total_demand ?? 0;
    const m: number = r.total_frames ?? total;
    const scale = (width * 0.7) / Math.max(total, m, 1);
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
  algorithmMode, algorithmData, algorithmTitle, algorithmFilter, caption,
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
    const n = algorithmData?.inputs?.reference_string?.length ?? 1;
    const active = Math.min(n - 1, Math.floor(Math.min(1, progress / 0.85) * n));
    return (
      <BhtBoard kicker={`BHT HTTT · ${algorithmData?.inputs?.frame_count ?? ""} KHUNG TRANG`} title={algorithmTitle || names.join(" · ")}>
        <PagingTables data={algorithmData} names={names} active={active} />
      </BhtBoard>
    );
  }
  if (algorithmMode === "working_set") {
    return (
      <BhtBoard kicker="BHT HTTT · WORKING SET" title={caption || algorithmTitle}>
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
    <BhtBoard kicker="BHT HTTT · BANKER" title={algorithmTitle || "Banker's Algorithm"}>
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
