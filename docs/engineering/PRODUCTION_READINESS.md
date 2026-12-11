# MediaLab — Production Readiness Assessment

**Decision: NOT PRODUCTION-READY.** The evidence supports a controlled internal Beta pilot only. A green Ubuntu CI run is not Windows acceptance, academic validation or operator sign-off.

**Current main:** `8a1e37026d9be316122faf83e54052ff1388aa0d`.
**Final integrated-main CI:** [run 48822190677](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48822190677) — Success, 3,190 passed, 17 skipped, 14 subtests passed in 198.61 seconds.
**Phase 5 integration:** PRs #13–#17 and #20 are merged into `main`. PR #6 was closed unmerged because its branch is heavily diverged; its unmerged candidate-only ideas remain outside this scope.

## Readiness scorecard

| Area | Evidence | Gap / action | Status |
|---|---|---|---|
| Architecture | Existing `lecture/`, `lecture-edit`, stages, manifest, FFmpeg, Remotion and approval gates retained | No replacement pipeline introduced | Beta |
| Installation | `setup.cmd` creates managed Python 3.12 environment, installs Python requirements and FFmpeg if absent | Clean install/recovery still needs multiple Windows machines | Beta |
| Models/resources | Whisper model and CUDA downloads are opt-in; encoder selection probes actual hardware and falls back to x264 | Peak RAM/VRAM, model loading and CPU/GPU throughput not benchmarked on BHT workstation | Not verified |
| Auto orientation | Phase 5A duration-weighted portrait/landscape/square profile, explicit override, per-source fit/pad metadata and UI preview | Integrated on main; real readability still untested | Beta |
| Long-form ingest | Phase 5B stream metadata, same-lesson confirmation, missing-audio guard and source order review | Integrated on main; no real 20–30 minute or multi-trainer pilot | Beta |
| Slide preservation | Phase 5C long silent slide periods are review-only/keep by default; synthetic FFmpeg fixture added | Integrated on main; human review of formulas/animation/Teams disconnect still needed | Beta |
| Audio/subtitle QA | Phase 5D stream timing metadata, decoded sample-peak check and estimated/unverified subtitle provenance | Integrated on main; perceptual A/V sync, microphone naturalness and Vietnamese accuracy need pilot | Beta |
| Shorts | Phase 5E contained 9:16 no-crop layout, per-clip QA and low-confidence manual fallback | Integrated on main; phone readability and semantic context need pilot | Beta |
| Privacy/security | Local review server loopback/host checks; path-safe artifacts; consent gate and no auto-publish | Formal threat model, signed builds, dependency audit and backup/restore incomplete | Beta |
| Error handling | Per-input errors, timeouts, partial-file cleanup and manifest; transcription chunk checkpoints | General interrupted-job resume across all stages not implemented | Beta |
| Documentation | Trainer/Operator guides and pilot acceptance plan merged via PR #20; final main CI is green | Pilot usability not field-tested | Beta |
| Windows/mobile | Setup scripts and local UI exist | No real Windows/multiple-device/mobile playback acceptance | Not verified |
| Human approval | Stage gates, consent check, per-clip QA and package manifest | Trainer/academic/media sign-off still required for every release | Required |

## Release gates

1. Phase 5 changes are integrated on main and the final main CI is green. Do not treat this as production approval; continue through the real-machine pilot and sign-off gates below.
2. Run clean Windows 10/11 install and re-run `setup.cmd`; verify setup interruption handling and local review UI.
3. Confirm configured model/device using the approved technical preflight; do not silently download large models.
4. Execute pilot scenarios A–F in [PHASE_5_PILOT_ACCEPTANCE.md](PHASE_5_PILOT_ACCEPTANCE.md), including both orientations, multi-trainer source groups, formula/animation, fan-noise audio and CPU/x264.
5. Record actual ingest, transcription, render, peak RAM/VRAM, workspace size and encoder; use `NOT MEASURED` when not captured.
6. Verify stream metadata, decode, duration, ratio, no-crop slide readability, subtitles, audio quality, privacy, brand, transitions, thumbnail and manifest.
7. Trainer/academic reviewer checks all learning content and terms; Media Operator checks technical quality, consent and rights.
8. Play the full MP4 on Windows and at least one mobile device. Review each Shorts clip independently.
9. Archive sanitized logs, version/hash, QA manifest and sign-off. Never add private footage/audio/transcripts to the public repo.
10. Keep publication manual; no account, cloud renderer or auto-upload is part of this scope.

## Resource profiles

| Machine profile | Recommended handling | Constraint |
|---|---|---|
| Low RAM / CPU | Ingest/inspect, manual transcript or supplied SRT, short x264 preview; ask technical maintainer before model selection | Do not default to Whisper large-v3-turbo without measuring |
| CPU with adequate memory | Test a smaller local Whisper model explicitly; x264 is the supported fallback | Benchmark time and verify Vietnamese terminology before use |
| NVIDIA GPU | Install CUDA dependencies only by opt-in; use NVENC only after runtime probe passes | GPU presence does not prove CUDA/NVENC works |
| No model installed | Do not run automatic transcription; use approved manually supplied transcript/SRT/audio workflows where supported | Do not let the application download large models silently |
| Offline | Use only already installed dependencies/models | First-time setup and missing model install need network |

The lecture analyzer currently defaults to `large-v3-turbo`. Smaller `small` or `base` models may reduce resource requirements but can reduce Vietnamese technical-term accuracy. Select and validate on the target workstation; no RAM/VRAM estimate or runtime is claimed as measured in this report.

## Security and data handling

- Treat source media, transcripts and project workspaces as private.
- Keep credentials in ignored local `.env`; never place secrets in lesson JSON, manifests, logs or commits.
- Keep source immutable and back it up separately from render output.
- Confirm consent and copyright for presenters, voices, slides, images, fonts, code and audio.
- The review server is intended for loopback only. Do not expose it through a public tunnel or LAN without security review.
- Privacy masking is assistive; a human must inspect names, faces, chat and desktop notifications.
- No automatic upload or publication is permitted.

Until pilot scenarios are completed and signed off, keep the release classification **Beta / controlled pilot**.
