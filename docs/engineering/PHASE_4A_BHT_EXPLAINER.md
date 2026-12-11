# Phase 4A — BHT AI Explainer

**Status:** Phase 4A implementation on branch feat/phase-4a-bht-explainer; a prepared artifact is not a verified video.  
**Scope:** structured lesson validation, content provenance, deterministic scene planning, charts, Vietnamese narration preflight, captions, shared Remotion rendering, manifest and QA.  
**Out of scope:** Academic Assistant/RAG, automatic research crawling, cloud video generation, paid TTS, automatic publication, Phase 4B.

## 1. Repository baseline and reuse

The required docs/engineering/CI_AND_TEST_STRATEGY.md, PHASE_3A_MEDIA_FOUNDATION.md and PHASE_3B_EDITING_RENDERING.md were read from the Phase 3 integration branch.

docs/engineering/MEDIALAB_REPOSITORY_AUDIT.md was not present in the repository branch inspected. The Phase 4A implementation therefore uses the actual tracked source and the Phase 3A/3B handoff contracts rather than assuming that missing audit file exists.

The Explainer building blocks already present before this phase are retained:

- pipeline_defs/bht-explainer.yaml, styles/bht-educational-motion.yaml and skills/pipelines/bht-explainer/;
- schemas/artifacts/bht-lesson.schema.json as the lesson input contract;
- tools/video/bht_lesson.py for schema-backed lesson-to-render payload mapping;
- remotion-composer/src/Root.tsx compositions BHTExplainerVertical, BHTExplainerLandscape and BHTExplainerSquare;
- tools/video/video_compose.py and its existing renderer_family mapping;
- BHT brand profile, local Piper provider, charts, caption overlay and the Phase 3 manifest utilities.

Phase 4A adds a workflow layer in tools/video/bht_explainer_pipeline.py. It enriches the existing adapter output with fact/source traceability, a scene plan and persisted artifacts. It does not introduce a second renderer, timeline engine, brand loader or manifest format.

## 2. Input schema

The input is a UTF-8 JSON bht-lesson artifact. The existing required fields remain:

| Field | Purpose |
|---|---|
| title, language, audience | Lesson identity; language is vi |
| learning_objectives | Observable learning outcomes |
| output_profile | vertical_9_16, landscape_16_9 or square_1_1 |
| sections | Approved narration text and visual cues |
| facts | Claims and their provenance |
| charts, assets, glossary | Structured visual data, permitted media and terms |
| voice_mode | supplied_audio, local_piper or silent |

Phase 4A extends the schema with:

- metadata: optional course, subject, creator, revision and notes.
- sources[]: stable id, title, optional publisher/URL/dates, kind and locator. A user_document may have no URL; the pipeline does not invent one.
- facts[].source_ids: references to records in sources[]. Legacy source_title + source_url on a fact remain supported.
- sections[].source_refs, visual_cues[].source_refs and charts[].source_refs: explicit source links for a scene/chart.
- facts[].provenance_type: user_supplied, verified_source, illustrative_example, ai_inference or unverified. The latter two require a note and are marked for review.
- script_review: draft, approved or changes_requested, with optional reviewer and review timestamp.

The JSON Schema rejects unknown fields. The pipeline additionally checks duplicate IDs, source/fact references, supported chart shape and numeric values. URI/date formats are checked before planning. A source record must come from the supplied lesson or explicit fact metadata; the system never fabricates a citation.

### Minimal input example

The following illustrates the source and script-review fields; the remaining lesson fields follow the current schema.

    {
      "title": "Đọc biểu đồ cơ bản",
      "language": "vi",
      "audience": "Sinh viên UIT",
      "learning_objectives": ["Đọc và so sánh dữ liệu trong biểu đồ."],
      "output_profile": "vertical_9_16",
      "voice_mode": "silent",
      "metadata": {"course": "Tên học phần", "subject": "Chủ đề"},
      "sources": [
        {
          "id": "src-lecture",
          "title": "Slide bài giảng do BHT cung cấp",
          "kind": "user_document",
          "url": null,
          "locator": "Slide 12"
        }
      ],
      "script_review": {"status": "draft"},
      "facts": [
        {
          "id": "f1",
          "claim": "Giá trị được ghi trong slide là 12.",
          "value": 12,
          "unit": "đơn vị",
          "provenance_type": "verified_source",
          "source_ids": ["src-lecture"]
        },
        {
          "id": "f2",
          "claim": "Một nhận định chưa được tài liệu xác nhận.",
          "provenance_type": "unverified",
          "note": "Cần giảng viên hoặc người phụ trách xác minh."
        }
      ],
      "sections": [
        {
          "id": "intro",
          "label": "Đọc dữ liệu",
          "narration": "Hãy quan sát giá trị được trình bày.",
          "fact_refs": ["f1"],
          "source_refs": ["src-lecture"],
          "visual_cues": [
            {"type": "title", "description": "Giới thiệu bài học."}
          ]
        }
      ]
    }

