import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

export type NetworkDelaySceneProps = {
  totalDelayMs: number;
  transmissionDelayMs: number;
  propagationDelayMs: number;
  bitrateMbps: number;
  distanceKm: number;
  propagationSpeedMps: number;
  packetLengthBits: number;
  packetLengthBytes: number;
  packetLengthKb: number;
};

const fmt = (value: number) =>
  Number.isInteger(value)
    ? value.toLocaleString("en-US")
    : value.toLocaleString("en-US", { maximumFractionDigits: 4 });

/** BHT two-router motion visual. Motion is pedagogical, not a millisecond clock. */
export const NetworkDelayScene: React.FC<NetworkDelaySceneProps> = (props) => {
  const frame = useCurrentFrame();
  const { durationInFrames, width, height } = useVideoConfig();
  const endFrame = Math.max(1, durationInFrames - 1);
  const split = Math.max(1, Math.round(endFrame * 0.48));
  const tx = interpolate(frame, [0, split], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const prop = interpolate(frame, [split, endFrame], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const transmitting = frame < split;
  const packetProgress = transmitting ? tx * 0.5 : 0.5 + prop * 0.5;
  const packetLeft = 18 + packetProgress * 64;
  const unit = Math.min(width, height) / 1080;
  const vertical = height > width;
  const title = Math.max(24, Math.round(42 * unit));
  const body = Math.max(16, Math.round(24 * unit));
  const small = Math.max(13, Math.round(17 * unit));
  const valid = Object.values(props).every(Number.isFinite) &&
    props.totalDelayMs > 0 && props.transmissionDelayMs > 0 &&
    props.propagationDelayMs > 0 && props.packetLengthBits > 0;

  if (!valid) {
    return (
      <AbsoluteFill style={{ background: "#FBF8F2", color: "#142033", alignItems: "center", justifyContent: "center" }}>
        <div style={{ fontSize: title, fontWeight: 700 }}>Network Delay data không hợp lệ</div>
      </AbsoluteFill>
    );
  }

  const card: React.CSSProperties = {
    flex: 1,
    minWidth: 0,
    padding: Math.round(22 * unit),
    borderRadius: Math.round(20 * unit),
    background: "#FFFFFF",
    border: "2px solid #D9E8F2",
    boxShadow: "0 8px 28px rgba(11,27,51,0.08)",
  };

  return (
    <AbsoluteFill style={{ background: "#FBF8F2", color: "#142033", fontFamily: "Segoe UI, Be Vietnam Pro, Noto Sans, sans-serif" }}>
      <div style={{
        position: "absolute", inset: 0,
        padding: vertical ? "14% 8% 23%" : "10% 8% 17%",
        display: "flex", flexDirection: "column", justifyContent: "space-around",
        gap: Math.round(22 * unit),
        transform: vertical ? undefined : "scale(0.82)",
        transformOrigin: "top center",
      }}>
        <div>
          <div style={{ display: "inline-block", color: "#0B1B33", background: "#E8F7FF", border: "2px solid #4CC2FF", borderRadius: 999, padding: "8px 16px", fontSize: small, fontWeight: 700 }}>
            MẠNG MÁY TÍNH · WORKED EXAMPLE
          </div>
          <div style={{ marginTop: Math.round(18 * unit), fontSize: title, lineHeight: 1.12, fontWeight: 800, color: "#0B1B33" }}>
            Transmission vs Propagation Delay
          </div>
          <div style={{ marginTop: 10, fontSize: body, color: "#536174" }}>
            Tổng độ trễ: {fmt(props.totalDelayMs)} ms
          </div>
        </div>

        <div style={{ position: "relative", width: "100%", height: vertical ? "31%" : "38%", minHeight: Math.round(260 * unit), borderRadius: Math.round(24 * unit), background: "#FFFFFF", border: "2px solid #E4EAF0", overflow: "hidden" }}>
          <div style={{ position: "absolute", left: "18%", right: "18%", top: "49%", height: Math.max(7, Math.round(10 * unit)), background: "#DCE7EF", borderRadius: 999 }} />
          <div style={{ position: "absolute", left: "18%", width: `${Math.max(0, packetProgress * 64)}%`, top: "49%", height: Math.max(7, Math.round(10 * unit)), background: "#4CC2FF", borderRadius: 999 }} />
          <div style={{ position: "absolute", left: "4%", top: "30%", width: "18%", minWidth: 78, height: "38%", borderRadius: 18, background: "#0B1B33", color: "#FFFFFF", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 7, border: "3px solid #4CC2FF" }}>
            <div style={{ fontSize: Math.round(26 * unit), fontWeight: 800 }}>A</div>
            <div style={{ fontSize: small, fontWeight: 700 }}>Router</div>
          </div>
          <div style={{ position: "absolute", right: "4%", top: "30%", width: "18%", minWidth: 78, height: "38%", borderRadius: 18, background: "#0B1B33", color: "#FFFFFF", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 7, border: `3px solid ${transmitting ? "#D9E8F2" : "#FFB84D"}` }}>
            <div style={{ fontSize: Math.round(26 * unit), fontWeight: 800 }}>B</div>
            <div style={{ fontSize: small, fontWeight: 700 }}>Router</div>
          </div>
          <div style={{ position: "absolute", left: `${packetLeft}%`, top: "49%", transform: "translate(-50%, -50%)", width: Math.round(30 * unit), height: Math.round(30 * unit), borderRadius: 7, background: "#FFB84D", border: "4px solid #0B1B33", boxShadow: "0 0 0 8px rgba(255,184,77,0.20)" }} />
          <div style={{ position: "absolute", left: "25%", right: "25%", top: "12%", textAlign: "center", fontSize: body, color: transmitting ? "#0B1B33" : "#536174", fontWeight: 800 }}>
            {transmitting ? `TRANSMISSION DELAY · ${fmt(props.transmissionDelayMs)} ms` : `PROPAGATION DELAY · ${fmt(props.propagationDelayMs)} ms`}
          </div>
          <div style={{ position: "absolute", left: "25%", right: "25%", bottom: "10%", textAlign: "center", fontSize: small, color: "#536174" }}>
            {transmitting ? "Đưa toàn bộ bit của packet lên đường truyền" : "Tín hiệu truyền qua khoảng cách giữa hai router"}
          </div>
        </div>

        <div style={{ display: "flex", gap: Math.round(16 * unit) }}>
          <div style={card}>
            <div style={{ fontSize: small, color: "#536174", fontWeight: 700 }}>TRANSMISSION DELAY</div>
            <div style={{ marginTop: 8, fontSize: Math.max(24, Math.round(38 * unit)), color: "#0B1B33", fontWeight: 800 }}>{fmt(props.transmissionDelayMs)} ms</div>
            <div style={{ marginTop: 8, fontSize: small, color: "#536174" }}>L / R — phụ thuộc kích thước packet và bitrate.</div>
          </div>
          <div style={card}>
            <div style={{ fontSize: small, color: "#536174", fontWeight: 700 }}>PROPAGATION DELAY</div>
            <div style={{ marginTop: 8, fontSize: Math.max(24, Math.round(38 * unit)), color: "#0B1B33", fontWeight: 800 }}>{fmt(props.propagationDelayMs)} ms</div>
            <div style={{ marginTop: 8, fontSize: small, color: "#536174" }}>d / s — phụ thuộc khoảng cách và tốc độ lan truyền.</div>
          </div>
        </div>

        <div style={{ borderRadius: Math.round(20 * unit), background: "#0B1B33", color: "#FFFFFF", padding: Math.round(22 * unit), textAlign: "center" }}>
          <div style={{ fontSize: small, color: "#9DB2CE", fontWeight: 700 }}>PACKET LENGTH · R × TRANSMISSION DELAY</div>
          <div style={{ marginTop: 8, fontSize: Math.max(27, Math.round(44 * unit)), color: "#FFB84D", fontWeight: 800 }}>{fmt(props.packetLengthBits)} bit</div>
          <div style={{ fontSize: body, color: "#FFFFFF", marginTop: 6 }}>{fmt(props.packetLengthBytes)} byte = {fmt(props.packetLengthKb)} kB</div>
          <div style={{ fontSize: small, color: "#9DB2CE", marginTop: 8 }}>R = {fmt(props.bitrateMbps)} Mbps · d = {fmt(props.distanceKm)} km · s = {fmt(props.propagationSpeedMps)} m/s</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
