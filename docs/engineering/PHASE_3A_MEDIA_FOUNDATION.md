# Phase 3A — Media Foundation & Ingestion Pipeline

**Status:** implementation branch; runtime and CI verification pending.  
**Scope:** local input ingestion, read-only inspection, optional transcription, normalized transcript/subtitle artifacts and job manifest. Intelligent editing/render composition remains out of scope.

## Supported inputs

| Class | Extensions | Handling |
|---|---|---|
| Video | MP4, MOV, MKV, WEBM | FFprobe stream/container inspection |
| Audio | WAV, MP3, M4A | FFprobe stream/container inspection |
| Image | PNG, JPG, JPEG, WEBP | Pillow metadata when installed |
| Documents | PPTX, PDF, DOCX, TXT, MD, SRT, VTT | Existing lecture document extraction remains authoritative; PDF text-layer check only |

A file is not considered valid solely because its extension is supported. Existence, regular-file status, nonzero size and read access are checked. Unsupported formats receive an explicit per-file error. PDF pages without extractable text are reported as scan/image-only; OCR is not invoked.

## Workflow

1. **Ingest:** accept an explicit list of file paths. Source files are opened read-only.
2. **Inspect:** FFprobe extracts container and stream metadata for audio/video; Pillow is optional for image dimensions. Per-file failures do not stop the batch.
3. **Transcribe (opt-in):** the pipeline checks whether `faster-whisper` is installed before starting any worker. The existing `tools.analysis.transcriber.Transcriber` is called in a killable subprocess, CPU-first behavior is inherited from the provider, and the default requested language is Vietnamese (`vi`). A missing provider is recorded as a clear job error; no dependency or model is installed automatically. Relative input paths are resolved before the subprocess starts so its repository working directory cannot change which file is read.
4. **Normalize artifacts:** transcript JSON plus SRT/VTT are written UTF-8; SRT uses a UTF-8 BOM for common editor compatibility. Timestamp provenance is labelled `provider_generated`; speaker and word timestamps are reported only when actually returned.
5. **Validate:** manifest paths and transcript timing are validated before the job is marked completed/partial/failed.
6. **Save manifest:** `manifest.json` is atomically replaced inside the job workspace after each inspection result and transcription item, as well as at stage boundaries. A process interruption therefore preserves the last completed item and leaves the active job marked `running`.

## Manifest and artifacts

The manifest records job ID, inputs, per-input inspection results, ingestion/inspection/transcription states, artifact-relative paths, warnings, errors and stage statuses. Artifact paths must be relative and may not traverse outside the job directory. No credentials are persisted.

Example workspace:

```text
<job-dir>/
  manifest.json
  transcripts/
    <input-stem>.json
    <input-stem>.srt
    <input-stem>.vtt
```

Transcript JSON retains provider data and records `timestamp_provenance`, requested language and whether glossary normalization was applied. No uncertain ASR phrase is silently corrected. Human review remains required. The existing BHT glossary supplies restrained exact canonical-term hotwords when the batch includes extracted script/document text. It does not rewrite ASR output; uncertain phrases remain unchanged and require human review.

## Dependencies and execution

Development/test setup and focused verification:

```bash
make install-dev
python -m pytest -q tests/lecture/test_media_foundation.py
```

The synthetic FFmpeg tests run when both `ffmpeg` and `ffprobe` are available; otherwise those integration tests are skipped. Basic document/image intake does not require a transcription model. For the existing local faster-whisper provider, install the repository's lecture dependency set (`pip install -r requirements-lecture.txt`) and ensure the model is available before opting into transcription. The provider may fetch its model on first use; no model download is initiated by ingestion or inspection.

- Python standard library for orchestration, filesystem safety and subprocess management.
- ffprobe for audio/video metadata; FFmpeg plus ffprobe are used by the synthetic media integration tests.
- Pillow for image metadata (optional).
- Existing faster-whisper provider and its installed local model for transcription (opt-in).
- Existing pypdf for PDF text-layer inspection (optional).

No GPU is required for ingestion/inspection or the provider CPU fallback. No new heavy dependency or OCR engine is added by Phase 3A.

Python API:

```python
from lecture.media_pipeline import run_media_job

manifest = run_media_job(
    ["footage.mp4", "slides.pptx", "voice.wav", "script.docx"],
    "projects/media-job-001",
    transcribe=False,
)
```

Set `transcribe=True` to invoke local transcription. `transcription_timeout` and `ffprobe_timeout` bound external processes. Set `diarize=True` only when the optional WhisperX/pyannote environment and required `HF_TOKEN` are configured; speaker labels are never fabricated. Configure application logging at the caller (for example, `logging.basicConfig(level=logging.INFO)`); this module uses the standard `lecture` logger namespace and emits job lifecycle events without logging transcript text or source paths. Python and ffprobe versions are recorded when available.

## Error handling and recovery

Each input is inspected independently. Missing files, empty files, corrupt media, missing streams, absent ffprobe and timeout are represented as per-input errors/warnings. The manifest is saved before and during batch inspection so a failed later item does not erase earlier results. A process interruption leaves the last atomically saved manifest with the job marked `running`; automatic resume is not implemented yet. Re-running creates a new job ID; inspect the prior manifest before starting a replacement job. Source assets are never changed.

## Current limitations

- This foundation does not perform intelligent cutting, silence detection, slide-motion detection, timeline optimization, final composition, thumbnails or automated publishing.
- Image metadata is partial if Pillow is not installed.
- PDF extraction is not a full document-ingestion replacement; scanned PDFs require external OCR/manual text.
- Subtitle timing is segment-level when supplied by faster-whisper; word timestamps and word confidence remain provider-dependent. Speaker IDs are recorded only when actually returned by the provider. No estimated or human-corrected timestamps are generated or tracked by this first cut.
- This first cut does not auto-apply the glossary. It preserves the Vietnamese transcript and exposes review as a required step.
- No real transcription model test or Windows/NVIDIA runtime test is claimed until the relevant environment executes it.


## Verification status

The focused tests in `tests/lecture/test_media_foundation.py` cover format classification, empty/corrupt/missing inputs, UTF-8 Vietnamese subtitles, invalid timestamps, manifest validation and path traversal, multi-input isolation, ffprobe timeout/missing executable, scan-only PDF behavior, optional pypdf behavior, and transcription-worker argument/preflight behavior. The synthetic FFmpeg integration tests are skipped when FFmpeg/ffprobe are unavailable.

**Important:** tests are committed but have not been executed in this connector session. No passing test count, real faster-whisper run, model-quality result, Windows/NVIDIA run or real-footage acceptance is claimed. Run the focused file and the repository CI locally/through GitHub Actions before treating Phase 3A as accepted.