For a public reference, include the real source URL and a precise title. For a supplied local handout, identify the file/document and page or slide through kind, title and locator. A missing source remains missing; it is not replaced with a guessed citation.

## 3. Lesson artifact, validation and approval

tools.video.bht_explainer_pipeline.validate_lesson_contract() performs the domain checks after JSON Schema validation:

1. Source and fact IDs are unique and all declared references resolve.
2. verified_source facts have either a source registry reference or legacy title + URL.
3. ai_inference and unverified facts carry a review note.
4. Chart categories and series align; values are finite numbers or null, never booleans, NaN or infinity.
5. Bar charts contain data; line series have at least two valid points; pie charts have one non-negative series with a positive total.
6. Chart cues resolve to a chart ID before they reach the renderer.

The user can revise the lesson and narration in the input JSON. The renderer gate is explicit: script_review.status must be approved before --render. A draft can be validated and prepared, but cannot be rendered through the Phase 4A runner. Store the reviewer identity and review time when applicable.

This is an artifact/validation workflow, not an autonomous academic fact-checker. Human review remains responsible for whether source material supports the wording of each claim.

## 4. Pipeline

The operator-facing command is:

    python -m tools.video.bht_explainer_pipeline .\lessons\lesson.json --output .\renders\lesson.mp4 --artifacts-dir .\projects\lesson-001 --render-runtime remotion

This first invocation validates and prepares; it does not render. It writes:

| Artifact | Contents |
|---|---|
| lesson.json | Validated copy of the input lesson |
| sources.json | Source registry and fact provenance status |
| scene-plan.json | Scene timing, narration cue, visuals, fact/source references and review status |
| captions.json | Caption cue data and explicit timing provenance |
| subtitles.vi.srt | Vietnamese sentence-level SRT |
| render-input.json | Full payload passed to the shared renderer |
| qa-report.json | Preparation checks and pending human reviews |
| manifest.json | Phase 3-compatible job manifest with lesson/render/artifact metadata |

Edit the original lesson JSON, update the script, and set the review state only after the script has been checked:

    "script_review": {
      "status": "approved",
      "reviewed_by": "Tên người duyệt",
      "reviewed_at": "2026-12-11T16:00:00+07:00",
      "notes": "Đã kiểm tra nội dung và thuật ngữ."
    }

Run the prepare command again against that revised input, inspect scene-plan.json, sources.json, captions.json and render-input.json, then request rendering:

    python -m tools.video.bht_explainer_pipeline .\lessons\lesson.json --output .\renders\lesson.mp4 --artifacts-dir .\projects\lesson-001 --render-runtime remotion --render

A failed preflight/render/QA stage is persisted as a failed manifest and QA report. The runtime is explicit. Phase 4A's BHT adapter supports Remotion only; there is no automatic FFmpeg/HyperFrames fallback.

## 5. Scene generation and provenance

Scene planning is deterministic from the ordered sections[].visual_cues. Each generated scene stores:

- scene/section IDs, start/end/duration;
- the section narration cue and an explicit section-level timing label;
- visual purpose/type, chart or asset reference;
- fact_refs, source_refs, the normalized source records and each fact's provenance type;
- a review marker when a scene contains inferred or unverified claims;
- subtitle timing provenance.

Every scene inherits its section facts and explicit sources, then adds cue/chart facts and their source references. The same references are added to the corresponding render cut metadata so the payload remains inspectable.

In this release, cue durations are distributed evenly inside each section. This gives a contiguous deterministic timeline, not semantic word-to-scene alignment. A human should revise the scene timing where a visual reveal needs to follow a specific sentence.

## 6. Chart generation

Charts are data-driven:

- bar: maps category/value pairs directly into the Remotion bar chart. Negative values are rejected because the current component's y-axis begins at zero.
- line: maps each supplied series into ordered points. Negative values are rejected because the current component's y-axis begins at zero. The horizontal axis uses numeric point positions; arbitrary date/category labels are not formatted yet.
- pie: supports one series and requires a positive sum with no negative values.
- table and flow: currently use the existing text-card fallback, not a specialized table/flow renderer.

No chart is generated from prose alone. A chart cue must reference a chart artifact, and that chart must carry fact/source references. All values passed through originate in the lesson input; the adapter does not infer or normalize the underlying data.

