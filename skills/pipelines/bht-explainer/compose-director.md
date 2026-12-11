# Compose Director — BHT Explainer

## Runtime contract — mandatory

The renderer is selected at the proposal stage and is carried in the approved
`proposal_packet.production_plan.render_runtime`. Compose MUST route using
`edit_decisions.render_runtime`; do not infer, default, or silently replace it.

Before rendering:
1. Confirm `edit_decisions.render_runtime` matches the approved proposal.
2. Confirm the selected runtime is actually available using
   `video_compose.get_info()["render_engines"]`.
3. Use only the matching runtime path:
   - `remotion`: Remotion scene components and registered BHT Explainer compositions.
   - `hyperframes`: HyperFrames HTML/CSS/GSAP composition.
   - `ffmpeg`: explicit simple trim/concat only; it is not a substitute for
     the motion-graphics composition required by a lesson.
4. If the selected runtime is unavailable or fails, stop and report the blocker.
   Never silently fall back to Remotion, HyperFrames, FFmpeg, a paid service, or
   a cloud renderer.

The proposal director must **Present both** Remotion and HyperFrames with a
brief-specific benefit, tradeoff and recommendation when both are available.
When only one is available, state that fact and record the unavailable runtime
as unavailable in the decision log. The chosen value must be exactly one of
`remotion`, `hyperframes` or `ffmpeg`.

## Required composition behavior
- Use the approved `bht-educational-motion` playbook and BHT brand profile.
- Apply official intro/outro and center-top logo once through the brand composition layer.
- Render 1080×1920, 1920×1080 or 1080×1080 at 30 fps as approved.
- Include Vietnamese subtitles and narration audio. A separate BGM track is not mixed by the lesson adapter yet; use only a pre-mixed, approved local narration file until a dedicated audio-mix stage exists.
- Render charts, labels and formulas from structured data and true text, not rasterized generated text.

## Before render
Validate all local assets, paths, font availability, cue coverage, audio duration,
subtitle timing, chart data and mobile safe areas. HyperFrames lint/validate or
Remotion composition checks must pass before final render. Do not run a different
renderer to get around a failed validation.

## After render
- Probe with ffprobe: duration, resolution, video/audio streams, codec and file size.
- Sample opening, middle, dense-data scenes, transitions and ending.
- Check Vietnamese diacritics, chart values, subtitle alignment, logo placement and intro/outro behavior.
- Verify no black/blank frame, missing audio, overflow, clipped sentence or duplicated brand layer.
- Record every check and issue in render_report/final_review.

A successful renderer exit code is not a quality approval. Human review remains mandatory.
