# MediaLab Phase 3 — Local Autonomous Video Editing

**Status:** Core lecture-edit workflow implemented; workflow-specific coverage is uneven; CI and hardware acceptance are tracked separately.  
**Pipeline:** lecture-edit  
**Entry point:** python -m lecture  
**Output:** projects/<project-id>/renders/package/

This is a local editing workflow with human approval gates, not an auto-publisher and not a generative-video service. It reuses the existing lecture editor, FFmpeg renderer, review page and BHT branding configuration.

## 1. Supported input

| Input | How MediaLab uses it | Notes |
|---|---|---|
| MP4, MOV, MKV, AVI, WebM and other listed video formats | Visual footage and original audio | Inspected with FFprobe; normalized before concat |
| JPG, PNG, WebP, BMP, HEIC | Visual slides/stills | A folder containing images only can become a slideshow; each still defaults to five seconds |
| WAV, MP3, M4A, AAC, FLAC, OGG, OPUS, WMA | Separate voiceover or background-music candidates | Choose the track in the local review page; confirm usage rights |
| TXT, Markdown, PDF with a text layer, DOCX, PPTX, ODT, RTF and other supported script formats | Searchable script/context and glossary hints | Script text is not treated as proof of what was spoken |
| Logo, BHT intro/outro and branding YAML | Applied by the existing BHT brand layer | Loaded from assets/branding/ban-hoc-tap-httt/brand.yaml |

**PowerPoint note:** PPTX text is extracted for context and terminology. The current editor does not promise to reproduce native PowerPoint animations/transitions from a PPTX alone. To preserve visual slide behavior, provide the screen recording/video or export the deck to visual slides and place those images in the input folder. A screen recording is the preferred source when transitions and animation timing matter.

## 2. Workflow and stage mapping

The product workflow is expressed as twelve logical activities. To preserve current checkpoint/resume compatibility, they are mapped onto the existing seven persisted approval checkpoints rather than replacing the checkpoint IDs.

| Logical activity | Existing checkpoint / implementation | Output or evidence |
|---|---|---|
| Ingest | ingest | Source inventory, document context, options, consent and audio-rights choices |
| Inspect | analyze (preflight and media inspection) | FFprobe metadata, source orientation, visual activity and source inventory |
| Transcribe | analyze | Vietnamese faster-whisper word timestamps and confidence review |
| Analyze | analyze | Screen-change / face samples, glossary application and low-confidence word list |
| Plan | analyze → cuts proposal generation | Deterministic edit proposals with confidence/evidence |
| Review proposal | cuts | Human review of keep/cut/shorten/review/preserve decisions |
| Edit | cuts | Approved source-frame keep list and speed ranges |
| Compose | render | FFmpeg timeline, selected profile, BHT brand layer, subtitles and audio mix |
| Render | render | Final MP4 and SRT |
| Quality assurance | render | FFprobe/FFmpeg checks, subtitle checks, duration/resolution/FPS/audio validation |
| Approval | render, clips, package | Human watch-through and approval of each required gate |
| Export | package | Manual delivery folder and schema-validated manifest; no external publishing |

The persisted IDs stay ingest, analyze, cuts, privacy, render, clips and package. Existing projects can therefore resume without a migration to a second state machine.

### 2.1 Workflow support and evidence boundaries

| Workflow | Implementation present | Unit tests | Integration / render evidence | Remaining risks |
|---|---|---|---|---|
| Talking-head / presenter | The local `lecture-edit` path handles Vietnamese ASR, transcript-timed subtitles, silence/speech-aware cut proposals, audio normalization, branding and review gates. | Cut rules, timeline mapping, subtitle timing, glossary and resource-profile tests. | Full synthetic FFmpeg render, QA, package and manifest test. No BHT source footage was used. | Real presenter material still needs phrase-boundary, proper-name, pacing and audio review. |
| Lecture / slide-based | Supports screen recordings and image-only slide decks; screen activity protects animation/teaching intervals; auto canvas is duration weighted. PPTX text is context only. | Aspect-ratio, slide-activity, timeline and ingestion tests. | Synthetic FFmpeg slideshow plus full synthetic lecture render/package. | Native PPTX transitions/animations are not reconstructed. Use screen recording or exported slide images; manually check reading time and formula/diagram explanations. |
| Clip Factory | `pipeline_defs/clip-factory.yaml` and its skills describe a multi-stage guided workflow. The lecture editor also offers rule-based hook candidates and selected-clip rendering after review. | Candidate/rule tests and shared clip/render components. | No dedicated full end-to-end test proving a long source becomes a set of individually traceable, rendered and packaged clips. | Per-clip source-in/source-out provenance is not yet emitted as its own clip manifest; metadata is draft/editable, and publication remains manual. |
| Hybrid event | `pipeline_defs/hybrid.yaml` and its skills describe the guided hybrid workflow. Shared local components can combine footage, stills, chosen voice/music and configured BHT intro/outro/watermark. | Shared ingestion, audio-rights/mix, branding and render tests. | Shared FFmpeg integration tests exist; no dedicated hybrid-event end-to-end render fixture. | Event-specific lower thirds, motion-graphics choreography and source/support balance need a dedicated integration fixture and human review. |

