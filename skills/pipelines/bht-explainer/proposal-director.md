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

Create a schema-valid `proposal_packet` with:
- At least three genuinely distinct `concept_options`, each grounded in the
  research brief and containing the fields required by the proposal schema.
- A `selected_concept` with a clear rationale, explicitly marked as a
  recommendation pending the user's approval rather than silently treating it
  as human-approved.
- A `cost_estimate` with line items and a total; the local-first default is
  USD 0.00 and `budget_verdict` is `within_budget`.
- `approval.status: pending` until the user explicitly approves.
- A `production_plan` that includes:

- `render_runtime`: exactly `remotion`, `hyperframes` or `ffmpeg`.
- `renderer_family`: one of `bht-explainer-vertical`,
  `bht-explainer-landscape`, or `bht-explainer-square`. These are the
  creative/composition families mapped by `video_compose.RENDERER_FAMILY_MAP`;
  they are not aspect-ratio labels.
- `composition_mode`: the approved templated or atelier mode.
- `output_profile`: one of `vertical_9_16`, `landscape_16_9`, or
  `square_1_1`, matching `bht-lesson.schema.json` and the rendered dimensions.
- `fps`: exactly 30 for the current BHT explainer schema.
- `delivery_promise`: include a valid `promise_type`, `motion_required`,
  `tone_mode`, and `quality_floor`.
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
