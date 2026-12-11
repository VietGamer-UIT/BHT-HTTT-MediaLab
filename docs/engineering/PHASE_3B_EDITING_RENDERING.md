# Phase 3B — Intelligent Editing, Rendering & Media QA

**Status:** implementation in progress; beta until GitHub Actions and real-footage acceptance evidence are complete.  
**Working branch:** `feat/phase-3b-editing-rendering`  
**Base:** `feat/phase-3a-media-foundation` (stacked PR; Phase 3A remains unmerged).  
**Scope:** editing, timeline, profiles, branding/subtitles, FFmpeg/Remotion rendering, thumbnails, QA, manifests, CLI and tests. No Phase 4 work.

## 1. Architecture: reuse the existing lecture pipeline

Phase 3B extends the existing `lecture` workflow rather than creating a second editor:

- `lecture.cuts`: deterministic silence/speech/visual-activity proposals.
- `lecture.project`: source-frame timeline, kept ranges, playback speed, FFmpeg/ffprobe wrappers.
- `lecture.join`: multi-source normalization, audio assembly, source order and orientation-aware canvas.
- `lecture.render`: branded full render, audio synchronization, SRT cues and full-file QA.
- `lecture.publish`: clip proposals, vertical clip rendering, thumbnails and package manifest.
- `lecture.verify`: decode, black-frame, speech-retention and duration checks.
- `lecture.stages` + `lecture.review.html`: approval gates and local human-review UI.
- `lecture.media_manifest`: bridge from the legacy editor stages into the Phase 3A job manifest.
- `lecture.editing_contracts`: strict proposal and source-linked timeline contracts.

Remotion is used through the existing BHT branding renderer for branded cards/watermarks; FFmpeg handles media normalization, timeline rendering, audio and subtitle composition. Rendering remains local. No paid API or cloud-render dependency was introduced.

## 2. Workflow entrypoints

Install the lecture dependencies and make sure `ffmpeg` and `ffprobe` are available on PATH. The Remotion composer dependencies are required for branded cards.

```powershell
pip install -r requirements-lecture.txt
cd remotion-composer
npm ci
cd ..
python -m lecture doctor
```

Run to the next human approval gate without opening a browser:

```powershell
python -m lecture run "E:\\BHT\\recording.mp4" --workflow talking-head
python -m lecture run "E:\\BHT\\lecture-folder" --workflow lecture
python -m lecture run "E:\\BHT\\long-recording.mp4" --workflow clip-factory
python -m lecture run "E:\\BHT\\event-folder" --workflow hybrid-event
```

Open the local review page instead:

```powershell
python -m lecture edit "E:\\BHT\\recording.mp4" --workflow talking-head
```

For Clip Factory on slide/screen-recording content, override the content type:

```powershell
python -m lecture run "E:\\BHT\\long-lecture.mp4" --workflow clip-factory --content-type slides
```

The four presets are:

| Workflow | Behavior | Maturity |
|---|---|---|
| Talking-head / Presenter | Transcript-aware silence analysis, reviewable edit proposals, branding, subtitles, render and QA. | Beta |
| Lecture / Slide-based | Landscape-first auto profile; preserves static-slide reading time, animation and academic explanations. | Beta |
| Clip Factory | Keeps the full source timeline; skips automatic full-video cut proposals; proposes clips from transcript timestamps; requires clip review and per-clip QA. | Beta |
| Hybrid event | Multi-source footage/images, user-reviewed source order, orientation normalization, audio assembly, branding and package QA. | Prototype/Beta |

All modes use the same stage gates: ingest → analyze → cuts → privacy → render → clips → package. Clip Factory deliberately preserves the source at the cuts stage and moves the human review focus to clip timestamps. A previously awaiting-human cut list is never overwritten when a project is reopened.

Useful commands:

```powershell
python -m lecture doctor
python -m lecture approve "<project-slug>" cuts
python -m lecture reopen "<project-slug>" cuts
```

The `edit` command opens the local review UI; `run` executes until a review gate. Approve/reopen only the stage that is currently waiting. The package is written under the project's `renders/package` folder.

## 3. Intelligent editing and human review

