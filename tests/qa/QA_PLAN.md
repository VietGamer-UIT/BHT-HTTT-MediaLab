# MediaLab QA & Pilot Validation Plan

## Purpose and status

This plan separates three kinds of evidence:

1. **CI regression checks** — deterministic tests executed on GitHub Actions.
2. **Local technical QA** — synthetic media fixtures, actual local FFmpeg/Remotion/
   HyperFrames execution, plus inspection of generated outputs.
3. **BHT pilot validation** — Windows machines and real, permission-cleared
   lecture footage, reviewed by a human.

A synthetic fixture passing is not evidence that editing is production-ready on
real BHT footage. The product remains **pilot/beta** until Windows installation,
resource usage and real lecture samples are reviewed.

## Default spend policy

The default budget is **USD 0.00 / CAP**. The default QA flow must not need an API
key or make a billable request.

Provider-backed tests (cloud TTS, image/video generation, music generation,
hosted GPU or paid stock) are optional experiments, not CI requirements. Only run
one after the user explicitly approves the exact provider/tool, operation,
estimate and maximum per-run budget. Use a scoped non-zero run budget; do not
change the repository-wide default. Never switch to an English voice or a cloud
provider as an automatic fallback for unavailable local Vietnamese TTS.

## Repository QA scripts

The scripts below are present in this repository:

| Script | Coverage | External spend | Notes |
|---|---|---:|---|
| `tests/qa/test_04_audio_mix.py` | Audio mix/ducking | USD 0 | Generates local FFmpeg fixtures when prior fixture files are absent. |
| `tests/qa/test_05_video_compose.py` | Video composition and A/V metadata | USD 0 | Uses synthetic local media. |
| `tests/qa/test_06_video_stitch.py` | Stitch, transition, spatial/PIP paths | USD 0 | Uses synthetic local media. |
| `tests/qa/test_07_playbook_intelligence.py` | Contrast, palette, typography and accessibility | USD 0 | Pure local Python. |
| `tests/qa/test_08_end_to_end.py` | Agent pipeline artifact/checkpoint simulation and local render | USD 0 | Most stages use synthetic artifacts; compose uses actual local tools. |
| `tests/qa/test_09_hyperframes_compose.py` | HyperFrames scaffold/lint/validate | USD 0 | Opt-in with `HYPERFRAMES_QA=1`; browser/runtime downloads may be required. Actual render is separately opt-in via `HYPERFRAMES_QA_RENDER=1`. |

The old `test_01_tts.py`, `test_02_image_gen.py` and `test_03_music.py`
references are not present in the current repository and must not be treated as
available tests.

## Run local QA

Run from the repository root after installing development dependencies and
FFmpeg:

```bash
python -m pytest tests/lecture -q
python tests/qa/test_04_audio_mix.py
python tests/qa/test_05_video_compose.py
python tests/qa/test_06_video_stitch.py
python tests/qa/test_07_playbook_intelligence.py
python tests/qa/test_08_end_to_end.py
```

HyperFrames validation is optional and has its own runtime requirements:

```bash
HYPERFRAMES_QA=1 python -m pytest tests/qa/test_09_hyperframes_compose.py -q
HYPERFRAMES_QA=1 HYPERFRAMES_QA_RENDER=1 python -m pytest tests/qa/test_09_hyperframes_compose.py -q
```

Outputs are created under `tests/qa/output/`; inspect the generated media and
do not commit private footage, transcripts, rendered deliverables, cache or
temporary QA assets.

## Inspection protocol

For every rendered video, record:
- `ffprobe`: width, height, pixel format, FPS, duration, video/audio streams,
  codec, sample rate, channel layout and file size.
- A/V duration and synchronization; audio clipping, loudness and long silence.
- SRT existence, timestamp validity, cue order, overlap, duration bounds,
  Vietnamese diacritics and technical-term spelling.
- Black/blank frames, frozen or corrupted frames, crop/letterbox and safe areas.
- Intro/outro and logo count/position; ensure the logo does not obscure a face or
  slide information.
- Thumbnail is extracted from a real final-video frame, is decodable and
  representative; human selects the final candidate.
- Full-video human watch/listen, not just preview frames.

Automated metadata checks and synthetic fixtures are necessary but do not replace
visual inspection of a complete render.

## BHT Windows pilot

Use only footage with documented permission. The pilot procedure and privacy
rules are in `docs/CHECKLIST_TRUOC_KHI_DANG.md`. Cover at least:
- One Teams/screen-recording case with slide animation.
- One presenter-at-board/podium case, if consent and suitable footage exist.
- A low-resource Windows machine as well as the development machine.
- Setup, RAM/VRAM, processing time, render time, subtitle quality, cuts, logo,
  safe-area and privacy masks.

Record environment and defects without storing participant identity. Stop the
pilot on consent/privacy violations, lost teaching content or corrupted output.

## Acceptance

- CI and local regression suites pass.
- Local technical QA renders and validates outputs with actual local tools.
- Windows setup succeeds on the declared minimum machine.
- Human review confirms no lost teaching, misleading subtitles, broken audio,
  obscured slide content or privacy leak.
- BHT owner approves the pilot report before broader rollout.
- Publication remains a separate human approval; no script or QA result may
  publish automatically.
