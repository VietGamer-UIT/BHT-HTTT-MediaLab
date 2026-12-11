"""Deterministic, local-first media intake and optional transcription pipeline."""
from __future__ import annotations

import importlib.util
import json
import logging
import math
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from lecture.job_manifest import new_manifest, safe_artifact_path, save_manifest
from lecture.media_inspection import inspect_input

LOGGER = logging.getLogger(__name__)


def _has_faster_whisper() -> bool:
    """Check the optional local ASR dependency without importing or downloading a model."""
    try:
        return importlib.util.find_spec("faster_whisper") is not None
    except (ImportError, ValueError):
        return False


def _timestamp(seconds: float, separator: str) -> str:
    total_ms = round(seconds * 1000)
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}".replace(",", separator)


def write_subtitles(segments: list[dict[str, Any]], path: Path, *, fmt: str) -> None:
    """Write segment-level SRT/VTT without inventing or estimating timestamps."""
    if fmt not in {"srt", "vtt"}:
        raise ValueError("Subtitle format must be 'srt' or 'vtt'.")
    lines = ["WEBVTT", ""] if fmt == "vtt" else []
    for index, segment in enumerate(segments, 1):
        try:
            start, end = float(segment["start"]), float(segment["end"])
            text = str(segment.get("text", "")).strip()
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Invalid transcript segment at index {index}.") from exc
        if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start or not text:
            raise ValueError(f"Invalid transcript timing/text at segment {index}.")
        start_stamp = _timestamp(start, ".")
        end_stamp = _timestamp(end, ".")
        if fmt == "srt":
            lines.extend([str(index), f"{start_stamp.replace('.', ',')} --> {end_stamp.replace('.', ',')}", text, ""])
        else:
            lines.extend([f"{start_stamp} --> {end_stamp}", text, ""])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8-sig" if fmt == "srt" else "utf-8")


def _transcribe_child(
    source: Path,
    output_dir: Path,
    timeout: float,
    language: str,
    script_text: str = "",
    diarize: bool = False,
) -> dict[str, Any]:
    """Run the existing provider in a killable child process to enforce timeout."""
    code = (
        "import json,sys; "
        "from tools.analysis.transcriber import Transcriber; "
        "from lecture.glossary import glossary_hotwords; "
        "p=json.load(sys.stdin); "
        "h=glossary_hotwords(script_text=p.get('script_text','')); "
        "r=Transcriber().execute({'input_path':p['source'],'output_dir':p['output_dir'],"
        "'language':p['language'],'model_size':'base','diarize':p.get('diarize',False),'hotwords':h}); "
        "print(json.dumps({'success':r.success,'data':r.data,'error':r.error},ensure_ascii=False,default=str))"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        input=json.dumps({
            "source": str(source),
            "output_dir": str(output_dir),
            "language": language,
            "script_text": script_text,
            "diarize": diarize,
        }, ensure_ascii=False),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=timeout,
        cwd=Path(__file__).resolve().parents[1],
        check=False,
    )
    if proc.returncode:
        raise RuntimeError((proc.stderr or proc.stdout or "Transcription worker failed.")[-1500:])
    try:
        result = json.loads(proc.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError) as exc:
        raise RuntimeError("Transcription worker returned invalid output.") from exc
    if not result.get("success"):
        raise RuntimeError(result.get("error") or "Transcription provider failed.")
    data = result.get("data") or {}
    if not isinstance(data, dict) or not isinstance(data.get("segments", []), list):
        raise RuntimeError("Transcription provider returned an invalid segment payload.")
    return data


