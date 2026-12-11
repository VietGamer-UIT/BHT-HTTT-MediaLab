# Phase 4B — System Integration & Handoff

**Status:** integration review on `feat/phase-4b-system-integration`; no merge, deploy or publish.
**Baseline:** Phase 4A commit `55583a3b2e6308f4408807cac1a2432d673c6609`; CI run `48749534886` succeeded. Phase 4B delta awaits its own CI.

## Repository audit

The required the repository audit document (not present on the inspected branch) is absent from the inspected branch. This is recorded as missing, not treated as evidence of an earlier audit. Source tree, pipeline YAML, schemas, skills, tests, CI and Phase 2/3A/3B/4A docs were inspected directly.

## Integration map

| Capability | Shared implementation | Editing workflows | BHT Explainer |
|---|---|---|---|
| Ingestion/inspection | `lecture.media_inspection`, `lecture.media_pipeline`, existing `lecture.ingest` | File/folder media intake | Reuse document/media inspection upstream; direct input is lesson JSON |
| Transcription | `tools.analysis.transcriber`, `lecture.analyze` | Local Whisper path | Supplied/reviewed script; ASR is not called by lesson adapter |
| Subtitle | `lecture.media_pipeline.write_subtitles`, `lecture.render`, `tools.subtitle` | SRT/VTT and burned captions | Vietnamese SRT + structured captions, estimated timing |
| Audio/TTS | `lecture.voice`, `lecture.render`, `tools.audio.piper_tts` | Source cleanup/mix | Supplied audio, local Piper or silent |
| Branding | `lib.branding`, BHT profile | Intro/outro/watermark/cards | BHT educational theme and assets |
| Composition/render | `lecture.render`, `tools.video.video_compose.VideoCompose`, Remotion | FFmpeg timeline + Remotion brand path | Existing Remotion adapter and 3 compositions |
| Thumbnail/QA | `lecture.thumbnail`, `lecture.verify`, `lecture.publish` | Candidate scoring, decode/black/speech/duration | FFprobe/decode/SRT QA |
| Manifest | `lecture.job_manifest`, `lecture.media_manifest` | Local project/job manifest | Phase 3-compatible manifest with lesson artifacts |
| Human approval | `lecture.stages`, `lecture.review.html`, lesson `script_review` | Stage gates | Human script approval before render; human QA before export |

These are related capabilities, not identical contracts. Do not force separate timeline, lesson and caption models into a universal abstraction.

### Video editing modes

CLI names are `talking-head`, `lecture`, `clip-factory`, `hybrid-event`. They use `lecture.stages.advance` with ingest → analyze → cuts → privacy → render → clips → package. Clip Factory preserves the full source at the cuts stage and asks the human to review proposed clip boundaries.

- Talking-head: transcript-aware proposals, privacy review, branding, captions and QA — Beta.
- Lecture/slides: landscape-first, preserve slide reading time/animation/explanations — Beta.
- Clip Factory: transcript-derived candidates and per-clip review/QA — Beta.
- Hybrid event: user-reviewed source order, multi-input normalization and audio assembly — Prototype/Beta.

A YAML `stability: production` label is metadata, not proof of production acceptance.

### BHT Explainer

The pipeline YAML lists Executive Producer, Research, Proposal, Script, Scene, Asset, Edit, Compose and Publish roles. The deterministic runner is `python -m tools.video.bht_explainer_pipeline`; it validates the lesson, creates scene/caption/render artifacts, calls the existing BHT adapter/VideoCompose and writes QA/manifest. It does not turn arbitrary documents into verified academic scripts. The adapter is Remotion-only.

## Agent contracts and governance

| Role | Owns / handoff | Prohibited |
|---|---|---|
| Executive Producer | Scope, stage order, checkpoint and decision log | Self-approve publication |
| Research Director | Source inventory, locators, unresolved claims → research brief | Invent citations |
| Script Director | Objectives, outline, narration → reviewed lesson/script | Mark own work human-approved |
| Scene Director | Scene beats/cues → scene plan with fact/source refs | Invent chart data |
| Asset Director | Local asset IDs, rights and provenance → asset manifest | Hide paid/cloud dependencies |
| Edit Director | Source-linked cuts/timeline → edit artifact | Overwrite reviewed decisions |
| Compose Director | Approved runtime and render payload → output/QA | Silently swap runtime |
| Publish Director | Local export bundle/checklist → approval request | Upload or self-approve |

One writer owns an artifact during each stage. Downstream roles consume approved outputs; revisions return to the owning stage and invalidate downstream approvals. This is a sequential stage workflow, not a distributed transaction system.

## Academic Assistant decision

**Planned, not implemented.** Existing document extraction and lesson provenance are foundations, not a citation-preserving answer service. A later scoped design should use user-provided corpus only, deterministic PDF/DOCX/PPTX/TXT extraction, page/slide locators, extractive summary first, citation coverage, abstention when evidence is insufficient, explicit source-vs-inference labels, file/page/token limits and local-only defaults. No RAG, crawling or external upload is introduced here.

## Approval state

`GENERATED → QA_PASSED → HUMAN_REVIEW → APPROVED → EXPORT_READY`

Machine QA does not imply academic correctness. Humans check claims, sources, media rights, consent, privacy, audio, captions and complete playback. Export remains local. No automatic external publish or cloud upload is permitted. Source files remain unchanged.

## Phase 4B implementation changes

- `python -m lecture doctor` now preflights without downloading large Whisper/face/denoiser models by default.
- `--download-models` explicitly opts into those downloads.
- Windows setup installs CUDA libraries only when `MEDIALAB_INSTALL_CUDA=1`. Whisper/face model helpers now refuse implicit network downloads; downloads require explicit `doctor --download-models`.
- Added regression coverage for default no-download and explicit opt-in; included it in Makefile lint/regression gates.
- CI pull-request filters include the Phase 4A base branch for stacked Phase 4B validation. CI also validates tracked YAML/JSON contracts and PR diff whitespace.

## Verification and handoff

Phase 4A CI run `48749534886`: **3,164 passed, 17 skipped, 14 subtests passed**. Compile, Ruff, Mypy, Remotion TypeScript, focused regression and full suite passed. Skips include opt-in HyperFrames/live API tests and four stock-source adapter tests missing optional `bs4`.

This is baseline evidence only. Phase 4B changes await their own CI. No real Windows RTX 4060 editing, lecture or Explainer E2E job was run; no real Piper/Whisper quality or human watch-through is claimed.

See [Production readiness](PRODUCTION_READINESS.md), [Known limitations](KNOWN_LIMITATIONS.md), [BHT user guide](../USER_GUIDE_BHT.md), and [Final test report](FINAL_TEST_REPORT.md).
