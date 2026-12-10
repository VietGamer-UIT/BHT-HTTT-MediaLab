// Brand intro, outro and watermark, shared by every video.
// Rendered by lib/branding.py from a brand.yaml profile; not a project scene.
import React from "react";
import {
  AbsoluteFill,
  Composition,
  Easing,
  Img,
  interpolate,
  registerRoot,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

type Props = {
  kind: "intro" | "outro" | "watermark";
  width: number;
  height: number;
  seconds: number;
  logo: string | null;
  name: string;
  department: string;
  line: string;
  colors: Record<"background" | "surface" | "primary" | "accent" | "text" | "muted", string>;
  font: string;
};

const ease = { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) } as const;

const Watermark: React.FC<Props> = ({ logo, name, colors, font, width }) => (
  <AbsoluteFill style={{ alignItems: "flex-end" }}>
    {logo ? (
      <Img src={logo} style={{ maxWidth: "100%", maxHeight: "60%" }} />
    ) : (
      <div
        style={{
          fontFamily: font,
          fontWeight: 700,
          fontSize: width * 0.145,
          color: colors.text,
          whiteSpace: "nowrap",
          borderBottom: `${width * 0.016}px solid ${colors.accent}`,
          paddingBottom: width * 0.02,
        }}
      >
        {name}
      </div>
    )}
  </AbsoluteFill>
);

const BrandCard: React.FC<Props> = (props) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  if (props.kind === "watermark") return <Watermark {...props} />;

  const { colors, width, height, logo } = props;
  const unit = Math.min(width, height);
  const t = frame / fps;
  const end = durationInFrames / fps;
  // The intro clears to the plain background so the video can start from it.
  const exit = props.kind === "intro" ? interpolate(t, [end - 0.3, end - 0.03], [1, 0], ease) : 1;
  const rise = (delay: number): React.CSSProperties => ({
    opacity: interpolate(t, [delay, delay + 0.35], [0, 1], ease),
    transform: `translateY(${interpolate(t, [delay, delay + 0.45], [unit * 0.035, 0], ease)}px)`,
  });

  return (
    <AbsoluteFill style={{ background: colors.background }}>
      <AbsoluteFill
        style={{ alignItems: "center", justifyContent: "center", textAlign: "center", fontFamily: props.font, opacity: exit }}
      >
        {logo && (
          <Img src={logo} style={{ height: unit * 0.36, maxWidth: "70%", marginBottom: unit * 0.06, ...rise(0) }} />
        )}
        <div style={{ fontSize: unit * 0.125, fontWeight: 800, color: colors.text, lineHeight: 1.15, ...rise(0.05) }}>
          {props.name}
        </div>
        <div
          style={{
            width: interpolate(t, [0.25, 0.8], [0, unit * 0.5], ease),
            height: unit * 0.008,
            background: colors.accent,
            margin: `${unit * 0.035}px 0`,
          }}
        />
        <div style={{ fontSize: unit * 0.054, fontWeight: 600, color: colors.primary, ...rise(0.4) }}>{props.department}</div>
        <div style={{ fontSize: unit * 0.042, color: colors.muted, marginTop: unit * 0.05, ...rise(0.65) }}>{props.line}</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

registerRoot(() => (
  <Composition
    id="BrandCard"
    component={BrandCard}
    durationInFrames={75}
    fps={30}
    width={1080}
    height={1920}
    defaultProps={{
      kind: "intro",
      width: 1080,
      height: 1920,
      seconds: 2.5,
      logo: null,
      name: "",
      department: "",
      line: "",
      colors: { background: "#000", surface: "#111", primary: "#fff", accent: "#fff", text: "#fff", muted: "#aaa" },
      font: "sans-serif",
    } as Props}
    calculateMetadata={({ props }) => ({
      width: props.width,
      height: props.height,
      durationInFrames: Math.round(props.seconds * 30),
    })}
  />
));
