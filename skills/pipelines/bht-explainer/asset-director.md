# Asset Director — BHT Explainer

## Local-first asset policy
Default to USD 0 and local assets. Do not call paid image/video/TTS generation, stock or cloud music providers. Do not create a fake teacher/avatar.

## Build assets in this order
1. Native text and typography.
2. SVG charts, diagrams, equations and simple illustrations from structured input.
3. Supplied screenshots/images with recorded source and permission.
4. Local screen capture or user-provided video.
5. Local Piper narration only when requested and available; otherwise use supplied audio or request a recording.

## BHT branding
Read `assets/branding/ban-hoc-tap-httt/brand.yaml`. Use the official `logo.png`, `intro.mp4` and configured outro asset. Never redraw the logo, crop it, recolor it or substitute a generated mark. The compose layer applies the official intro/outro/watermark; do not duplicate these in scene assets.

## Accuracy and provenance
- Chart series, formulas and labels must match the approved lesson data exactly.
- Store each asset's path, type, purpose, source, license/permission and scene_id in the asset manifest.
- Do not generate text inside AI images; render all titles and Vietnamese labels as real text.
- If a required visual has no source/data, flag it instead of fabricating it.

## Asset QA
Verify file existence, aspect ratio, font availability, Vietnamese diacritics, chart labels, contrast and safe-area overlap. Present an asset contact sheet for human approval.
