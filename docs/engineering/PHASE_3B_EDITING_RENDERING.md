# Phase 3B — Intelligent Editing, Rendering & Media QA

**Status:** baseline audit in progress; implementation and runtime verification pending.  
**Base:** `feat/phase-3a-media-foundation`.  
**Scope:** reuse and harden the existing `lecture` editing pipeline. No Phase 4 work.

## Existing implementation found

The repository already contains a substantial lecture workflow from earlier work:

- `lecture/cuts.py`: deterministic silence proposals, transcript-aware exclusions, slide-motion preservation for slide projects, writing detection and disabled repeated-sentence/CTA suggestions.
- `lecture/project.py`: frame-grid timeline helpers, cut/keep/fast interval resolution and output-time mapping.
- `lecture/join.py`: multi-source ingest, orientation classification, duration-weighted automatic profile selection and audio normalization.
- `lecture/render.py`: FFmpeg H.264 encoder probing with NVENC/AMF/x264 fallback, part-based rendering, BHT branding, audio assembly and Vietnamese SRT generation.
- `lecture/thumbnail.py`: CPU frame extraction, black/blank/exposure/contrast/sharpness rejection and candidate ranking.
- `lecture/verify.py`: output decode, duration, black-frame and speech-retention checks.
- `lecture/stages.py`: staged workflow with human approval gates and artifact validation.
- `lecture/review.html`: local review UI for project artifacts.

These components are the baseline; Phase 3B should extend them instead of introducing a duplicate editing engine.

## Verification policy

The Phase 3A branch has not previously reported a CI run in the connector session. A local clone/test run is unavailable in the current execution environment because outbound GitHub access from the runtime is blocked. The PR workflow trigger is being adjusted so the stacked Phase 3A/3B pull requests can obtain GitHub Actions evidence. No test is considered passed until the exact head SHA has a completed run.

Real footage, Windows/NVIDIA hardware, Whisper model quality and human watch-through are separate acceptance evidence. No real render on the BHT Windows RTX 4060 workstation is claimed.

## Workflow maturity

| Workflow | Initial baseline |
|---|---|
| Talking-head | Existing lecture pipeline; requires boundary, render and QA audit |
| Lecture / slide-based | Existing slide-motion preservation; requires formula/reading-time regression coverage |
| Clip Factory | Existing clip proposal/package stage; requires isolated timestamp-to-output validation |
| Hybrid event | Existing multi-source join and branding; requires mixed-orientation/audio-sync audit |

## Phase 3B acceptance

A workflow is complete only when it has validated input, reviewable decisions/timeline, render path, post-render QA, manifest/artifact persistence, tests and a documented human approval step. Unit tests, synthetic FFmpeg integration tests and real footage render/watch-through must be reported separately.

No automatic publishing, source deletion, paid/cloud rendering or Phase 4 implementation is in scope.
