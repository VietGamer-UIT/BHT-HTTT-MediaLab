# Compose Director — BHT Explainer

## Runtime contract — mandatory

The approved proposal is the source of truth. This BHT adapter release supports
Remotion only; it does not generate a compatible HyperFrames workspace or an
FFmpeg-only explainer.

Before rendering:
1. Read `proposal_packet.production_plan.render_runtime`.
2. Confirm `edit_decisions.render_runtime` is exactly the same value.
3. Confirm Remotion is available through `video_compose.get_info()`.
4. Pass the approved value explicitly to
   `build_render_inputs(..., render_runtime=...)`; preserve it in the
   VideoCompose payload.
5. If the value is missing, differs, unsupported or unavailable, stop. Never
   infer a renderer or silently substitute another one.

The proposal stage must disclose HyperFrames as unsupported by this BHT adapter
release even when the generic runtime is installed. This pipeline-specific
`render_runtime_selection` restriction is not a default for other pipelines.

## Required composition behavior
- Use the approved BHT Educational Motion playbook and brand profile.
- Apply official intro/outro and center-top logo exactly once.
- Render 1080×1920, 1920×1080 or 1080×1080 at 30 fps as approved.
- Include Vietnamese subtitles and narration. Until a dedicated BGM mixer
  exists, use supplied/pre-mixed local narration only.
- Render charts, labels and formulas from structured data and real text.

## Before render
Validate local assets, paths, fonts, cue coverage, audio duration, subtitle
timing, chart data and mobile safe areas. Remotion composition checks must pass
before final render. Do not change renderer to bypass failed validation.

## After render
Probe duration, dimensions, streams, codec and size with ffprobe. Sample the
opening, middle, dense scenes, transitions and ending. Check Vietnamese
diacritics, chart values, subtitle alignment, branding, black frames, audio,
overflow and duplicate brand layers. Record findings in render_report and
final_review. A successful exit code is not human approval.
