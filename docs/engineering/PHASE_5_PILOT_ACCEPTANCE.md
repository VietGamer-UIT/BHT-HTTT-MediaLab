# Phase 5 — Real-world Pilot Acceptance Plan

**Classification:** Beta / controlled pilot. This is a test plan, not a report of completed real-world tests.  
**Rule:** all performance and quality results below must be measured on the actual BHT workstation and real sample media. Do not infer them from GitHub CI or another machine.

## 1. Pilot controls

- Select one Windows 10/11 workstation; record OS build, CPU, installed RAM, GPU/driver, free disk, FFmpeg/Python versions and model versions.
- Keep original footage read-only. Store pilot data in a private local folder with access restricted to the pilot team.
- Obtain consent/rights clearance before using any recording. Do not upload source media, audio, transcript or class content to the public repository.
- Run the same workflow with a clean project folder; note every manual intervention, retry, failure and operator decision.
- Do not install a large model or CUDA package without a named operator approving disk/RAM/VRAM requirements.
- Benchmark NVENC only after MediaLab's actual encoder probe succeeds. Otherwise record CPU/x264 fallback.
- Record cold-start and warm-start separately. Do not mix model download time with transcription time.

## 2. Required scenarios

| ID | Real-world input | Main acceptance focus |
|---|---|---|
| A | 20–30 minute desktop/screen recording, landscape 16:9, narration in same file | Long-form ingest, full-length transcript, 16:9 output, audio/subtitle sync |
| B | 20–30 minute screen recording, portrait 9:16, narration in same file | Auto chooses 9:16; content and fonts remain readable |
| C | One lesson/chapter from 2+ trainers, multiple ordered source files | Manual ordering, same-lesson confirmation, source provenance and continuous handoff |
| D | Static slides, animation, formulas, OS diagrams, code/terminal and long explanations | No cut of narration, slide-reading time, animations, formula/code; long silence is review-only |
| E | Average microphone with fan/background noise | Natural voice, intelligibility, clipping, normalization consistency; identify when re-record is needed |
| F | GPU/NVENC unavailable or deliberately disabled | Actual x264 CPU render, no accidental NVENC claim, acceptable output/QA |

For C, also run a negative control with two unrelated sessions: the operator must not confirm/merge them into a single lecture project.

## 3. Measurement sheet

Complete one row per machine and scenario.

| Measurement | Record |
|---|---|
| Machine | Machine label, Windows edition/build, CPU, RAM, GPU/driver |
| Software | MediaLab commit, Python, FFmpeg, Whisper model, device, encoder actually selected |
| Source | Scenario ID, file count, total duration, resolution/orientation, FPS, codecs, audio streams, total bytes |
| Ingest | Start/end wall-clock, ingest duration, errors/retries, skipped items |
| Transcription | Model-load time, transcription wall-clock, source audio minutes, language, chunk count, retries |
| Resources | Peak system RAM, peak process RAM, peak VRAM, CPU/GPU utilization, free disk before/after |
| Workspace | Project size before/after ingest, analyze, render and package; temporary files remaining |
| Render | Start/end, render duration, output codec/profile/resolution, encoder, QA result |
| Review | Transcript edits, cut decisions, subtitle corrections, privacy edits, manual interventions |
| Playback | Windows player result, Android/iOS result, audio/subtitle sync, dropped frames or decode issues |
| Sign-off | Trainer/academic reviewer, media operator, consent/rights check, date and decision |

**No estimate fields:** enter measured values or `NOT MEASURED`. Never fill RAM/VRAM or time with guessed numbers.

## 4. Quality measurements

### Silence and edit decisions

For every generated edit proposal reviewed in the pilot, label it as:
- `KEEP_REQUIRED`: narration, slide reading, formula solving, animation, instruction or intentional pause.
- `SAFE_TO_CUT`: genuinely unnecessary gap/duplicate/technical interruption, approved by the reviewer.
- `FAST_WITHOUT_AUDIO`: permitted only when no meaningful speech is lost and the reviewer accepts missing audio.
- `REVIEW_UNCERTAIN`: e.g. suspected Teams disconnect.

Report:
- False-positive cut rate = proposals classified by the system as cut/fast but labelled `KEEP_REQUIRED`, divided by all cut/fast proposals reviewed.
- False-negative rate = `SAFE_TO_CUT` intervals the system did not surface, divided by all `SAFE_TO_CUT` intervals manually annotated.
- Count and timestamp each event; do not report a percentage without its denominator.

### Vietnamese transcript and subtitles

- Manually prepare a reference transcript for a representative 3–5 minute excerpt per scenario, including technical terminology, English names, numbers, formula labels and proper names.
- Normalize whitespace consistently. Record WER/CER separately if the team uses a Vietnamese-aware tokenizer; also count technical-term errors independently.
- Check subtitle start/end against audible word boundaries; record mean and maximum timing offset from reviewed reference timestamps.
- Distinguish ASR timestamp estimates from captions a human has reviewed. No caption is `verified` merely because QA passed.
- Verify Vietnamese diacritics, punctuation, line breaks, maximum reading speed and safe-zone placement on mobile.

### Slide, audio and clip quality

- Slide readability: review formulas, diagrams, tables, code and terminal at native output resolution and at normal phone viewing size. Mark any text that becomes unreadable.
- Audio: compare loudness between Trainer sources; listen for fan noise, pumping, gate artifacts, clipped consonants, missing starts/ends and changes in room tone.
- A/V: inspect stream start/duration deltas and perform perceptual sync check with speech/mouth/slide cue; metadata checks alone do not prove perceptual sync.
- Shorts: check independent context, sentence opening/conclusion, complete formula/solution, title and subtitle legibility, 9:16 padding, decode, black frames and audio.
- Playback: test Windows and at least one current mobile device; note player, OS and any issue.

## 5. Pass / hold criteria

A scenario is **PASS** only when:
1. Ingest includes all intended sources, no unrelated session is silently merged, source files remain intact and stream warnings are understood.
2. Output ratio matches the approved profile; all content is fitted without unintended crop.
3. Full MP4 decodes and plays; output duration, video/audio streams and aspect ratio match the accepted profile.
4. No narration, required slide-reading time, animation, formula, code or conclusion is silently removed.
5. Subtitles are readable and human-reviewed for Vietnamese terms/timing; no ASR output is labelled verified automatically.
6. Audio is intelligible and natural enough for the lesson; any severe recording issue is returned for re-record rather than “repaired” by marketing claims.
7. Any Shorts created pass individual QA and academic review; no clip is auto-published.
8. The Trainer and Media Operator sign off the result and checklist.

Mark **HOLD** when evidence is missing, a quality check fails, or a reviewer cannot confidently verify an academic segment. Do not average away a failed critical scenario.

## 6. Synthetic coverage vs real acceptance

Synthetic FFmpeg fixtures are appropriate for orientation, padding/no-crop, stream presence, basic timing and pipeline contracts. They do not validate:
- Real slide text readability, animation semantics, classroom microphone quality or fan noise.
- Vietnamese ASR correctness for a specific course/lecturer.
- Teams reconnect behavior, human understanding of a formula or whether a cut breaks an explanation.
- Windows font availability, local GPU driver, actual NVENC/VRAM, mobile playback and operator usability.

Until scenarios A–F are executed and signed off on a real Windows machine, **real-world acceptance remains PENDING**.
