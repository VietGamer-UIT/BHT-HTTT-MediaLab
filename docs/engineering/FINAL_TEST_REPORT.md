# MediaLab — Final Test & Acceptance Report

**Report date:** 2026-12-11
**Classification:** Beta / controlled pilot — **not Production-ready**.
**Pre-Phase 5 baseline:** `60c8e480aa332a1da2081b22a94adfcfc95b766b`.
**Current main:** `8a1e37026d9be316122faf83e54052ff1388aa0d`.
**Final integrated-main CI:** [run 48822190677](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48822190677) — Success, **3,190 passed, 17 skipped, 14 subtests passed** in 198.61 seconds.

This report distinguishes the pre-Phase 5 baseline, pre-merge PR checks, the final integrated `main` validation, synthetic media checks and real-world pilot evidence. Phase 5 PRs #13–#17 and #20 have since been merged into `main`.

## Pre-Phase 5 main baseline — exact verified head

GitHub Actions on the exact main commit completed successfully.

| Check | Result |
|---|---:|
| Compile Python | PASS |
| YAML / JSON contract validation | PASS |
| Review page JavaScript syntax | PASS |
| Remotion dependencies + TypeScript | PASS |
| Ruff + Mypy | PASS |
| Focused regressions | 205 passed |
| Full repository test suite | **3,169 passed, 17 skipped, 14 subtests passed** |
| Full-suite duration | 151.73 seconds |

The 17 skips are not passes:
- 1 Playwright UI test: optional `playwright.sync_api` is not installed.
- 1 live Kling documentation comparison: requires explicit `RUN_KLING_DOC_LIVE_CHECK=1`.
- 1 Phase 1 golden scenario: reference file is absent.
- 5 Phase 2 comparison cases: test footage is not available.
- 2 diagram rendering cases: diagram renderer is not available.
- 2 HyperFrames QA/render tests: explicitly opt-in.
- 1 live network/API test: disabled by default because it can incur cost.
- 4 stock-source adapter cases: optional `bs4` is not installed.

## Phase 5 pre-merge candidate CI — historical snapshot

Each row records the pre-merge CI snapshot on the listed branch head. These rows are historical evidence; all six Phase 5 PRs have since been merged. PR #14 also received a final stale-confirmation fix at head `8b869baa2996` before merge.

