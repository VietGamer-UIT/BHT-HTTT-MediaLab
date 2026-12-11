# Proposal Director — BHT Explainer

## Purpose

Turn the approved research brief into a concrete production proposal before any
script or scene work begins. This stage locks the render runtime and composition
mode, records them in `proposal_packet`, and obtains human approval.

## Local runtime discovery — blocking

1. Call `video_compose.get_info()` and inspect the actual
   `render_engines` availability map. Never infer availability from package
   manifests, documentation or a previous session.
2. For an educational motion-graphics lesson, compare the available local
   runtimes:
   - **Remotion** — best fit for the existing React scene components, structured
     charts/cards, the registered BHT Explainer compositions and timed captions.
     Tradeoff: needs the local Node/Remotion project and can be heavier to set up.
   - **HyperFrames** — best fit for HTML/CSS/GSAP motion, kinetic typography and
     custom authored scenes. Tradeoff: the existing BHT scene-component stack is
     Remotion-first, so scene parity and authored assets must be checked.
   - **FFmpeg** — appropriate for explicit trim/concat-only work. Tradeoff: it is
     not a replacement for the scene composition and motion graphics promised by
     an educational explainer.
3. When both Remotion and HyperFrames are available, **Present both** with a
   lesson-specific benefit and tradeoff, then give a recommendation. Wait for the
   user's explicit choice before locking the runtime. Include FFmpeg only when the
   brief is genuinely simple enough for trim/concat.
4. When only one suitable runtime is available, state which runtime is missing
   and why the available runtime is being used. Do not install a large runtime
   or switch to a paid/cloud renderer to make the stage pass.
5. A missing suitable local runtime is a blocker. Report the exact preflight
   evidence and stop rather than silently substituting a renderer.

## Composition mode

Present the distinction as a separate proposal decision:
- **Templated**: compose registered BHT scenes and reusable chart/card components.
  Faster, more consistent and easier to validate.
- **Atelier**: author a bespoke composition for this lesson. More distinctive,
  but requires additional design and validation effort.

Recommend based on the lesson's delivery promise. Record the approved value;
do not silently promote a quick draft to atelier or substitute a template for
an approved bespoke direction.

## Required proposal output

Create a schema-valid `proposal_packet` with a `production_plan` that includes:

- `render_runtime`: exactly `remotion`, `hyperframes` or `ffmpeg`.
- `renderer_family`: one of `bht-explainer-vertical`,
  `bht-explainer-landscape`, or `bht-explainer-square`, matching the
  proposed output profile.
- `composition_mode`: the approved templated or atelier mode.
- `output_profile`: vertical 1080×1920, landscape 1920×1080 or square 1080×1080.
- `fps`: 30 unless a documented source or delivery constraint requires otherwise.
- The local narration/TTS choice, branding assets, subtitle language and known
  audio-mix limitations.

Add a `decision_log` entry with category `render_runtime_selection`. Record
the selected value, the available alternatives, which alternatives were
unavailable or rejected, and why. When both runtimes were available, the
record must include both Remotion and HyperFrames in `options_considered`.
The proposal packet must be shown to the user and approved before advancing.

## Hard constraints

- Default external spend is USD 0. Do not call paid image, video, TTS, stock,
  music or cloud generation services.
- Use supplied lesson materials and their provenance. Do not invent facts,
  numbers, citations, formulas or assets.
- Narration remains Vietnamese. Use supplied audio or explicitly selected local
  Vietnamese Piper; never fall back to English or cloud TTS.
- Preserve the proposal's runtime unchanged in the script context and later
  `edit_decisions.render_runtime`.
- If a runtime changes after approval, stop and request a new user decision;
  append a new decision-log entry rather than rewriting history.
