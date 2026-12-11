# MediaLab — Final Test & Acceptance Report

**Date:** 2026-12-11  
**Phase 4B branch:** \`feat/phase-4b-system-integration\`  
**Base:** Phase 4A head \`55583a3b2e6308f4408807cac1a2432d673c6609\`  
**Status:** Phase 4A baseline verified; Phase 4B delta awaits CI. Real Windows E2E not run.

## Verified CI baseline

GitHub Actions run [48749534886](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48749534886), exact Phase 4A head, completed successfully on Ubuntu.

| Check | Result |
|---|---|
| Python dependencies + compile | PASS |
| Review-page JavaScript syntax | PASS |
| Remotion dependencies + TypeScript | PASS |
| Ruff + Mypy | PASS |
| Focused regressions | PASS |
| Full repository pytest | **3,164 passed, 17 skipped, 14 subtests passed** |

Skipped:
- Opt-in HyperFrames QA and actual HyperFrames render.
- Live network/API test (disabled by default due possible cost).
- Four stock-source adapter cases because optional \`bs4\` was unavailable.

These are not passes and do not establish those integrations.

## Phase 4B delta (not yet verified by CI)

- \`lecture doctor\` preflight without model downloads by default; \`--download-models\` opt-in.
- Windows setup installs CUDA libraries only with \`MEDIALAB_INSTALL_CUDA=1\`.
- Added tests for no-download default and explicit opt-in.
- Added new doctor code/test to Makefile Ruff and regression lists.
- Added Phase 4A branch to CI PR target filters.
- Added integration/readiness/limitations/user/test documentation.

Do not carry the Phase 4A CI result forward to the Phase 4B head. Run CI on the exact Phase 4B commit.

## Test levels

| Level | Evidence | Result |
|---|---|---|
| L1 static | Phase 4A compile, Ruff, Mypy, JS syntax, Remotion TypeScript | PASS on Phase 4A head |
| L1 schema/config | Lesson/manifest and existing contract tests in full suite | PASS on Phase 4A head |
| L2 automated | 3,164 passed, 17 skipped, 14 subtests | PASS on Phase 4A head |
| L3 media fixtures | Existing synthetic FFmpeg/ffprobe tests included when tools available | Included in CI suite; no separate count |
| L4 editing | Real Windows source → MP4 → human watch-through | NOT RUN |
| L4 lecture | Real slide/lecture source → MP4 → subtitle/audio/brand review | NOT RUN |
| L4 Explainer | Approved lesson + real Piper/supplied audio → Remotion MP4 → human review | NOT RUN |

## Acceptance matrix

| Hạng mục | Implementation | Tests | Real E2E | Trạng thái |
|---|---|---|---|---|
| Media ingestion | Phase 3A inspection/pipeline | CI unit/integration | Not run on BHT workstation | Beta |
| Transcription | Local faster-whisper | Contract/worker tests | Real Vietnamese model not run | Beta |
| Subtitle / TTS | SRT/VTT, captions, Piper adapter | Unit/contract | Piper quality not checked | Beta |
| Talking-head | lecture stages/render | Automated regression | Not run | Beta |
| Lecture / Slides | slide-preserving edit | Automated regression | Not run | Beta |
| Clip Factory | transcript clip proposals | Automated regression | Not run | Beta |
| Hybrid event | multi-input composition | Automated tests | Not run | Prototype |
| BHT Explainer | lesson/schema/scene/chart/Remotion | Focused + full CI | Not run | Beta |
| Branding | shared BHT profile | Contract/render tests | Human visual review not run | Beta |
| Rendering | FFmpeg/Remotion adapters | Synthetic/mock tests | Real Windows render not run | Beta |
| Thumbnail / QA | candidate scoring, decode and QA | Unit/synthetic tests | Human selection not run | Beta |
| Manifest | atomic, path-safe manifest | Contract/unit tests | Real interrupted recovery not run | Beta |
| Academic Assistant | No implementation | N/A | Not run | Planned |

No component is classified Production-ready because Level 4 evidence is absent.

## RTX 4060 acceptance checklist

Run the commands in \`docs/USER_GUIDE_BHT.md\`. For each of the three real jobs, record:
- Windows build, CPU, RAM, GPU/driver, free disk, Python/Node/FFmpeg versions.
- Workflow, source category, consent, output profile and duration.
- Encoder reported by doctor; never assume NVENC.
- Model/device and transcription duration.
- FFprobe video/audio streams, codec, dimensions and duration.
- SRT, audio, branding, transitions, thumbnail, manifest and QA review.
- Human reviewer and approval time.

Preserve source files and checksums. Store sanitized logs and manifests only; do not commit private media/transcripts.
