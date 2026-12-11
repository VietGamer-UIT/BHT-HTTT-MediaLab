# MediaLab — Phase 2 Changelog

**Date:** 2026-12-11  
**Branch:** `fix/phase-2-ci-quality-hardening`  
**Base:** PR #6 head `e23356798c1bd82f3d440214c15c2387160a36cb`.

No merge, deploy, branch deletion or force-push is performed.

## CI state before changes

- Main SHA `d653d7f10551888dcd50617fd64bc1317a9a0a84`; run
  `48582119649` succeeded.
- PR #6 was open at `e23356798c1bd82f3d440214c15c2387160a36cb`.
- Latest run `48705973298`: one failed job. Compileall, review-page JS,
  Remotion install, TypeScript and lint smoke passed.
- Pytest: **3,046 passed, 17 skipped, 1 failed, 14 subtests passed**.
- Sole failure: test expected `"not stored"`; fixture correctly said
  `"no private footage is stored in the repository"`.

## Historical eight-failure verification

The earlier run `48596521099` reported 3,025 passed / 17 skipped / 8 failed.
All eight named failures were verified PASS in latest PR #6 logs: BHT planning,
compose runtime, theme contrast, slide motion in silence, silent pause, DOCX
image-only handling, duration-weighted profile and thumbnail scoring. Those
areas were not blindly rewritten.

## Changes

| Area | Root cause | Change | Test | CI state |
|---|---|---|---|---|
| Golden scenario | Assertion expected a synonym | Assert exact privacy statement | Golden portability | Pending |
| BHT runtime | Adapter hardcoded Remotion | Require explicit approved runtime; reject unsupported choices before render | BHT lesson tests | Pending |
| BHT skills/manifest | Docs implied broader compatibility than adapter | State Remotion-only support and stop conditions | Runtime contracts | Pending |
| Project paths | Project ID became arbitrary path component | Validate slug and resolved containment | Reliability tests | Pending |
| Observability | No durable run correlation or recovery context | Privacy-safe JSONL stage events | Reliability tests | Pending |
| Static analysis | Lint compiled only four files | Add Ruff, scoped Mypy and compileall | CI lint/type step | Pending |
| Fast feedback | Full suite only | Focused regression lane before full suite | `make test-regressions` | Pending |

## Not claimed complete

No Windows 10/11 + RTX 4060, CUDA/NVENC, real Whisper/Piper quality or real
BHT footage run was executed here. Mypy is scoped, not whole-repository strict
typing. BHT Explainer remains Remotion-only in this adapter release; HyperFrames
compatibility is not claimed. Ubuntu CI does not replace a Windows pilot or
human watch-through.

## Reproduction

```bash
make lint
make test-regressions
make test
make test-contracts
cd remotion-composer
npm ci --ignore-scripts --no-audit --no-fund
npx tsc --noEmit
```

Results are updated only after GitHub reports them for the exact commit.


---

## Phase 3A handoff

**Implementation branch:** `feat/phase-3a-media-foundation`  
**Base:** `fix/phase-2-ci-quality-hardening` at `d718c95143d81e805f9209698c6c8de8cb204fd6`.

Phase 3A adds a separate read-only media foundation without replacing the
existing `lecture.ingest`, `lecture.project`, or `tools.analysis.transcriber`
modules:

- `lecture/media_inspection.py`: per-file type checks and FFprobe/Pillow/
  document metadata inspection, with independent warnings/errors.
- `lecture/job_manifest.py`: versioned job records, atomic writes and
  POSIX/Windows artifact path traversal checks.
- `lecture/media_pipeline.py`: multi-input workflow, document text artifacts,
  optional killable local transcription subprocess, UTF-8 SRT/VTT and BHT
  glossary hotword hints based on supplied script text.
- `schemas/lecture/media_job_manifest.schema.json`: manifest schema.
- `tests/lecture/test_media_foundation.py`: unit and synthetic FFmpeg tests.
- `docs/engineering/PHASE_3A_MEDIA_FOUNDATION.md`: operator guide and limits.

**Verification status:** no local test suite or FFmpeg runtime has been executed
by the GitHub connector session. The tests are committed but must be executed by
the branch's CI before Phase 3A can be accepted. No transcription-model quality
test, Windows/NVIDIA test, real BHT footage test, merge or deployment is claimed.


### Phase 3A implementation review follow-up

The first PR #7 review found and corrected a transcription worker argument/scope defect: the diarization flag is now passed explicitly, and the worker receives absolute input paths so changing its working directory cannot break relative inputs. The pipeline now preflights the optional `faster-whisper` dependency, distinguishes a batch with no transcribable audio from a missing provider, persists the manifest after each transcription item, validates finite subtitle timestamps, and emits privacy-conscious job lifecycle logs.

Additional regression coverage was added for worker argument propagation, timeout propagation, missing ASR dependency, document-only jobs, relative input paths, missing ffprobe, scan-only PDFs, optional pypdf absence, missing video streams, non-finite subtitle times and symlink path traversal. Manifest path validation was made independent of the process working directory, with job-root symlink containment enforced when saving. The Phase 3A modules and focused tests were added to the scoped Ruff lint command.