## 7. Narration

Voice modes:

- supplied_audio: use the supplied file and inspect duration with FFprobe.
- local_piper: resolve the configured BHT Vietnamese voice or the explicit voice_model, verify the Piper CLI and local model are installed, require a vi_VN- model name, then synthesize locally.
- silent: do not create narration audio.

No model is downloaded automatically. A missing Piper executable/model is a clear blocker. English Piper voices and paid/cloud TTS are not fallback options. The chosen mode, provider and model are recorded in the manifest.

The local Piper provider is experimental. Audio intelligibility, pronunciations, specialist terms and the complete final mix still need human listening review.

## 8. Subtitles and timing accuracy

The runner always creates a Vietnamese SRT and a structured captions.json. It labels timing as estimated_from_script or estimated_proportional_to_audio_duration and records word_level_alignment_exact: false.

The current method distributes sentence time by text length and then apportions word-caption intervals within each sentence. It does not perform forced alignment and must not be described as exact word-level synchronization. Review line breaks, diacritics, terminology, scene boundaries and timing against the final audio.

## 9. Rendering, branding and output profiles

The runner delegates to tools.video.video_compose.VideoCompose through the existing tools.video.bht_lesson adapter. It preserves the proposal-selected render_runtime, renderer_family, asset_manifest, output path and edit decisions. It does not create a separate renderer.

The three existing compositions are:

| Lesson profile | Remotion composition | Canvas |
|---|---|---:|
| vertical_9_16 | BHTExplainerVertical | 1080×1920 |
| landscape_16_9 | BHTExplainerLandscape | 1920×1080 |
| square_1_1 | BHTExplainerSquare | 1080×1080 |

All use 30 fps. The existing Remotion chart components calculate their layout from the composition dimensions. The BHT playbook supplies the BHT theme, font stack and caption defaults; lib.branding and the shared media renderer remain the source of truth for brand assets.

## 10. QA and manifest

Preparation QA checks schema, references, chart shape/data, scene coverage and SRT structure. Render QA then checks:

- output file presence and non-zero size;
- FFprobe video stream, dimensions, duration and codec metadata;
- expected audio stream when narration is required;
- full FFmpeg decode;
- SRT structure and timing order.

A clean machine QA result is still recorded as needs_review, not publish-ready. Script accuracy, technical terms, voice intelligibility, subtitle synchronization, visual watch-through and source/asset permissions remain human review items. A failed machine check marks the job failed.

The manifest reuses lecture.job_manifest (new_manifest, safe_artifact_path, save_manifest) and its atomic/path-safe persistence. Phase 4A adds lesson, sources, script approval, narration, scene plan, subtitle and render metadata without replacing the Phase 3 manifest contract.

## 11. Tests and evidence categories

Focused tests:

    python -m pytest tests/video/test_bht_explainer_phase4a.py tests/video/test_bht_lesson.py -q

Repository checks:

    make lint
    make test-regressions
    make test
    make test-contracts
    cd remotion-composer
    npm ci --ignore-scripts --no-audit --no-fund
    npx tsc --noEmit

Test categories must remain distinct:

- unit/contract tests: schema, provenance, chart values, scene timing and payload shape;
- mocked render tests: verify handoff and failure/manifest behavior, not media quality;
- synthetic FFmpeg tests: validate actual media tool interactions on the CI runner;
- real render/human acceptance: BHT workstation, installed Piper model, real voice, real assets, visual/audio watch-through.

A mocked VideoCompose test is not a render. Ubuntu CI is not evidence of Windows/NVIDIA behavior or BHT content approval.

## 12. Current limits and Phase 4B handoff

- No raw-PDF-to-academic-script automation or large RAG/research orchestration is added. Use Phase 3A media/document inspection and supply a reviewed structured lesson.
- No LLM-generated scene interpretation is required for this deterministic runner; a human or upstream agent authors the approved lesson and visual cues.
- Phase 4A adapter runtime is Remotion only. HyperFrames/FFmpeg are not claimed as BHT Explainer composition adapters.
- table/flow chart types still use text-card fallback; line chart labels are numeric positions.
- Scene/caption timing is estimated; there is no forced aligner or word-level exactness.
- Real Piper quality, real BHT source media rendering, Windows/RTX/NVENC and final human watch-through are not verified by this implementation session.
- QA does not establish academic correctness automatically; humans verify the lesson claims, data, captions, voice and media rights.

Phase 4B may later consider source-document extraction into a reviewed research brief, a richer storyboard editor, chart label/axis improvements, true forced alignment, and a supervised pilot UI. These are handoff candidates only; no Phase 4B implementation is included here.
