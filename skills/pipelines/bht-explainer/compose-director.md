# Compose Director — BHT Explainer

## Runtime contract — mandatory

The approved proposal is the source of truth. This BHT adapter release supports
Remotion only; it does not generate a compatible HyperFrames workspace or an
FFmpeg-only explainer.

Before rendering:
1. Read `proposal_packet.production_plan.render_runtime`.
2. Confirm `edit_decisions.render_runtime` is exactly the same value.
3. Confirm Remotion is available through `VideoCompose.get_info()`.
4. Use the Phase 4A runner, not a parallel composition implementation:
   validate and prepare with `python -m tools.video.bht_explainer_pipeline`,
   then rerun with `--render` only after the lesson artifact has
   `script_review.status="approved"`.
5. Inspect `lesson.json`, `sources.json`, `scene-plan.json`,
   `captions.json`, `subtitles.vi.srt` and `render-input.json` before
   starting the render. Confirm the runner payload preserves the approved
   `render_runtime`, `renderer_family`, asset manifest and output path.
6. If the runtime is missing, differs, unsupported or unavailable, stop.
   Never infer a renderer or silently substitute another one.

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


## Phase 4A command

Prepare/validate without rendering:

```powershell
python -m tools.video.bht_explainer_pipeline .\lessons\lesson.json --output .\renders\lesson.mp4 --artifacts-dir .\projects\lesson-001 --render-runtime remotion
```

After a human has reviewed the script, source mapping, charts and generated
scene/caption artifacts, set `script_review.status` to `approved` in the
lesson JSON and run preparation again. Then render:

```powershell
python -m tools.video.bht_explainer_pipeline .\lessons\lesson.json --output .\renders\lesson.mp4 --artifacts-dir .\projects\lesson-001 --render-runtime remotion --render
```

The CLI records machine QA and a Phase 3-compatible manifest. It does not mark
the lesson publish-ready: human audio listening, caption synchronization,
source/permission review and full visual watch-through remain mandatory.
