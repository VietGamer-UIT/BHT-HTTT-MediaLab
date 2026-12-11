# MediaLab — Production Readiness Assessment

**Decision: NOT PRODUCTION-READY.** The evidence supports a controlled internal Beta pilot only. A green Ubuntu CI run is not Windows acceptance, academic validation or operator sign-off.

**Main inspected:** `60c8e480aa332a1da2081b22a94adfcfc95b766b`.
**Main CI:** [run 48791816098](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48791816098) — Success, 3,169 passed, 17 skipped, 14 subtests passed.
**Phase 5 candidate PRs:** #13–#17 are stacked and unmerged; all five have successful CI on their exact candidate heads. Documentation/handover PR #20 is stacked on #17 and its exact head passed [CI run 48810828402](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48810828402): 3,190 passed, 17 skipped, 14 subtests passed. All PRs remain unmerged pending repository-owner review/approval.

## Readiness scorecard

| Area | Evidence | Gap / action | Status |
|---|---|---|---|
| Architecture | Existing `lecture/`, `lecture-edit`, stages, manifest, FFmpeg, Remotion and approval gates retained | No replacement pipeline introduced | Beta |
| Installation | `setup.cmd` creates managed Python 3.12 environment, installs Python requirements and FFmpeg if absent | Clean install/recovery still needs multiple Windows machines | Beta |
| Models/resources | Whisper model and CUDA downloads are opt-in; encoder selection probes actual hardware and falls back to x264 | Peak RAM/VRAM, model loading and CPU/GPU throughput not benchmarked on BHT workstation | Not verified |
| Auto orientation | Phase 5A duration-weighted portrait/landscape/square profile, explicit override, per-source fit/pad metadata and UI preview | PR #13 CI passed; not merged to main; real readability still untested | Candidate |
| Long-form ingest | Phase 5B stream metadata, same-lesson confirmation, missing-audio guard and source order review | PR #14 CI passed; no real 20–30 minute or multi-trainer pilot | Candidate |
| Slide preservation | Phase 5C long silent slide periods are review-only/keep by default; synthetic FFmpeg fixture added | PR #15 CI passed; human review of formulas/animation/Teams disconnect still needed | Candidate |
| Audio/subtitle QA | Phase 5D stream timing metadata, decoded sample-peak check and estimated/unverified subtitle provenance | PR #16 CI passed; perceptual A/V sync, microphone naturalness and Vietnamese accuracy need pilot | Candidate |
| Shorts | Phase 5E contained 9:16 no-crop layout, per-clip QA and low-confidence manual fallback | PR #17 CI passed; phone readability and semantic context need pilot | Candidate |
| Privacy/security | Local review server loopback/host checks; path-safe artifacts; consent gate and no auto-publish | Formal threat model, signed builds, dependency audit and backup/restore incomplete | Beta |
| Error handling | Per-input errors, timeouts, partial-file cleanup and manifest; transcription chunk checkpoints | General interrupted-job resume across all stages not implemented | Beta |
| Documentation | Trainer/Operator guides and pilot acceptance plan authored on docs branch; PR #20 exact-head CI passed (3,190 passed, 17 skipped, 14 subtests) | Not merged; pilot usability not field-tested | Candidate |
| Windows/mobile | Setup scripts and local UI exist | No real Windows/multiple-device/mobile playback acceptance | Not verified |
| Human approval | Stage gates, consent check, per-clip QA and package manifest | Trainer/academic/media sign-off still required for every release | Required |

## Release gates

1. Merge Phase 5 changes only after the stacked PR chain has green CI on exact heads and the repository owner reviews/approves it.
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
