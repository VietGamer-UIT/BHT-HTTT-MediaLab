import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

export type AlgorithmSimulatorSceneProps = {
  algorithmMode: "paging" | "bankers";
  algorithmData: Record<string, any>;
  algorithmTitle?: string;
};

const fmt = (value: unknown): string =>
  Array.isArray(value) ? value.map((item) => item === null ? "—" : String(item)).join(" · ")
    : typeof value === "object" && value !== null ? JSON.stringify(value)
    : String(value ?? "—");

/** Visualizes deterministic Python output; this component does not reimplement algorithms. */
export const AlgorithmSimulatorScene: React.FC<AlgorithmSimulatorSceneProps> = ({
  algorithmMode, algorithmData, algorithmTitle,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames, width, height } = useVideoConfig();
  const vertical = height > width;
  const progress = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [0, 1], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp",
  });
  const algorithms = algorithmData?.results?.algorithms ?? {};
  const names = Object.keys(algorithms);
  const longest = Math.max(1, ...names.map((name) => algorithms[name]?.steps?.length ?? 0));
  const activeStep = Math.min(longest - 1, Math.floor(progress * longest));
  const safe = algorithmData?.results?.safety;
  const safetySteps = safe?.steps ?? [];
  const visibleSafetySteps = safetySteps.slice(
    0, Math.min(safetySteps.length, Math.floor(progress * Math.max(1, safetySteps.length)) + 1),
  );
  const title = algorithmTitle || (algorithmMode === "paging" ? "FIFO · OPT · LRU" : "Banker's Algorithm");
  const fontScale = Math.min(width, height) / 1080;

  const card: React.CSSProperties = {
    background: "#FFFFFF", border: "2px solid #D9E8F2", borderRadius: 18,
    padding: Math.max(12, 20 * fontScale), minWidth: 0, flex: 1,
  };
  const text: React.CSSProperties = {
    fontSize: Math.max(13, 20 * fontScale), lineHeight: 1.35,
  };
  const heading: React.CSSProperties = {
    fontSize: Math.max(24, 38 * fontScale), fontWeight: 800,
  };

  return (
    <AbsoluteFill style={{ background: "#FBF8F2", color: "#142033", fontFamily: "Segoe UI, Arial, sans-serif" }}>
      <div style={{
        position: "absolute", inset: 0, padding: vertical ? "12% 7% 20%" : "8% 7% 13%",
        display: "flex", flexDirection: "column", justifyContent: "space-around", gap: 18 * fontScale,
        transform: vertical ? undefined : "scale(0.82)",
        transformOrigin: "top center",
      }}>
        <div>
          <div style={{ fontSize: Math.max(13, 17 * fontScale), fontWeight: 700, color: "#0B1B33" }}>
            BHT HTTT · MÔ PHỎNG THUẬT TOÁN
          </div>
          <div style={{ ...heading, marginTop: 12 }}>{title}</div>
          <div style={{ ...text, color: "#536174", marginTop: 8 }}>
            {algorithmMode === "paging"
              ? "Chuỗi tham chiếu: " + fmt(algorithmData?.inputs?.reference_string) + " · Frames: " + fmt(algorithmData?.inputs?.frame_count)
              : "Available: " + fmt(algorithmData?.inputs?.available) + " · Need = Maximum − Allocation"}
          </div>
        </div>

        {algorithmMode === "paging" ? (
          <div style={{ display: "flex", flexDirection: vertical ? "column" : "row", gap: 12 }}>
            {names.map((name) => {
              const result = algorithms[name];
              const step = result?.steps?.[activeStep] ?? result?.steps?.[0];
              return (
                <div key={name} style={card}>
                  <div style={{ fontSize: Math.max(19, 28 * fontScale), fontWeight: 800 }}>{name}</div>
                  <div style={{ ...text, marginTop: 8 }}>
                    <b>Trang {fmt(step?.page)}</b> · {step?.hit ? "HIT" : "PAGE FAULT"}
                  </div>
                  <div style={{ display: "flex", gap: 7, marginTop: 14, flexWrap: "wrap" }}>
                    {(step?.frames ?? []).map((page: unknown, index: number) => (
                      <div key={index} style={{
                        border: "2px solid #4CC2FF", borderRadius: 10, padding: "9px 12px",
                        background: page === null ? "#F2F5F8" : "#E8F7FF",
                        fontWeight: 800, fontSize: Math.max(17, 23 * fontScale),
                      }}>{fmt(page)}</div>
                    ))}
                  </div>
                  <div style={{ ...text, marginTop: 12 }}>
                    Page faults: <b>{step?.faults_so_far ?? result?.page_faults}</b> · Hits: <b>{step?.hits_so_far ?? result?.hits}</b>
                    {step?.evicted !== null && step?.evicted !== undefined ? <span> · Evicted: <b>{fmt(step.evicted)}</b></span> : null}
                  </div>
                  <div style={{ height: 8, background: "#E7EDF2", borderRadius: 8, marginTop: 8, overflow: "hidden" }}>
                    <div style={{
                      width: Math.min(100, (result?.page_faults / Math.max(1, algorithmData?.inputs?.reference_string?.length)) * 100) + "%",
                      height: "100%", background: "#0B1B33",
                    }} />
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div style={card}>
              <div style={{ ...text, fontWeight: 800 }}>Need Matrix</div>
              {(algorithmData?.results?.need_matrix ?? []).map((row: number[], index: number) => (
                <div key={index} style={{ ...text, marginTop: 6 }}>P{index}: {fmt(row)}</div>
              ))}
            </div>
            <div style={card}>
              <div style={{ ...text, fontWeight: 800, color: safe?.safe ? "#16856A" : "#D85C72" }}>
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
        )}

        <div style={{ ...text, color: "#536174", textAlign: "right" }}>
          {algorithmMode === "paging"
            ? "Bước " + (activeStep + 1) + " / " + longest + " · Mô phỏng theo chuỗi tham chiếu đầu vào"
            : "Kết quả được tính bởi deterministic Python engine"}
        </div>
      </div>
    </AbsoluteFill>
  );
};