Phase 3 acceptance is strongest for the reusable `lecture-edit` vertical slice. A pipeline definition or mocked tool test does not, by itself, prove an end-to-end render for Clip Factory or Hybrid.


## 3. Install and run

Use the lecture-focused dependency set rather than the full creative/generative stack.

### Windows PowerShell

From the repository root:

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-lecture.txt
python -m pip install -r requirements-dev.txt
~~~

FFmpeg and FFprobe must be installed and available on PATH. The default workflow does not require an NVIDIA GPU. On Windows, install the C++ runtime package through requirements-lecture.txt if the environment requires it.

### Preflight and run

~~~powershell
python -m lecture doctor --profile low
python -m lecture run "D:\BHT\input\session" --profile low
~~~

Use the browser review page instead of the non-interactive run command:

~~~powershell
python -m lecture edit "D:\BHT\input\session" --profile low
~~~

A single video file is also accepted. A folder can contain footage, still images, audio sidecars and script documents. The UI presents visual ordering, output ratio, voiceover, BGM, glossary terms, privacy masking and consent/rights confirmations.

### Approval and resume

~~~powershell
python -m lecture approve <project-id> ingest
python -m lecture approve <project-id> cuts
python -m lecture approve <project-id> privacy
python -m lecture approve <project-id> render
python -m lecture approve <project-id> clips
python -m lecture approve <project-id> package
~~~

Only approve a checkpoint after the corresponding human review. To correct an earlier decision:

~~~powershell
python -m lecture reopen <project-id> cuts
python -m lecture run "D:\BHT\input\session" --name <project-id> --profile low
~~~

Reopening a checkpoint invalidates that checkpoint and later approvals. The workflow does not upload or publish anything. The package output is a handoff folder for a person to review and post manually.

## 4. Resource profiles and weak machines

| Profile | Whisper model | Device policy | CPU threads | ASR chunk target | Concurrency |
|---|---|---|---:|---:|---:|
| low | small | CPU-only | 2 | 180 s | 1 |
| balanced | medium | Auto, CPU fallback | 4 | 300 s | 1 |
| quality | large-v3-turbo | Auto, CPU fallback | 8 | 600 s | 1 |

low is the recommended starting point for laptops without discrete GPU or with limited VRAM. It reduces the ASR model and chunk target; it does not promise real-time transcription. It still needs sufficient RAM and disk for FFmpeg intermediates.

Overrides are validated and applied before model execution:

- LECTURE_PROFILE=low|balanced|quality
- LECTURE_WHISPER_SIZE=tiny|base|small|medium|large-v2|large-v3|large-v3-turbo
- LECTURE_DEVICE=cpu|auto
- LECTURE_CPU_THREADS=1..64
- LECTURE_CHUNK_SECONDS=60..900

The default workflow does not set concurrency above one. GPU is optional; CPU int8 is the safe fallback. Privacy/face-detection weights are not preloaded by the normal doctor path; they are only needed when the operator enables hide. Model weights are local after installation/download. A first run may need to download the selected Whisper model; no paid transcription API is used. Auto profile tie-breaking prefers landscape over portrait, then portrait over square, so equal-duration slide/screen sources are not cropped by default. doctor checks the selected model and system tools and may cause that model to be present locally.

## 5. Intelligent edit proposals

Every generated cut candidate carries:
- Source start/end in seconds.
- Requested action (keep, cut candidate, shorten, review, preserve animation, preserve explanation).
- Human-editable FFmpeg action (keep, cut or fast).
- Reason, confidence, source evidence and review status.

