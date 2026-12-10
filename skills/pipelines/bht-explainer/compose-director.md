# Compose Director — BHT Explainer

## Runtime choice
Use an installed local runtime that can be validated: HyperFrames, Remotion or the repository's deterministic FFmpeg/SVG path. Do not silently install a large runtime or switch to a paid/cloud renderer. If no supported local runtime is available, stop and report the exact blocker.

## Required composition behavior
- Use the approved `bht-educational-motion` playbook and BHT brand profile.
- Apply official intro/outro and center-top logo once through the brand composition layer.
- Render 1080×1920, 1920×1080 or 1080×1080 at 30 fps as approved.
- Include Vietnamese subtitles and narration audio. A separate BGM track is not mixed by the lesson adapter yet; use only a pre-mixed, approved local narration file until a dedicated audio-mix stage exists.
- Render charts, labels and formulas from structured data and true text, not rasterized generated text.

## Before render
Validate all local assets, paths, font availability, cue coverage, audio duration, subtitle timing, chart data and mobile safe areas. HyperFrames lint/validate or equivalent composition checks must pass before final render.

## After render
- Probe with ffprobe: duration, resolution, video/audio streams, codec and file size.
- Sample opening, middle, dense-data scenes, transitions and ending.
- Check Vietnamese diacritics, chart values, subtitle alignment, logo placement and intro/outro behavior.
- Verify no black/blank frame, missing audio, overflow, clipped sentence or duplicated brand layer.
- Record every check and issue in render_report/final_review.

A successful FFmpeg/Remotion exit code is not a quality approval. Human review remains mandatory.