def run_media_job(
    inputs: list[str | Path],
    job_dir: str | Path,
    *,
    transcribe: bool = False,
    transcription_timeout: float = 1800.0,
    ffprobe_timeout: float = 20.0,
    language: str = "vi",
    diarize: bool = False,
) -> dict[str, Any]:
    """Process each input independently and persist atomic progress/status updates."""
    if not inputs:
        raise ValueError("At least one input file is required.")
    if transcription_timeout <= 0 or ffprobe_timeout <= 0:
        raise ValueError("Timeout values must be positive.")
    if not language or not language.strip():
        raise ValueError("Transcription language must be a non-empty language code.")
    root = Path(job_dir).resolve()
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        raise FileExistsError(f"Job directory is not empty or is not a directory: {root}")

    manifest = new_manifest([str(item) for item in inputs])
    LOGGER.info("Starting media job %s with %d inputs", manifest["job_id"], len(inputs))
    manifest["status"] = "running"
    manifest["ingestion"]["status"] = "completed"
    manifest["stages"]["ingest"] = {"status": "completed"}
    manifest["tool_versions"]["python"] = sys.version.split()[0]
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        try:
            version = subprocess.run(
                [ffprobe, "-version"], capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=5, check=False,
            )
            manifest["tool_versions"]["ffprobe"] = (version.stdout.splitlines() or [""])[0]
        except (OSError, subprocess.TimeoutExpired):
            manifest["warnings"].append({"message": "Could not determine ffprobe version."})

    manifest["inspection"]["status"] = "running"
    save_manifest(root, manifest)
    transcript_dir = safe_artifact_path(root, "transcripts")
    transcript_dir.mkdir(parents=True, exist_ok=True)
    any_ok = False
    script_context_parts: list[str] = []

    for index, raw in enumerate(inputs):
        # Resolve once so the subprocess worker uses the same source path even though\n        # its working directory is the repository root.\n        path = Path(raw).expanduser().resolve()\n        result = inspect_input(path, timeout=ffprobe_timeout)
        document_text = result.pop("document_text", None)
        manifest["inspection"]["results"].append(result)
        manifest["input_files"][index]["status"] = result["status"]
        if result["status"] == "ok":
            any_ok = True
        else:
            manifest["errors"].extend(
                {"input": str(path), "message": error} for error in result["errors"]
            )
        manifest["warnings"].extend(
            {"input": str(path), "message": warning} for warning in result["warnings"]
        )
        if document_text is not None:
            script_context_parts.append(document_text)
            doc_path = safe_artifact_path(root, f"documents/{index:03d}-{path.stem}.txt")
            doc_path.parent.mkdir(parents=True, exist_ok=True)
            doc_path.write_text(document_text, encoding="utf-8")
            manifest["artifacts"].append({
                "path": doc_path.relative_to(root).as_posix(), "type": "document_text"
            })
        save_manifest(root, manifest)

    manifest["inspection"]["status"] = "completed" if any_ok else "failed"
    manifest["stages"]["inspect"] = {"status": manifest["inspection"]["status"]}

    has_transcribable_inputs = any(
        item["status"] == "ok"
        and item["kind"] in {"audio", "video"}
        and item["metadata"].get("audio_streams")
        for item in manifest["inspection"]["results"]
    )
    if transcribe:
        manifest["transcription"]["language"] = language
        manifest["transcription"]["diarization_requested"] = diarize
    if transcribe and has_transcribable_inputs and not _has_faster_whisper():
        manifest["transcription"]["status"] = "failed"
        manifest["stages"]["transcribe"] = {"status": "failed"}
        manifest["errors"].append({
            "stage": "transcribe",
            "message": "faster-whisper is not installed; install the optional local transcription dependency before retrying.",
        })
        LOGGER.warning("Media job %s: local transcription dependency is unavailable", manifest["job_id"])

    if transcribe and (not has_transcribable_inputs or _has_faster_whisper()):
        manifest["transcription"]["status"] = "running"
        manifest["stages"]["transcribe"] = {"status": "running"}
        script_context = "\n".join(script_context_parts)
        for index, result in enumerate(manifest["inspection"]["results"]):
            if result["status"] != "ok" or result["kind"] not in {"audio", "video"}:
                continue
            if not result["metadata"].get("audio_streams"):
                manifest["warnings"].append({
                    "input": result["path"], "message": "Transcription skipped: no audio stream."
                })
                manifest["transcription"].setdefault("results", []).append({
                    "input": result["path"], "status": "skipped_no_audio",
                })
                save_manifest(root, manifest)
                continue
            try:
                started = time.monotonic()
                with tempfile.TemporaryDirectory(prefix=f"worker-{index:03d}-", dir=transcript_dir) as worker:
                    data = _transcribe_child(
                        Path(result["path"]), Path(worker), transcription_timeout,
                        language, script_context, diarize,
                    )
                stem = f"{index:03d}-" + Path(result["path"]).stem
                json_path = safe_artifact_path(root, f"transcripts/{stem}.json")
                json_path.write_text(json.dumps({
                    **data,
                    "timestamp_provenance": "provider_generated",
                    "language_requested": language,
                    "glossary_applied": False,
                    "review_required": True,
                }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                segments = data.get("segments") or []
                srt = safe_artifact_path(root, f"transcripts/{stem}.srt")
                vtt = safe_artifact_path(root, f"transcripts/{stem}.vtt")
                write_subtitles(segments, srt, fmt="srt")
                write_subtitles(segments, vtt, fmt="vtt")
                for artifact in (json_path, srt, vtt):
                    manifest["artifacts"].append({
                        "path": artifact.relative_to(root).as_posix(),
                        "type": "transcript" if artifact.suffix == ".json" else "subtitle",
                    })
                manifest["transcription"]["artifacts"].extend(
                    artifact.relative_to(root).as_posix() for artifact in (json_path, srt, vtt)
                )
                speaker_available = any(
                    "speaker" in segment or "speaker_id" in segment for segment in segments
                )
                if diarize and not speaker_available:
                    manifest["warnings"].append({
                        "input": result["path"],
                        "message": "Diarization was requested but the provider returned no speaker labels; none were inferred.",
                    })
                manifest["transcription"].setdefault("results", []).append({
                    "input": result["path"], "status": "completed",
                    "duration_seconds": round(time.monotonic() - started, 2),
                    "timestamp_provenance": "provider_generated",
                    "word_timestamps_available": bool(data.get("word_timestamps")),
                    "speaker_information_available": speaker_available,
                })
            except subprocess.TimeoutExpired:
                manifest["errors"].append({"input": result["path"], "message": "Transcription timed out."})
                manifest["transcription"].setdefault("results", []).append({
                    "input": result["path"], "status": "timeout"
                })
            except Exception as exc:
                LOGGER.exception("Transcription failed for one input")
                manifest["errors"].append({
                    "input": result["path"], "message": f"{type(exc).__name__}: {exc}"
                })
                manifest["transcription"].setdefault("results", []).append({
                    "input": result["path"], "status": "failed"
                })
            save_manifest(root, manifest)

        statuses = [item["status"] for item in manifest["transcription"].get("results", [])]
        completed = statuses.count("completed")
        failed = sum(status in {"failed", "timeout"} for status in statuses)
        skipped = sum(status.startswith("skipped") for status in statuses)
        manifest["transcription"]["status"] = (
            "skipped" if not statuses or (skipped == len(statuses))
            else "completed" if completed and not failed and not skipped
            else "partial" if completed else "failed"
        )
        manifest["stages"]["transcribe"] = {"status": manifest["transcription"]["status"]}

    LOGGER.info("Media job %s: inspected %d inputs; %d valid", manifest["job_id"], len(inputs), sum(item["status"] == "ok" for item in manifest["inspection"]["results"]))
    manifest["stages"]["normalize_artifacts"] = {"status": "completed"}
    manifest["stages"]["validate"] = {"status": "completed"}
    manifest["status"] = (
        "completed" if any_ok and not manifest["errors"]
        else "partial" if any_ok else "failed"
    )
    save_manifest(root, manifest)
    LOGGER.info("Finished media job %s with status %s", manifest["job_id"], manifest["status"])
    return manifest
