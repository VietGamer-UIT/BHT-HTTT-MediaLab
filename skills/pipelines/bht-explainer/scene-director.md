# Scene Director — BHT Explainer

## Visual system
Use the `bht-educational-motion` playbook and official BHT brand profile. Default portrait is 1080×1920 at 30 fps. Support landscape 1920×1080 and square 1080×1080 when the lesson/output target requires it.

## Teaching mechanics
- Progressive disclosure: reveal only the current step, formula term, chart series or answer clause.
- Visual focus: highlight the exact data point being discussed; de-emphasize unrelated values without deleting context.
- Learning by doing: show how a formula, solution or written response is built.
- Progress tracking: use step labels/progress indicators only when they reflect the actual lesson sequence.
- Microlearning: one scene has one instructional purpose.

## Layout
- Reserve a safe zone for BHT's official center-top logo; do not overlap it with titles.
- Maintain a consistent content grid and mobile safe margins.
- Use white cards over warm ivory; navy is the main text/structure color, cyan and orange are emphasis colors.
- Subtitles stay in a lower safe area and must not cover chart labels or worked steps.
- For screen recordings/slides, preserve legibility; do not crop text to satisfy a vertical ratio.

## Visual scene types
Use only what helps the lesson:
- title and objective,
- step/progress header,
- data/chart card,
- formula or code reveal,
- worked-example card,
- vocabulary card,
- summary/recap.

Charts and formulas must be generated from structured lesson data, not AI-generated raster images. Each chart scene records its data source and units.

## Motion
Use deterministic frame/timeline-based motion. Prefer fade, slide, highlight, path draw and value reveal. Avoid bounce, spinning, glitch, constant zoom and decorative motion unrelated to narration.

## Scene plan output
For each scene include duration, narration cue, visual purpose, layout, assets, chart/data references, animation events, transition, subtitle range and source references.

## Approval gate
Show a storyboard/contact sheet or scene-plan artifact for human review before asset construction.


## Phase 4A lesson mapping

The authoritative scene inputs live in the validated lesson artifact:

- Put scene beats in ordered `sections[].visual_cues[]`. Each cue has a
  supported type, a concise visual purpose, and `fact_refs`/`source_refs`
  that support what appears on screen.
- For a chart cue, `source_id` must be the exact ID of a chart in
  `charts[]`. The chart stores its categories, series, unit, fact references
  and source references. Never rebuild values from narration or invent
  illustrative data unless the lesson explicitly labels it as an example.
- Reference a local visual asset only by an existing asset ID in `assets[]`.
  Record its source/permission information. Do not make remote stock or
  generated imagery a hidden dependency.
- Scene timing is initially derived from the adapter's section/cue cuts. It is
  an estimate, not semantic sentence alignment. Review the generated
  `scene-plan.json` before render.

The Phase 4A runner preserves the base Remotion scene metadata required by the
shared VideoCompose risk checks and adds per-scene fact/source provenance.