Every generated proposal now carries:

- `start`, `end`, legacy timeline `action` (keep/cut/fast).
- `proposal_action`: `keep`, `cut_candidate`, `shorten`, `review`, `preserve_animation`, or `preserve_explanation`.
- `reason`, heuristic `confidence`, structured `evidence`, and `review_status` (pending/approved/rejected).

Confidence values are deterministic heuristic scores, **not calibrated probabilities**. Proposals start pending. Repeated sentences, repeated CTAs and potentially irrelevant static footage are review-only and disabled by default. The local review UI displays the reason, action, confidence, status and evidence; a human decision remains required at the cuts gate.

Safety rules:

1. A silence interval is not enough to cut. Any transcript word overlapping the quiet interval protects that interval. The editor also retains a 0.6-second edge margin around eligible silence.
2. Gentle pace uses a longer silence threshold; tight pace is more aggressive, but still cannot cut across a recognized word.
3. For slide-based projects, silence is preserved rather than cut: active visual change is classified as `preserve_animation`; static slide intervals are classified as `preserve_explanation` so learners can read.
4. Deterministic transcript rules flag formula/diagram/concept explanations and section transitions as `preserve_explanation`.
5. Long static silent footage is a disabled `review` proposal, not an automatic cut.
6. Repeated sentences and CTA matches remain disabled review suggestions; intentional pedagogical repetition is not assumed to be a retake.
7. Silent presenter footage with sufficient visual activity may be proposed as `shorten`, never auto-approved.

The visual activity signal is based on frame differences and is a useful heuristic, not semantic slide understanding. Slide transition/animation distinction and potentially irrelevant footage classification remain Beta; human review is required.

## 4. Timeline and source provenance

`lecture.editing_contracts` validates proposals and timelines before rendering:

- finite, non-negative, increasing time ranges;
- source bounds and source identity;
- no unintended output overlap or reordering;
- monotonic source order for each source;
- playback speed and output-duration synchronization;
- gaps are allowed, but negative or out-of-range segments are rejected rather than silently clamped.

Multi-source join records `timeline_sources` with original source ID/path, source time range, joined-timeline range, media kind and orientation. The manifest maps kept timeline segments back to their original sources. Single-source passthrough is allowed only when both orientation and exact canvas dimensions match the selected profile; otherwise the source is normalized.

## 5. Output profiles

| Profile | Canvas |
|---|---:|
| Portrait 9:16 | 1080×1920 |
| Landscape 16:9 | 1920×1080 |
| Square 1:1 | 1080×1080 |
| Auto | Duration-weighted source orientation, with slide/screen content defaulting to landscape |

For mixed-orientation folders, auto selection uses each oriented source's timeline duration (video duration or still-image hold duration), not file count. Slide/screen projects prefer landscape because portrait cropping can make text, charts and formulas unreadable. Explicit user-selected profiles override auto behavior. Sources with different orientations are normalized and padded to the common canvas.

## 6. BHT branding and Vietnamese subtitles

- Branding is loaded from the existing BHT brand profile through `lib.branding`; logo, watermark and colors are not duplicated across editing modules.
- Intro/outro/watermark cards continue through the existing Remotion branding renderer. FFmpeg composites the final video.
- Subtitle ASS generation resolves an installed font from the configured brand stack, with Vietnamese-capable fallbacks (including Noto Sans/DejaVu Sans where available).
- Subtitle text wraps to the target canvas and uses outline/shadow contrast plus safe margins.
- SRT text is generated from transcript words without rewriting their Vietnamese wording.
- Subtitle cue metadata distinguishes `asr_estimated`, `verified` and `human_edited` timing. Existing ASR timestamps are not presented as human-verified.

The final video has an external Vietnamese SRT; short clips burn captions into the vertical render. Human review should inspect subtitle line breaks, contrast and safe margins on the actual target display.

## 7. Rendering and failure recovery

