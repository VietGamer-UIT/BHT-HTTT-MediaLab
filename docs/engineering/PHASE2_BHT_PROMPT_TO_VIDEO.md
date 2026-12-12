# Phase 2 — BHT local prompt-to-video and review workflow

## Scope and invariants

This phase adds a local-first authoring path on top of the existing BHT Explainer lesson schema and Remotion renderer. It does not replace the existing lecture-edit workflow. No file under lecture/ is changed by this feature.

The pipeline does not upload documents, call hosted LLM/TTS APIs, install models, or publish videos. An Ollama model, WhisperX alignment model, Tesseract traineddata, Vietnamese Piper voice and FFmpeg binary must already be installed locally. Prompt intake defaults to the BHT brand profile's local Vietnamese Piper voice; it fails closed when that voice is absent. Use --voice-mode silent only when a no-narration video is intended. Local LLM output is always a draft. Human approval is required before rendering; a separate final review is required before an export bundle can be marked publication-ready.

## Prompt and document intake

Run from the repository root:

    python -m tools.video.bht_prompt_to_video --prompt "Giải thích chủ đề cần dạy" --input "D:\BHT\lesson.pdf" --input "D:\BHT\slides.pptx" --output "D:\BHT\output\lesson.mp4" --artifacts-dir "D:\BHT\output\artifacts"

Supported text-bearing formats are inherited from lecture.ingest: PDF text layers, DOCX/DOCM, PPTX/PPTM, ODT, TXT, Markdown, RST, TeX, CSV/TSV, JSON, YAML, SRT/VTT, RTF and HTML. The intake stores document title and page/slide locator where available. Original documents are not copied into generated artifacts or export bundles.

Scanned PDF and image OCR is opt-in:

    python -m tools.video.bht_prompt_to_video --input "D:\BHT\scanned.pdf" --ocr --output "D:\BHT\output\lesson.mp4" --artifacts-dir "D:\BHT\output\artifacts"

OCR uses an already-installed Tesseract with Vietnamese and/or English traineddata. PDF OCR additionally requires already-installed Poppler pdftoppm and is capped at the first ten pages. No binary or OCR model is downloaded. If OCR is unavailable, the intake records a warning and stops rather than silently inventing text.

The intake artifact records extracted text, source IDs, locators, clipping warnings, and local-only processing metadata. Text is capped at 120,000 characters per intake and each file at 64 MiB.

## Optional local Ollama drafting

To ask an already-running Ollama instance to create a Vietnamese lesson draft:

    python -m tools.video.bht_prompt_to_video --prompt "..." --input "D:\BHT\lesson.pdf" --use-ollama --ollama-model qwen3:4b --output "D:\BHT\output\lesson.mp4" --artifacts-dir "D:\BHT\output\artifacts" --voice-mode local_piper

Only HTTP loopback endpoints (127.0.0.1, localhost or ::1) are accepted. The specified model must already appear in Ollama /api/tags. There is no ollama pull, remote endpoint, or cloud fallback. The generated lesson is validated against the BHT JSON schema and source IDs not supplied by intake are rejected. Generated narration defaults to the configured local Vietnamese Piper voice; choose --voice-mode silent only when narration is intentionally omitted. Inferred claims remain ai_inference with a review note; source claims are not automatically upgraded to verified facts.

Without --use-ollama, the command creates a source-linked outline scaffold. That scaffold is intentionally not represented as complete narration; a human editor must improve it.

## Worked-example engines

The lesson schema now accepts these deterministic types:

- network_delay: existing Decimal-based Network Delay calculator with explicit units, assumptions, intermediate values and reverse checks.
- paging: FIFO, OPT and LRU page replacement with per-reference frame state, hit/fault counts and comparison.
- bankers: Need matrix, safety algorithm, safe sequence, and optional resource-request simulation. A request is granted only when it is within Need/Available and the resulting state remains safe.