**Current verification remains pending:** GitHub Actions has not reported a workflow run or status check for the latest Phase 3A head. The GitHub connector cannot execute the Python/FFmpeg test suite in this session. These changes are not evidence of passing tests. No merge, deployment, source-media modification or Phase 3B work was performed.


---

## Phase 3B — Intelligent Editing, Rendering & Media QA

**Implementation branch:** `feat/phase-3b-editing-rendering`  
**PR:** #8, stacked on `fix/phase-2-ci-quality-hardening`.  
**Status:** implementation and focused-test repair in progress; not accepted, not merged.

### Implementation

- Added `lecture/editing_contracts.py` for edit proposal metadata and strict validation of source ranges, output order, source provenance and playback-speed timing.
- Extended `lecture/cuts.py` with evidence/confidence/review status, transcript-intersection guards, static slide reading-time preservation, slide animation preservation, academic explanation/section protection and review-only handling for repeated sentences/CTAs/long static footage.
- Tightened `lecture/project.py` and `lecture/stages.py`: invalid out-of-source cuts are rejected, and human edit decisions remain pending until reviewed.
- Extended `lecture/join.py` and `lecture/media_manifest.py` to preserve original source IDs/timeline mapping across multi-source joins and cut timelines. Slide/screen/lecture content prefers landscape in Auto profile; explicit vertical/square remain available.
- Integrated the existing FFmpeg renderer, Remotion branding-card path and BHT brand profile. The renderer probes NVENC/AMF/x264 and retains x264 CPU fallback; bounded process timeouts and partial-file cleanup were added to critical render/QA paths.
- Improved thumbnails with a review-required midpoint fallback, explicit fallback reason and image validation. Thumbnail scoring is advisory, not approval.
- Extended the Phase 3A job manifest with editing, rendering, QA, artifact and subtitle timestamp-provenance fields. Stage status is persisted from the existing lecture workflow.
- Added ASS caption font fallback and text wrapping for Vietnamese clip subtitles.
- Added `tests/lecture/test_phase3b_contracts.py` and updated the focused regression/lint scope so new Phase 3B tests are actually included by CI.
- Added operator documentation at `docs/engineering/PHASE_3B_EDITING_RENDERING.md`, including CLI commands, human review gates, workflow maturity and the acceptance matrix.

### CI evidence and repair notes

- Run `48733117641` on head `c94e8b1bebd3129483fd35302415b9dde04f8885` failed at `make test-regressions`: **101 passed, 1 failed**. Compileall, review-page JavaScript, Remotion type-check and `make lint` passed.
- The failure was an older regression assertion that expected silent slide footage with no detected movement to be cut. This contradicted the Phase 3B requirement to preserve static-slide reading time. The assertion was updated to expect `preserve_explanation`/keep, and the Phase 3B contract suite was added to `make test-regressions`.
- A rerun is required on the latest head after the test-scope and documentation changes. The previous failed run is not represented as a pass. Full-suite completion is not yet evidenced in this log.

### Not claimed complete

No real BHT footage render, Windows workstation render, RTX 4060/NVENC render, GPU-versus-CPU performance measurement, human watch-through or Whisper transcript-quality acceptance has been performed here. CI synthetic FFmpeg integration is not a substitute for the BHT pilot. Clip Factory and Hybrid event remain Prototype until their own end-to-end real-footage review is completed; Talking-head and Lecture remain Beta.

### Phase 4 reuse handoff (interfaces only)

Potentially reusable interfaces are the edit-proposal/evidence contract, source-linked timeline validator, duration-weighted profile resolver, BHT branding profile loader, review-gate pattern, QA manifest fields and thumbnail scoring/fallback. No Phase 4 feature work is included.


## Phase 3B — Intelligent Editing, Rendering & Media QA

### Added
- Extended edit proposals with explicit action, heuristic confidence, structured evidence and pending/approved/rejected human-review status.
- Preserved all silent intervals in slide projects as either animation or static-slide explanation; added deterministic formula/concept and section-transition preservation proposals.
- Protected any silence interval overlapping a transcript word and increased the edge safety margin; long static silent footage is review-only.
- Added strict timeline/proposal contracts for finite time ranges, source bounds, source order, output overlap and playback synchronization.
- Recorded original source IDs, paths, orientation and timeline ranges for multi-source joins; auto profile is duration-weighted and slide/screen content defaults to landscape.
- Added exact-dimension checks before single-source passthrough, preventing false orientation/resolution metadata.
- Kept CPU H.264 fallback when NVENC/AMF are requested; bounded FFmpeg/ffprobe/Remotion/thumbnail/QA subprocesses and cleaned partial artifacts on failure.
- Added Vietnamese subtitle font fallback, ASS caption wrapping, contrast outline/shadow and timestamp provenance.
- Added reviewable thumbnail fallback, image validation, per-clip QA and thumbnail QA.
- Integrated editing, rendering, subtitle timing, clip QA and artifact paths into the Phase 3A project manifest.
- Added CLI/UI workflow presets for Talking-head, Lecture, Clip Factory and Hybrid event.