- FFmpeg/ffprobe availability is checked by the existing local doctor and render probes.
- H.264 encoder selection probes the requested GPU encoder first, then tries other supported encoders and always retains `libx264` CPU fallback. NVIDIA/NVENC is optional.
- Render and probe subprocesses have bounded timeouts; timeout handling terminates the child process and raises an explicit error.
- Rendered parts, joined clips, short clips, audio intermediates and final partial files are written atomically or cleaned on failure.
- Progress is logged per stage and render part. This is stage/part progress, not a frame-by-frame percentage meter.
- Output is re-probed after render; the QA path does not trust FFmpeg's exit code alone.

No GPU is required. For a CPU-only run, set `LECTURE_ENCODER=x264`. A requested `nvenc` or `amf` encoder falls back when unavailable.

## 8. Thumbnail generation

Thumbnail candidates are extracted from the finished render and scored using exposure, contrast, sharpness and black/blank-frame rejection. If no frame passes the score threshold, the workflow returns a midpoint fallback with a reason. The chosen frame is extracted and verified as a readable image with non-trivial dimensions and file size.

Candidate ranking is not approval. Every selected thumbnail remains `pending_human_approval`; the reviewer can choose another candidate or reject the fallback.

## 9. Media QA and manifests

Full-render QA includes:

- output existence, non-zero size and full decode;
- video/audio stream presence and duration;
- expected duration, resolution and aspect ratio;
- black-frame detection;
- speech-retention and cut-sentence review;
- audio/video duration synchronization;
- subtitle SRT/cue validation.

Clip QA runs per output and records file size, duration, 1080×1920 resolution/aspect, audio/video stream synchronization, subtitle source presence, full decode and black-frame checks. Thumbnail extraction and aspect ratio are checked during package generation.

The project-root `manifest.json` now includes `editing`, `rendering`, `qa`, stage status, source-linked timeline, subtitle timestamp provenance and artifact references. The upload package's `media-manifest.json` includes QA results, clip QA and thumbnail status. A failed render/package stage is recorded as failed; a clean QA result does not waive human review.

## 10. Tests and validation evidence

New Phase 3B unit coverage is in `tests/lecture/test_phase3b_contracts.py` (28 test functions, including parametrized invalid timeline cases). It covers proposal metadata, speech-boundary protection, static slide/animation preservation, academic explanations/section transitions, timeline bounds/order/synchronization, mixed orientations, CPU fallback, timeouts, subtitle provenance/font wrapping, thumbnail fallback/validity, clip QA, workflow presets and manifest persistence.

Existing lecture integration coverage remains in `tests/lecture/test_lecture.py`, `tests/lecture/test_output_profiles.py`, `tests/lecture/test_thumbnail.py` and the regression/reliability suites. Unit tests, synthetic FFmpeg integration tests and real footage render/watch-through are separate evidence categories.

**Real render status:** not run on the BHT Windows RTX 4060 workstation. No Windows/NVIDIA or real BHT footage acceptance is claimed. The GitHub Actions result for the final branch SHA must be checked before this phase can be accepted.

## 11. Phase 4 reuse notes

Phase 4 should reuse, not replace:

- `editing_contracts` proposal and source-linked timeline validation;
- `timeline_sources` and original source provenance;
- the `manifest.json` stage/artifact/editing/rendering/QA contract;
- output-profile and mixed-orientation selection;
- the BHT branding loader and Vietnamese font resolver;
- FFmpeg CPU/GPU fallback, timeout and cleanup wrappers;
- thumbnail scoring/fallback and human approval status;
- per-clip and full-render QA result structures;
- local CLI/review approval gates.

Phase 4 may add semantic understanding or new workflow orchestration, but must preserve deterministic safeguards and human approval. Do not create a parallel timeline, brand configuration, manifest or renderer.


## Regression follow-up: speech-boundary-safe silence proposals

A detected quiet run is split around transcript word intervals rather than discarded
when a provider timestamp touches a silence boundary. Only the word-free portions
are eligible for edit proposals, and the configured keep-edge margin is applied to
each resulting boundary. This keeps speech protected while retaining usable silent
portions for review or shortening. Regression coverage includes words at the edge
of a quiet run and words inside a longer quiet run.

WAV assembly uses a single NUL-byte padding value when filling truncated audio
frames; byte-padding operations must use a one-byte fill value.
