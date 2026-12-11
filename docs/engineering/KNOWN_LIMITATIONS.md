# MediaLab — Known Limitations

**Last reviewed:** 2026-12-11.
**Main inspected:** `60c8e480aa332a1da2081b22a94adfcfc95b766b`.
**Baseline CI:** run [48791816098](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48791816098), Success.
**Phase 5 candidate:** PRs #13–#17 are stacked and remain unmerged. Handover/docs PR #20 is stacked on #17; its exact head CI passed (3,190 passed, 17 skipped, 14 subtests). See [Final Test Report](FINAL_TEST_REPORT.md).

## Release status

- Phase 2, 3A, 3B, 4A and 4B are present on `main`; Phase 4B PR #11 is merged.
- Phase 5A (#13) and 5B (#14) have successful CI on their candidate heads.
- Phase 5C (#15) and 5D (#16) have successful CI on their candidate heads.
- Phase 5E (#17) has successful CI on its exact candidate head.
- Trainer/Operator handover and A–F pilot documentation are included in PR #20: `docs/TRAINER_QUICKSTART_BHT.md`, `docs/MEDIALAB_OPERATOR_GUIDE.md` and `docs/engineering/PHASE_5_PILOT_ACCEPTANCE.md`. PR #20 exact-head CI passed (3,190 passed, 17 skipped, 14 subtests); repository-owner review/approval remains pending and CI does not constitute production sign-off.
- No Phase 5 PR has been merged into `main`. A passing branch CI does not mean the branch is approved or deployed.

## Runtime and platform

- No Windows 10/11 + RTX 4060 end-to-end render is verified in this handoff.
- Hosted CI is Ubuntu; it does not prove CUDA, NVENC, Windows font fallback, local Piper, phone readability or real BHT asset behavior.
- NVENC is used only if the runtime encoder probe actually succeeds. GPU presence alone is not evidence. The x264 CPU fallback exists, but its performance on each BHT workstation is not benchmarked here.
- The lecture analyzer defaults to Whisper `large-v3-turbo`, which can be resource intensive. The setup script does not silently download that model or CUDA libraries. Missing models fail closed; downloads require an explicit technical/operator decision.
- Smaller Whisper models may use fewer resources but can lower Vietnamese technical-term accuracy. Do not select a model solely from a guessed RAM/VRAM requirement.
- No real benchmark of peak RAM/VRAM, disk use, ingest, transcription or render duration has been run for Phase 5.

## Media foundation and long-form workflow

- PDF support is text-layer extraction/inspection, not OCR. Scan-only PDFs need manual text or a separately approved OCR workflow.
- Transcription is local faster-whisper. Word timestamps are ASR estimates; they are not forced-aligned, calibrated truth or human-verified captions.
- The long-form candidate records codec, frame rate, audio codec/sample rate/channel count and missing-audio state. The lecture workflow blocks selected video sources without an audio stream; it does not synchronize detached audio.
- Multiple video sources are concatenated in the operator-selected order, not synchronized as multicamera footage. Candidate code requires explicit confirmation that selected videos belong to the same lesson/chapter; unrelated sessions must not be joined.
- Original source files are preserved. Project artifacts/manifests are local; workspace backup/restore and general interrupted-job recovery are not fully automated.
- Transcription chunks are checkpointed, but this is not a universal resumable transaction for every stage. A failed render may need to be rerun from a valid artifact checkpoint.
- Mixed-orientation Auto selection, duration weighting and no-crop fit/pad metadata are in Phase 5A candidate PR #13, not yet on `main`.

## Editing and educational slide preservation

- Talking-head, lecture and Clip Factory remain Beta; hybrid event remains Prototype/Beta pending real multi-source acceptance.
- Silence detection/edit proposals are deterministic heuristics; confidence is not calibrated probability. Human review is mandatory.
- In slide mode, static slide reading time and visual animation are kept by default. The Phase 5C candidate sends long silent spans to review with timeline action `keep`; a suspected Teams disconnect still needs a human decision.
- Synthetic media fixtures cannot prove a human can read every formula, chart, code block or small label in a real lesson.
- Speeding up a segment retains picture but **does not retain audio from the accelerated segment** under the current renderer behavior.
- Privacy masking is assistive, not guaranteed anonymization. Review the full output for names, chats, faces, student IDs and notifications.

## Audio and subtitles

- Existing cleanup uses filtering/compression/normalization and has an FFmpeg fallback. These operations can reduce moderate noise; they cannot restore severely clipped, distorted, distant or missing speech.
- Phase 5D candidate QA checks decoded PCM near-full-scale samples and stream start/duration metadata. These are warning signals, not a perceptual lip-sync measurement or proof the microphone sounds natural.
- Subtitle glossary uses exact configured aliases. Uncertain words are not safely inferable from glossary rules.
- Caption timestamps originate from Whisper word timestamps and are labelled estimated/not human-verified in the candidate artifacts. A forced aligner has not been added because its resource/performance benefit has not been established for weak machines.
- Vietnamese names, numbers, diacritics, punctuation, formula notation and technical English terms still require human review.

## Short-form workflow

- Clip Factory keeps its existing rule-based keyword and timeline-continuity proposals. It is not semantic understanding and cannot guarantee a clip has independent meaning.
- The Phase 5E candidate skips automated proposals when transcript confidence evidence is insufficient; the Operator must choose clip points manually.
- Candidate 9:16 rendering uses a contained source frame with reserved title/subtitle safe zones and no crop. Actual smartphone readability remains a human acceptance test.
- Per-clip automated checks cover duration, resolution, stream-duration delta, subtitle source, decode, black intervals and sentence boundary hints when transcript data is available. They cannot determine whether a formula or conclusion is conceptually complete.

## BHT Explainer

- Input is structured UTF-8 lesson JSON; this is not an autonomous research/document-to-script product.
- Current BHT adapter supports Remotion only.
- Bar/line charts reject negative values; line x-axis labels are numeric positions; table/flow use text-card fallback.
- Narration supports supplied audio, local Vietnamese Piper or silent. Missing Piper blocks that mode; no English/paid fallback is required.
- Captions are estimated from script/audio duration; there is no forced alignment or exact word-level sync.
- Machine QA `needs_review` is not academic correctness or publish approval.

## Integration, governance and omitted features

- The repository audit document described in the old Phase 4B note was not present in that inspected tree; Phase 4B recorded a direct source-tree review instead.
- YAML stability labels are metadata, not acceptance evidence.
- Main baseline CI skips opt-in HyperFrames/live API tests and four stock-source adapter tests lacking optional `bs4`; see the exact skip detail in [Final Test Report](FINAL_TEST_REPORT.md).
- Academic Assistant, RAG, automatic OCR, forced alignment, multicamera synchronization, general detached-audio sync, cloud rendering and automatic publication are not included.
- No automatic upload to YouTube, Facebook or TikTok occurs.

## Required before Production

Complete the Phase 5 pilot scenarios A–F on a real Windows workstation; record measured timing/RAM/VRAM/storage/encoder outcomes; test Windows and mobile playback; obtain Trainer, academic reviewer and Media Operator sign-off; resolve every critical QA issue; and merge only after CI and repository-owner approval.
