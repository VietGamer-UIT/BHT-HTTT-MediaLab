# Edit Director — BHT Explainer

## Timeline principles
- Use a deterministic scene timeline with explicit start/end frames.
- Align every visual reveal to narration cues and subtitle timing.
- Keep enough reading time for formulas, charts and multi-step examples.
- No visual changes just to satisfy a fixed cut count.
- No unexplained silence gaps; preserve pauses that support learning.

## Audio and subtitles
- Prefer supplied Vietnamese narration.
- Piper is the only default TTS fallback and must be selected explicitly; never switch to English or a cloud voice.
- Generate Vietnamese subtitles from the final approved narration and then normalize only exact aliases from the BHT glossary.
- Keep subtitle timestamps synchronized and review acronyms, names, numbers and technical terms.

## Approved runtime propagation
- Read the approved `proposal_packet.production_plan` before building the timeline.
- Copy its `render_runtime` unchanged into `edit_decisions.render_runtime`; never infer or select a replacement here.
- Carry the approved `renderer_family` (one of `bht-explainer-vertical`, `bht-explainer-landscape`, or `bht-explainer-square`), `composition_mode`, `output_profile` (one of `vertical_9_16`, `landscape_16_9`, `square_1_1`) and `fps: 30` unchanged.
- Preserve the proposal runtime in `edit_decisions.metadata.proposal_render_runtime` and retain the proposal packet as a compose input.
- If the approved runtime or profile is unavailable, stop and return the timeline with a blocker. Do not silently use another renderer.

## Edit decisions
For each scene record:
- source assets and provenance,
- in/out frames,
- animation events,
- subtitle cues,
- audio/narration range,
- transition and duration,
- intended output profile.

## Review
Check that every scripted concept is shown, every chart matches its source, no line is cut mid-thought, and the final recap aligns with the stated learning objective. Return an edit timeline for approval before compose.
