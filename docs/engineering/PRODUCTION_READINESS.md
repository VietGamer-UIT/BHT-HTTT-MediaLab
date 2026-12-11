# MediaLab — Production Readiness Assessment

**Decision: NOT PRODUCTION-READY.** Current evidence supports a controlled internal Beta/pilot only. There is no multi-device production acceptance record or verified Windows RTX 4060 E2E run.

## Readiness scorecard

| Area | Evidence | Gap / action | Status |
|---|---|---|---|
| Installation | Windows setup creates managed Python env, installs lecture deps and FFmpeg if absent | Network/disk needed; Node/Remotion and model downloads are separate | Beta |
| Configuration | `.env`, `OPENMONTAGE_MODELS_DIR`, `LECTURE_WHISPER_SIZE`, encoder selection | Machine-specific config and secret review | Beta |
| Dependencies | Python requirements and npm lockfile; CI install | Optional providers/Windows matrix not tested | Beta |
| CLI | `python -m lecture doctor/run/edit/approve/reopen`; separate Explainer CLI | Guided BHT onboarding still needed | Beta |
| Logging | Privacy-conscious JSONL lifecycle events | Retention/rotation not automated end-to-end | Beta |
| Error handling | Timeouts, per-input errors, atomic manifest, partial-file cleanup | General interrupted-job resume not implemented | Beta |
| Resources | Encoder probe and x264 fallback; CUDA now opt-in | Whisper large-v3-turbo is heavy; smaller model quality needs review | Beta |
| Security | Local review UI loopback/host checks; path-safe artifacts | Formal threat model, signed builds, dependency audit incomplete | Beta |
| Backup/recovery | Source immutable; workspace and manifest persist | Backup/restore and operator recovery procedure | Beta |
| Documentation | Phase guides, team quickstart, troubleshooting and Phase 4B handoff | Some older status text is historical and must be read with newer reports | Beta |
| Windows/RTX | Windows setup and scripts exist | No real RTX 4060 render in this handoff | Not verified |
| Human approval | Editing stage gates and Explainer script gate | Human acceptance required before export/publish | Beta |

## Release gates

1. CI on exact candidate: compile, Ruff, Mypy, focused regressions, full suite, contracts and Remotion TypeScript.
2. Clean Windows 10/11 install; rerun setup and recover from interrupted dependency download.
3. Run `python -m lecture doctor`; record encoder, model/device and warnings.
4. Execute one real talking-head job, one lecture/slides job and one BHT Explainer render.
5. Probe/decode each MP4; verify streams, resolution, duration, subtitles, audio, branding, transitions, thumbnail, manifest and QA.
6. Vietnamese human reviewer watches every output and verifies facts, terms, consent, privacy and media rights.
7. Confirm no cloud/provider call or publication without explicit approval.
8. Archive sanitized logs, manifests, versions and sign-off; never publish private footage/transcripts in CI.

## Resource profiles

| Machine | Recommended path | Limitation |
|---|---|---|
| Low RAM / CPU | Ingest/inspect; manual transcript/captions; silent or supplied-audio Explainer; short x264 tests | Whisper large-v3-turbo/face analysis may be too slow |
| CPU with adequate RAM | Explicitly install Whisper `small` or `base`; x264 | Vietnamese technical terms may be less accurate; human review |
| NVIDIA GPU | Opt-in CUDA libs; probe NVENC and CUDA | GPU presence alone does not prove either works |
| No model | Ingest/inspect, supplied transcript/SRT/audio, silent lesson | Automated transcription/Piper unavailable |
| Offline | Already-installed dependencies and models only | Fresh setup/missing models cannot download |

The current lecture analyzer defaults to `large-v3-turbo`, not a low-resource default. Missing models fail closed; download them only through `python -m lecture doctor --download-models`. Set `LECTURE_WHISPER_SIZE=small` or `base` before explicit model download and validate Vietnamese accuracy.

## Security and data handling

- Treat source media, transcripts and project workspaces as private.
- Keep credentials in ignored local `.env`; never place them in lesson JSON, manifests, logs or commits.
- Use local rendering by default. Review provider configuration before optional external use.
- Back up source and project directories independently; never delete originals after render.
- Review consent/copyright for people, slides, images, audio and clips.
- The local review server is intended for loopback; do not expose it via public tunnel/LAN without security review.

Until Windows E2E and human acceptance pass, keep the release classification **Beta / controlled pilot**. Green Ubuntu CI is not proof of production operation.