| Phase / PR | Candidate head | CI run | Full suite | Status |
|---|---|---|---:|---|
| 5A / [#13](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/pull/13) | `c98f01a766b4` | [48802788977](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48802788977) | 3,176 passed, 17 skipped, 14 subtests | PASS |
| 5B / [#14](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/pull/14) | `2a876e69ab21` | [48804423330](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48804423330) | 3,178 passed, 17 skipped, 14 subtests | PASS |
| 5C / [#15](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/pull/15) | `49fa2c331e8b` | [48804479697](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48804479697) | 3,181 passed, 17 skipped, 14 subtests | PASS |
| 5D / [#16](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/pull/16) | `d3b3067365fc` | [48804814287](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48804814287) | 3,182 passed, 17 skipped, 14 subtests | PASS |
| 5E / [#17](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/pull/17) | `09c660bbbc85` | [48805791606](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48805791606) | 3,185 passed, 17 skipped, 14 subtests | PASS |
| 5F–5H docs / [#20](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/pull/20) | `610c5640874e` | [48810828402](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48810828402) | **3,190 passed, 17 skipped, 14 subtests** | PASS |

For PRs #13–#16, all workflow stages completed successfully: Python compile, configuration checks, JavaScript syntax, Remotion TypeScript, Ruff/Mypy, focused regressions and the full test suite. The same 17 optional/missing-fixture tests remain skipped in these CI runs. The passing counts increase because Phase 5 adds regression coverage; they are not separate counts to be added together.

PR #17 adds no-crop Shorts framing, transcript-confidence fallback and sentence-boundary QA. Run #48805791606 completed successfully on the exact head: 3,185 passed, 17 skipped and 14 subtests passed. This confirms the CI contracts, not semantic clip quality or mobile readability.

PR #20 contains the Trainer/Operator handover, pilot acceptance documentation and the stacked-PR CI base filter. Its final PR head `3938618fdaf97ef569eae59372e91c10e070b761` passed [run #48817101496](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48817101496) with **3,190 passed, 17 skipped and 14 subtests passed**. After all Phase 5 merges, integrated `main` at `8a1e37026d9be316122faf83e54052ff1388aa0d` passed [run #48822190677](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48822190677) with the same full-suite result: **3,190 passed, 17 skipped, 14 subtests passed** in 198.61 seconds. The 17 skips remain the optional/missing-fixture cases listed above; no tests failed.

## Change coverage in the candidate

| Area | Candidate evidence | Remaining evidence |
|---|---|---|
| Auto orientation | Portrait, landscape, square, duration-weighted mixed sources, explicit overrides, padding metadata/preview tests | Human readability on real mixed-source lesson |
| Long-form ingest | Source codec/FPS/audio metadata, same-lesson confirmation, no-audio guard and order tests | Real 20–30 minute and multi-trainer handoff |
| Slide preservation | Long silent slides review-only/keep by default; synthetic FFmpeg portrait/landscape/square fixture checks padded edges | Real animations, formula reading time and Teams reconnect cases |
| Audio/subtitles | Synthetic PCM clipping detector; stream start/duration metadata checks; subtitle estimate provenance | Subjective microphone quality, Vietnamese WER/CER, timing review and perceptual A/V sync |
| Shorts | No-crop/safe-zone filter contracts; low-confidence transcript fallback; clip start/end sentence-boundary tests | Semantic context, formula completeness and mobile readability |
| Trainer/Operator docs | Two nontechnical guides and pilot plan authored on docs branch | Field usability and onboarding sign-off |

## Real-world E2E / benchmark status

**Not run in this handoff. No machine benchmark is claimed.**

| Required evidence | Status |
|---|---|
| Real Windows 10/11 clean install | NOT RUN |
| Real landscape 20–30 minute lecture | NOT RUN |
| Real portrait 20–30 minute lecture | NOT RUN |
| Multiple trainers / several ordered files | NOT RUN |
| Real formula, animation and Teams pause review | NOT RUN |
| Fan-noise / average microphone sample | NOT RUN |
| CPU/x264 render with GPU/NVENC unavailable | NOT RUN |
| Peak RAM / VRAM and CPU/GPU utilization | NOT MEASURED |
| Workspace / temporary storage growth | NOT MEASURED |
| Ingest / transcription / render wall-clock | NOT MEASURED |
| Real Vietnamese transcript accuracy | NOT MEASURED |
| Perceptual A/V sync and subtitle sync | NOT VERIFIED |
| Windows player and mobile playback | NOT RUN |

Use [Phase 5 Pilot Acceptance Plan](PHASE_5_PILOT_ACCEPTANCE.md) for scenarios A–F and the measurement sheet. Replace every unmeasured value only with a real capture from the target machine.

## Acceptance decision

- Code/contract CI is evidence of automated checks only.
- Synthetic FFmpeg fixtures validate deterministic properties such as orientation and padding; they do not establish real slide legibility or academic correctness.
- All edit decisions, subtitles, formula boundaries, clip context, consent, rights, privacy and final playback still require human approval.
- No automatic publication or cloud upload is introduced.
- Keep the status **Beta / controlled pilot** until scenarios A–F and all sign-offs are complete.

## Ownership / merge state

- Main has not been modified directly.
- Phase 5 implementation is integrated on `main` through PRs #13–#17; handover and pilot documentation were merged through PR #20.
- Handover documents in [PR #20](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/pull/20)—`docs/TRAINER_QUICKSTART_BHT.md`, `docs/MEDIALAB_OPERATOR_GUIDE.md` and `docs/engineering/PHASE_5_PILOT_ACCEPTANCE.md`—are now on `main`.
- PRs #13–#17 and #20 are merged into `main`; the final integrated-main CI run #48822190677 passed on exact commit `8a1e37026d9be316122faf83e54052ff1388aa0d`.
- Older PR #6 was closed unmerged because its branch is heavily diverged; its branch is preserved for selective follow-up. Do not treat its remaining sidecar-audio/resource-profile work as part of the merged Phase 5 scope.
