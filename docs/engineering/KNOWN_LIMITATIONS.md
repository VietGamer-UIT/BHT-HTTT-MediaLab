# MediaLab — Known Limitations

**Last reviewed:** 2026-12-11. Applies to Phase 3A/3B/4A code inspected on Phase 4A head and Phase 4B changes pending CI.

## Runtime and platform
- No Windows 10/11 + RTX 4060 end-to-end render is verified in this handoff.
- Hosted CI is Ubuntu; it does not prove CUDA, NVENC, Windows font fallback, local Piper or real BHT asset behavior.
- FFmpeg x264 fallback requires working FFmpeg and an available encoder. NVIDIA hardware does not guarantee NVENC works.
- Whisper/Piper quality and memory use depend on model, device, audio and Vietnamese technical vocabulary. Current lecture analyzer defaults to heavy `large-v3-turbo`. Missing Whisper/face models now fail closed instead of silently downloading; use `doctor --download-models` explicitly.
- Smaller Whisper models reduce resource use but may lower Vietnamese terminology accuracy.

## Media foundation (Phase 3A)
- PDF support is text-layer extraction/inspection, not OCR. Scan-only PDFs need external OCR or manual text.
- Transcription is optional in the media foundation; lecture editing uses the configured local Whisper model.
- Subtitle timing is provider/segment based; exact word alignment/confidence is not guaranteed.
- Interrupted jobs preserve last manifest/checkpoint, but automatic resume is not implemented for every stage. The standard lecture CLI currently requires a local Whisper model for its analyze stage; no-model machines can use ingestion/inspection APIs and BHT Explainer with supplied script/audio or silent mode, but cannot complete the normal lecture edit workflow.
- Optional Pillow/pypdf/provider dependencies affect metadata completeness.

## Editing and rendering (Phase 3B)
- Talking-head, lecture and Clip Factory are Beta; hybrid event is Prototype/Beta pending real multi-source acceptance.
- Multiple camera sources are assembled in order; synchronized multicamera editing is not implemented.
- Detached audio tracks are not a general supported workflow.
- Edit proposals use deterministic heuristics; confidence is not calibrated probability. Human review is mandatory.
- Privacy masking is assistive, not guaranteed anonymization; review the full video.
- Clip Factory quality depends on transcript timestamps and clip boundary review.
- Thumbnail ranking is advisory. Render interruption recovery is not a universal resumable transaction.

## BHT Explainer (Phase 4A)
- Input is structured UTF-8 lesson JSON; not an autonomous research/document-to-script product.
- Current BHT adapter supports Remotion only.
- Bar/line charts reject negative values; line x-axis labels are numeric positions; table/flow use text-card fallback.
- Narration supports supplied audio, local Vietnamese Piper or silent. Missing Piper blocks that mode; no English/paid fallback.
- Captions are estimated from script/audio duration; there is no forced alignment or exact word-level sync.
- Machine QA `needs_review` is not academic correctness or publish approval.

## Integration/governance
- the repository audit document (not present on the inspected branch) is absent on the inspected branch; Phase 4B records a source-tree review instead.
- Phase 2/3/4A exist as separate branches/PRs and are not all merged to `main`; respect stacked PR bases.
- YAML stability labels are metadata, not acceptance evidence.
- Phase 4A full CI skipped opt-in HyperFrames QA/render and live API tests; four stock-source adapter tests lacked optional `bs4`.
- Academic Assistant, RAG, automatic OCR, forced alignment, multicamera sync and auto-publication are not included.
