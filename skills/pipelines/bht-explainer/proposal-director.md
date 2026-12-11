# Proposal Director — BHT Explainer

## Runtime contract — explicit and pipeline-compatible

Call `video_compose.get_info()` and inspect local runtime availability. The
current BHT lesson adapter supports **Remotion only**: registered BHT scene
compositions exist for portrait, landscape and square, but no HyperFrames
workspace adapter or FFmpeg educational-composition adapter exists yet.

If HyperFrames is installed globally, disclose that it is not compatible with
this BHT pipeline release. The canonical runtime identifier `hyperframes` is
not supported by the BHT adapter at this release. Record the choice in the `render_runtime_selection`
decision log, including available engines, unsupported alternatives and why.
The approved value must be `remotion`. If Remotion is unavailable, stop and
report the preflight blocker; do not silently select another runtime.

The generic OpenMontage runtime policy still applies to pipelines with tested
adapters for multiple runtimes. When this BHT adapter gains another compatible
runtime, update this skill, adapter, manifest and contract tests together.

## Composition mode

Present the distinction as a separate proposal decision:
- **Templated**: registered BHT scenes and reusable chart/card components.
- **Atelier**: a bespoke composition with additional design and validation.

## Required proposal output

Create a schema-valid `proposal_packet` with:
- At least three distinct, research-grounded `concept_options`.
- A `selected_concept` marked as a recommendation pending user approval.
- A `cost_estimate` with USD 0.00 default and `within_budget` verdict.
- `approval.status: pending` until the user explicitly approves.
- A `production_plan` containing `render_runtime: remotion`, registered
  renderer family, approved composition mode, output profile, 30 fps,
  delivery promise, local narration, branding and subtitle language.

Show the proposal and obtain human approval before advancing.

## Hard constraints

- Default external spend is USD 0; do not call paid/cloud generation services.
- Facts, numbers, citations, formulas and assets must trace to supplied lesson
  material or a verified source.
- Narration stays Vietnamese. Use supplied audio or local Vietnamese Piper;
  never fall back to English or cloud TTS.
- Missing or unsupported runtime values are blockers, not permission to choose
  a default.
- If the approved runtime changes, stop, ask for a new decision and append a
  new decision-log entry.