Algorithm results are computed in Python and passed unchanged to the BHT Remotion visualizer. The visualizer does not reimplement the algorithm. Inputs have bounded sizes and reject booleans, malformed dimensions and unsupported algorithms. Results are derived calculations, not externally verified facts; calculation approval remains a separate human gate.

A no-narration deliverable can opt out explicitly with --voice-mode silent. Piper selection never falls back to English or a cloud TTS provider; install the configured vi_VN voice locally first.

## Subtitle alignment

Captions start with estimated script timing. If narration audio is present and WhisperX plus a cached Vietnamese alignment model are already installed, the pipeline tries offline word alignment on CPU. Hugging Face offline flags are set before WhisperX is imported. If the local aligner is absent, uncached or returns insufficient word coverage, the pipeline keeps the estimated captions and records the reason.

Use --require-forced-alignment to fail preparation instead of accepting estimates. Forced alignment is still not proofreading: the final reviewer must listen to the audio and correct Vietnamese wording/timing.

## Human review

Open the local review page against the generated lesson:

    python -m tools.video.bht_review_server --lesson "D:\BHT\output\artifacts\lesson.json" --artifacts-dir "D:\BHT\output\artifacts"

The server binds only to 127.0.0.1. A named reviewer must separately approve the script and, where applicable, calculations. The pipeline's existing render gate continues to block draft or changes-requested lessons.

After approval, render using the reviewed artifact:

    python -m tools.video.bht_explainer_pipeline "D:\BHT\output\artifacts\lesson.json" --output "D:\BHT\output\lesson.mp4" --artifacts-dir "D:\BHT\output\artifacts" --render-runtime remotion --render

The same page exposes a final-review checklist after the MP4 exists. The final reviewer must confirm script accuracy, calculations, terms, narration, subtitles, full visual watch-through, and source/permission review. The review API rejects incomplete checklists and rejects final approval when machine QA has failed.

## QA and export

The existing renderer path still runs FFprobe and a full FFmpeg decode, checks resolution, output duration, audio presence/duration, SRT structure and subtitle bounds. Render QA is machine evidence, not academic or editorial approval.

Create a local hand-off bundle:

    python -m tools.video.bht_export --artifacts-dir "D:\BHT\output\artifacts" --video "D:\BHT\output\lesson.mp4"

The bundle contains MP4, thumbnail, lesson, source registry/facts, calculations, scene plan, captions, SRT, QA, job manifest, final-review state, metadata, README and a SHA-256 inventory. Source documents are not copied. It never uploads or publishes. Status remains awaiting_human_review unless final review is approved and all machine checks are clear.

## Windows render pilot

    python scripts/bht_render_pilot.py

The pilot renders the synthetic Network Delay lesson on the installed Remotion/FFmpeg runtime and runs the same machine QA and export builder. It writes a pilot-report.json containing platform, CPU, render time, output size, machine QA and an optional NVIDIA/NVENC smoke-test result. The synthetic CI approval is confined to that fixture and does not approve a real BHT lesson.

The Windows CI job executes the CPU render. Hosted Windows runners may not expose an NVIDIA GPU; in that case GPU is explicitly recorded as unavailable rather than reported as passed. A GPU result is meaningful only when the runner exposes NVIDIA hardware and FFmpeg's h264_nvenc encoder. The team's actual local GPU model still needs a manual on-device run.

## Explicit limitations

- Remotion is the supported BHT Explainer render runtime in this release. The pipeline does not silently switch to HyperFrames or FFmpeg.
- OCR currently processes at most ten pages of a scanned PDF per run.
- Local Ollama quality and hallucination risk depend on the model and source pack; reviewers must verify claims, calculations and citations.
- WhisperX alignment is optional and only works with a locally cached compatible Vietnamese alignment model.
- CI validates a synthetic lesson. It cannot replace a BHT subject-matter review or a real device watch-through.
- No automatic YouTube/TikTok upload, sharing, or publication is implemented.