### Changed
- Clip Factory keeps the full source timeline and routes human review to clip timestamps instead of automatically applying full-video cuts.
- Auto profile is duration-weighted across oriented video and still-image sources; slide/screen content defaults to landscape and explicit user-selected profiles remain authoritative.
- Invalid timeline/cut points are rejected instead of silently clamped.
- Render and package QA failures are persisted in the manifest; short-clip outputs use atomic partial files and per-clip QA.

### Verification and limitations
- Added 28 Phase 3B test functions in `tests/lecture/test_phase3b_contracts.py`, including parametrized invalid-timeline cases.
- GitHub Actions exposed and fixed a Phase 3A escaped-newline bug in `lecture/media_pipeline.py` on the Phase 3B working branch; the Phase 3A PR branch was not modified by this fix.
- Final Phase 3B CI and full test suite are pending on the latest branch SHA.
- No real footage render or Windows/NVIDIA RTX 4060 validation is claimed.
- Talking-head, Lecture and Clip Factory remain Beta; Hybrid event remains Prototype/Beta pending real mixed-source render and human watch-through.
- No merge, deploy, publish or Phase 4 implementation performed.


## Phase 4A — BHT AI Explainer

**Date:** 2026-12-11  
**Working branch:** feat/phase-4a-bht-explainer  
**Base:** Phase 3B integration head f4db8331ee11d25ff506c932c665da2fb6dd9041.

### Implementation

- Added the source registry, source references and explicit script-review metadata to the BHT lesson schema. Extended provenance types to distinguish user-supplied, verified, illustrative, AI-inferred and unverified claims.
- Added tools/video/bht_explainer_pipeline.py for strict lesson/fact/source/chart validation, deterministic scene planning, source provenance propagation, Vietnamese SRT/caption artifacts, Piper preflight, review-gated render, machine QA and a Phase 3-compatible manifest.
- Reused tools/video/bht_lesson.py, tools/video/video_compose.py, the three existing BHT Remotion compositions, Piper TTS, BHT branding, and lecture.job_manifest path-safe/atomic persistence.
- Added Phase 4A unit/mock tests and wired the module/test into Makefile, mypy and GitHub Actions compile checks.
- Added docs/engineering/PHASE_4A_BHT_EXPLAINER.md with input, operation, review, rendering, QA and handoff guidance.
- Added an FFprobe timeout and finite-duration guard to the shared lesson adapter.

### Verification boundary

- This implementation session could inspect repository files through GitHub but could not clone the repository in its execution container because github.com name resolution was unavailable.
- The new Phase 4A test suite, lint/type checks and post-change GitHub Actions have **not** been run in this session. The successful CI run 48740711017 belongs to the Phase 3B base commit only; it is baseline evidence, not Phase 4A verification.
- No real Remotion render, real Piper synthesis, Windows/NVIDIA render or human watch-through is claimed.
- No PR was opened; no merge, deploy, publish or Phase 4B work was performed.


---

## Phase 4B — System integration & production readiness handoff

**Branch:** `feat/phase-4b-system-integration`
**Base:** `feat/phase-4a-bht-explainer` at `55583a3b2e6308f4408807cac1a2432d673c6609`.
**Status:** implementation and docs prepared; Phase 4B CI pending. No merge/deploy/publish.

- Added system integration map, production-readiness assessment, known-limitations register, Vietnamese BHT user guide and final test report.
- Recorded that the repository audit document (not present on the inspected branch) is absent on the inspected branch; performed direct source-tree review instead.
- Changed `python -m lecture doctor` to preflight without downloading Whisper/face/denoiser models by default; `--download-models` is explicit opt-in.
- Windows setup installs CUDA libraries only when `MEDIALAB_INSTALL_CUDA=1`; missing Whisper/face models fail closed rather than silently downloading.
- Added regression tests for no-download default and explicit opt-in; included the new module/test in Makefile lint/regression gates.
- Added the Phase 4A branch to CI pull-request target filters for stacked Phase 4B validation.

### Verified baseline and pending work

Phase 4A CI run `48749534886`: **3,164 passed, 17 skipped, 14 subtests passed**; compile, Ruff, Mypy, Remotion TypeScript, focused regression and full suite succeeded. Skips include opt-in HyperFrames/live API tests and four stock-source tests missing optional `bs4`.

The Phase 4B delta has not yet received its own CI result at this entry. No Windows RTX 4060 real render, Whisper/Piper listening test or human watch-through is claimed. Workflows remain Beta/Prototype until Level 4 acceptance evidence exists.

See `PHASE_4B_SYSTEM_INTEGRATION.md`, `PRODUCTION_READINESS.md`, `KNOWN_LIMITATIONS.md`, `../USER_GUIDE_BHT.md` and `FINAL_TEST_REPORT.md`.