Deterministic signal processing combines audio silence with sampled screen activity. If a slide is changing while audio is silent, the editor preserves the animation or suggests a speed change rather than deleting that time. Writing motion is treated as activity. Repeated sentences and repeated CTAs are suggestions only and remain disabled until reviewed. Confidence is a heuristic score, not a calibrated probability and not an automatic approval.

The approved timeline is expressed in source frames at the project FPS. Subtitles are rebuilt from the same word timestamps after cuts; removed words are not silently moved into the output.

## 6. Vietnamese subtitles and glossary

- Transcription defaults to Vietnamese (vi).
- faster-whisper word timestamps are explicitly labelled model_estimated.
- They are not described as forced alignment or human-corrected word alignment.
- Words below the confidence threshold are placed in transcript_review.json for correction.
- The BHT glossary only rewrites declared alias-to-canonical matches; no fuzzy guessing is used.
- User-provided terms and script-present glossary terms are passed as bounded hotword hints when supported by faster-whisper.
- Human corrections must remain in the transcript artifact before the final render is approved.

## 7. Branding and audio

BHT branding remains centralized in assets/branding/ban-hoc-tap-httt/brand.yaml and lib/branding.py; intro/outro/watermark are not duplicated across individual compositions.

A voiceover sidecar is selected separately from background music. When selected, it is aligned from the beginning of the visual timeline and trimmed/padded to the slideshow/concat duration. BGM is mixed after the cut timeline with a constrained gain range and limiter. The UI requires the operator to attest that BHT has the right to use both voiceover and BGM; this is an attestation, not an automated copyright check. No external audio or stock asset is downloaded.

## 8. QA, manifest and recovery

Before approval, the render path checks the file with FFprobe/FFmpeg, verifies duration and frame rate/resolution, checks audio/video streams and SRT structure/timing, checks speech coverage against the source transcript, and samples for corrupted/black output. Thumbnail extraction/scoring has a fallback warning; a selected thumbnail remains subject to human approval.

Each project keeps:
- artifacts/job_manifest.json: stable job ID, run ID, checkpoint statuses, gate approvals and input summary.
- artifacts/media_manifest.json: delivery configuration, source inventory, timeline, cut evidence, ASR/tool versions, branding, QA and approval state.
- renders/package/media-manifest.json: same delivery manifest plus SHA-256 and byte size for each packaged asset.

The package manifest does not store absolute source paths, transcript text, API keys or tokens. The source inventory records relative names, metadata and a content fingerprint. Export assets include a full SHA-256 checksum.

Long transcription is chunked and each completed chunk is stored atomically; a rerun resumes missing chunks. FFmpeg outputs use partial files before replacement. A failed stage is marked failed, emits a structured local stage event and raises the error. Rerun after correcting the source/dependency; do not delete the project folder to recover. Reopen a checkpoint when a human decision changes.

## 9. Tests and reproducing the checks

~~~bash
make install-dev
make lint
make test-regressions
make test
make test-contracts
~~~

The suite includes mocked unit tests, deterministic timeline tests and synthetic media fixtures generated locally by FFmpeg. The Phase 3 integration fixtures exercise image-only slideshow render, voiceover alignment, BGM mixing and package manifest/checksum generation. These are actual FFmpeg renders of generated test sources, not mocks.

The GitHub Ubuntu job checks compileall, JS syntax, Remotion TypeScript, Ruff, Mypy, focused regressions and the complete pytest suite. GPU/large-model/Windows-specific tests are not part of the default runner. A green CI result does not demonstrate Whisper quality on Vietnamese lectures or NVENC on the target workstation.

## 10. Manual acceptance still required

On the target Windows computer, run doctor --profile low, process a consented short presenter sample and a slide recording with transitions, then inspect:
1. First/middle/last segments for cut points and missing words.
2. Slide animation and time needed to read diagrams/formulas.
3. Vietnamese diacritics, course names and low-confidence glossary items.
4. BHT intro/outro, logo safe margins, subtitle contrast/font fallback.
5. Voiceover/BGM rights, levels, clipping and synchronization.
6. Output duration, resolution, FPS, audio, subtitles and thumbnail.
7. media-manifest.json and the package checksums.
8. Human sign-off before posting.

**Not claimed by Phase 3 CI:** testing on the team's Windows 10/11 + RTX 4060, CUDA/NVENC, local Piper voice quality, large Whisper model quality on real Vietnamese footage, PPTX animation reconstruction, or public publishing. Keep those as separate environment-specific acceptance gates.
