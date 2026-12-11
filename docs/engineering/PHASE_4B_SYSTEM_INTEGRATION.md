# MediaLab — System Integration & Handoff (Phase 4B baseline, Phase 5 candidate)

**Status:** Phase 4B is merged on main (PR #11). Phase 5 implementation is separated into stacked PRs #13–#17, with successful exact-head CI before integration. Trainer/Operator handover and pilot acceptance docs are included in PR #20. Release classification remains Beta / controlled pilot; CI alone does not establish Production readiness.

**Main inspected:** 60c8e480aa332a1da2081b22a94adfcfc95b766b.
**Main CI:** run [48791816098](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48791816098) — Success.
**Phase 4B:** PR [#11](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/pull/11) — merged.
**Release classification:** Beta / controlled pilot; no Production claim.

## Repository audit

The required separate repository-audit document referenced in earlier planning was not present in the inspected tree. This remains recorded as a missing standalone artifact, not inferred to have been completed. The current status above is grounded in the main tree, current PR state and exact-head GitHub Actions results.

## Integration map

| Capability | Shared implementation | Editing workflows | BHT Explainer |
|---|---|---|---|
| Ingestion/inspection | lecture.media_inspection, lecture.media_pipeline, existing lecture.ingest | File/folder media intake | Reuses document/media inspection upstream; direct input is lesson JSON |
| Transcription | tools.analysis.transcriber, lecture.analyze | Local Whisper path | Supplied/reviewed script; ASR is not called by lesson adapter |
| Subtitle | lecture.media_pipeline.write_subtitles, lecture.render, tools.subtitle | SRT/VTT and burned captions | Vietnamese SRT + structured captions; timing estimated |
| Audio/TTS | lecture.voice, lecture.render, tools.audio.piper_tts | Source cleanup/mix | Supplied audio, local Vietnamese Piper or silent |
| Branding | lib.branding, BHT profile | Intro/outro/watermark/cards | BHT educational theme and assets |
| Composition/render | lecture.render, tools.video.video_compose.VideoCompose, Remotion | FFmpeg timeline + Remotion brand path | Existing Remotion adapter and compositions |
| Thumbnail/QA | lecture.thumbnail, lecture.verify, lecture.publish | Candidate scoring, decode/black/speech/duration | FFprobe/decode/SRT QA |
| Manifest | lecture.job_manifest, lecture.media_manifest | Local project/job manifest | Phase 3-compatible manifest with lesson artifacts |
| Human approval | lecture.stages, lecture.review.html, lesson script_review | Stage gates | Human script approval before render; human QA before export |

These are related capabilities, not identical contracts. Keep lecture timelines, lesson schemas and caption models separate where their semantics differ. Do not replace them with a universal abstraction just to reduce code duplication.

## Existing architecture and operator flow

The repository continues to use its inherited OpenMontage-derived runtime and current BHT additions. Phase 5 does not replace or fork a parallel pipeline.

- lecture/: local lecture project, ingest, analysis, cuts, render, review and packaging.
- lecture-edit: current interactive entry point for local editing.
- Stage state and review UI: lecture.stages, lecture.review.html and the existing approval gates.
- Source/project provenance: local artifacts and manifests, including source/timeline mapping.
- Media execution: FFmpeg/ffprobe and existing Remotion components for branded compositions.
- bht-explainer: structured lesson JSON, local adapters and human script review.
- Windows member entry points: setup.cmd and edit.cmd; ordinary members are not required to use Git, Python or terminal.

The normal editing sequence remains ingest → analyze → cuts → privacy → render → clips → package. Human approval stays in the loop. The tool does not autonomously approve academic correctness or publish to an external platform.

## Video workflow modes

CLI workflow names are talking-head, lecture, clip-factory and hybrid-event.

- **Talking-head:** transcript-aware proposals, privacy review, branding, captions and QA — Beta.
- **Lecture/slides:** preserve narration, static slide reading time, formulas, code and animation. Existing behavior keeps slide silence; long silent intervals are review proposals, not automatic cuts. Phase 5C adds explicit long-pause review-only handling.
- **Clip Factory:** retains the long-form source and asks the reviewer to approve clip boundaries. Existing keyword/timeline proposals are heuristics, not semantic understanding. Phase 5E adds no-crop 9:16 fit/pad, low-confidence manual selection and stronger per-clip QA.
- **Hybrid event:** user-reviewed source order and multi-input normalization — Prototype/Beta pending real multi-source acceptance.

### Phase 5 candidate improvements

| Phase | Candidate change | Evidence/status |
|---|---|---|
| 5A — Auto orientation | Duration-weighted Auto across portrait/landscape/square; explicit override; source dimension, reason, mixed orientation and padding metadata; review preview | PR #13 CI passed; not merged |
| 5B — Long-form ingest | Stream metadata (codec, FPS, audio), explicit same-lesson confirmation for multi-video input, missing-audio guard; no detached audio sync | PR #14 CI passed; not merged |
| 5C — Slide preservation | Long silent slide spans are review-only and default to keep; synthetic FFmpeg mixed-orientation no-crop fixture | PR #15 CI passed; not merged |
| 5D — Audio/subtitle QA | Decoded PCM peak/clipping-risk check, stream timing metadata, ASR-estimated/unverified subtitle provenance | PR #16 CI passed; not merged |
| 5E — Shorts | 9:16 contained media viewport and safe zones; per-clip QA; low-confidence transcript fallback; sentence-boundary warnings | PR #17 CI passed; not merged |

The five changes are stacked in dependency order. PR #14 depends on #13; #15 on #14; #16 on #15; #17 on #16. They must not be merged independently out of order.

## BHT Explainer

The pipeline YAML lists Executive Producer, Research, Proposal, Script, Scene, Asset, Edit, Compose and Publish roles. The deterministic runner is python -m tools.video.bht_explainer_pipeline; it validates the structured lesson, creates scene/caption/render artifacts, calls the existing BHT adapter/VideoCompose and writes QA/manifest.

It does not turn arbitrary documents into verified academic scripts or independently prove academic facts. The current BHT adapter is Remotion-based. Use approved lesson JSON and source/provenance evidence.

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

GENERATED → QA_PASSED → HUMAN_REVIEW → APPROVED → EXPORT_READY

Machine QA does not imply academic correctness. Humans check claims, sources, media rights, consent, privacy, audio, captions and complete playback. Export remains local. No automatic external publish or cloud upload is permitted. Source files remain unchanged.

## Phase 4B changes now on main

- python -m lecture doctor preflights without downloading large Whisper/face/denoiser models by default.
- --download-models explicitly opts into those downloads.
- Windows setup installs CUDA libraries only when MEDIALAB_INSTALL_CUDA=1; Whisper/face model helpers refuse implicit network downloads.
- Regression coverage for no-download default and explicit opt-in is in the normal CI gates.
- CI pull-request filters include the integration base branches for stacked Phase 5 PRs. CI validates tracked YAML/JSON contracts, review-page JavaScript syntax, Python compile/lint/type checks, focused regressions, full suite and Remotion TypeScript.

## Verification and handoff

The exact main baseline is commit 60c8e480aa332a1da2081b22a94adfcfc95b766b, run [48791816098](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48791816098): Success, **3,169 passed, 17 skipped, 14 subtests passed**. The skips are documented in [FINAL_TEST_REPORT.md](FINAL_TEST_REPORT.md).

Phase 5 exact-head CI:
- PR #13 / run [48802788977](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48802788977): 3,176 passed.
- PR #14 / run [48804423330](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48804423330): 3,178 passed.
- PR #15 / run [48804479697](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48804479697): 3,181 passed.
- PR #16 / run [48804814287](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48804814287): 3,182 passed.
- PR #17 / run [48805791606](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48805791606): 3,185 passed.

Each of these Phase 5 runs also reports 17 skipped and 14 subtests passed. All five runs completed CI successfully; they are candidate branch evidence, not merged-main evidence.

No real Windows RTX 4060 lecture, 20–30 minute recording, noisy microphone, phone playback, NVENC throughput or RAM/VRAM benchmark was run. No performance estimate is claimed. Use [Phase 5 Pilot Acceptance Plan](PHASE_5_PILOT_ACCEPTANCE.md) for scenarios A–F and measurement capture.

## Handover documents

- [Trainer recording and handoff quickstart](../TRAINER_QUICKSTART_BHT.md)
- [MediaLab Operator guide](../MEDIALAB_OPERATOR_GUIDE.md)
- [Member user guide](../USER_GUIDE_BHT.md)
- [Known limitations](KNOWN_LIMITATIONS.md)
- [Production readiness assessment](PRODUCTION_READINESS.md)
- [Final test and acceptance report](FINAL_TEST_REPORT.md)
- [Phase 5 real-world pilot acceptance plan](PHASE_5_PILOT_ACCEPTANCE.md)

Until the real pilot is run and signed off, the product remains **Beta / controlled pilot**. Green CI is not production acceptance.
