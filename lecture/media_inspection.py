"""Read-only inspection for MediaLab input assets.

FFprobe is used only for media metadata. Source files are opened read-only and
are never transcoded, moved, renamed, or rewritten by this module.
"""
from __future__ import annotations

import json
import math
import mimetypes
import shutil
import subprocess
from pathlib import Path
from typing import Any

VIDEO = {".mp4", ".mov", ".mkv", ".webm"}
AUDIO = {".wav", ".mp3", ".m4a"}
IMAGE = {".png", ".jpg", ".jpeg", ".webp"}
DOCUMENT = {".pptx", ".pdf", ".docx", ".txt", ".md", ".srt", ".vtt"}
SUPPORTED = VIDEO | AUDIO | IMAGE | DOCUMENT


def classify_input(path: Path) -> str:
    suffix = path.suffix.casefold()
    if suffix in VIDEO:
        return "video"
    if suffix in AUDIO:
        return "audio"
    if suffix in IMAGE:
        return "image"
    if suffix in DOCUMENT:
        return "document"
    return "unsupported"


def _ratio(value: str | None) -> float | None:
    if not value or value in {"0/0", "N/A"}:
        return None
    try:
        numerator, denominator = value.split("/", 1)
        result = float(numerator) / float(denominator)
        return result if math.isfinite(result) and result > 0 else None
    except (ValueError, ZeroDivisionError):
        return None


def _ffprobe(path: Path, timeout: float) -> dict[str, Any]:
    executable = shutil.which("ffprobe")
    if not executable:
        raise RuntimeError("ffprobe is not installed or not on PATH.")
    proc = subprocess.run(
        [executable, "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(path)],
        stdin=subprocess.DEVNULL, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout, check=False,
    )
    if proc.returncode:
        raise ValueError((proc.stderr or "ffprobe could not decode this file.")[-1200:])
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError("ffprobe returned invalid JSON.") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("streams"), list):
        raise ValueError("ffprobe metadata is incomplete.")
    return payload


def inspect_input(value: str | Path, *, timeout: float = 20.0) -> dict[str, Any]:
    """Inspect one input independently; return an error record rather than raising."""
    path = Path(value).expanduser()
    record: dict[str, Any] = {
        "path": str(path), "name": path.name, "kind": classify_input(path),
        "extension": path.suffix.casefold(), "status": "error",
        "metadata": {}, "warnings": [], "errors": [],
    }
    try:
        if not path.exists():
            raise FileNotFoundError("Input file does not exist.")
        if not path.is_file():
            raise ValueError("Input path is not a regular file.")
        size = path.stat().st_size
        record["file_size_bytes"] = size
        if size <= 0:
            raise ValueError("Input file is empty.")
        with path.open("rb") as handle:
            signature = handle.read(16)
        if not signature:
            raise ValueError("Input file is not readable.")
        record["mime_type"] = mimetypes.guess_type(path.name)[0]
        if record["kind"] == "unsupported":
            raise ValueError(f"Unsupported input format: {path.suffix or '(no extension)'}")
        if record["kind"] in {"video", "audio"}:
            data = _ffprobe(path, timeout)
            streams = data["streams"]
            video = [s for s in streams if s.get("codec_type") == "video"]
            audio = [s for s in streams if s.get("codec_type") == "audio"]
            fmt = data.get("format") or {}
            duration_raw = fmt.get("duration")
            try:
                duration = float(duration_raw) if duration_raw not in (None, "N/A") else None
            except (TypeError, ValueError):
                duration = None
            if duration is not None and (not math.isfinite(duration) or duration <= 0):
                duration = None
            if duration is None:
                record["warnings"].append("Duration is missing or invalid.")
            record["metadata"] = {
                "duration_seconds": duration,
                "video_streams": len(video), "audio_streams": len(audio),
                "streams": streams,
                "format_name": fmt.get("format_name"),
                "format_long_name": fmt.get("format_long_name"),
                "bit_rate": fmt.get("bit_rate"),
            }
            if not video and record["kind"] == "video":
                record["warnings"].append("No video stream was found.")
            if not audio and record["kind"] in {"video", "audio"}:
                record["warnings"].append("No audio stream was found.")
            if video:
                stream = video[0]
                width, height = stream.get("width"), stream.get("height")
                record["metadata"].update({
                    "width": width, "height": height,
                    "resolution": f"{width}x{height}" if width and height else None,
                    "frame_rate": stream.get("avg_frame_rate") or stream.get("r_frame_rate"),
                    "frame_rate_value": _ratio(stream.get("avg_frame_rate") or stream.get("r_frame_rate")),
                    "video_codec": stream.get("codec_name"),
                    "pixel_format": stream.get("pix_fmt"),
                    "sample_aspect_ratio": stream.get("sample_aspect_ratio"),
                    "display_aspect_ratio": stream.get("display_aspect_ratio"),
                    "aspect_ratio": (width / height) if width and height else None,
                    "rotation_degrees": next(
                        (int(side.get("rotation")) for side in stream.get("side_data_list", [])
                         if side.get("rotation") is not None),
                        int(stream.get("tags", {}).get("rotate"))
                        if str(stream.get("tags", {}).get("rotate", "")).lstrip("-").isdigit()
                        else None,
                    ),
                })
            if audio:
                record["metadata"]["audio_codecs"] = [s.get("codec_name") for s in audio]
        elif record["kind"] == "image":
            try:
                from PIL import Image
                with Image.open(path) as image:
                    width, height = image.size
                    record["metadata"] = {
                        "width": width, "height": height,
                        "resolution": f"{width}x{height}",
                        "aspect_ratio": width / height if height else None,
                        "image_format": image.format,
                        "mode": image.mode,
                    }
            except ImportError:
                record["warnings"].append("Pillow is unavailable; image dimensions were not inspected.")
            except Exception as exc:
                raise ValueError(f"Image is unreadable: {exc}") from exc
        elif record["kind"] == "document":
            pdf_extraction_available = True
            if path.suffix.casefold() == ".pdf":
                try:
                    from pypdf import PdfReader
                    reader = PdfReader(str(path), strict=False)
                    page_text = [page.extract_text() or "" for page in reader.pages]
                    has_text_layer = any(text.strip() for text in page_text)
                    if not has_text_layer:
                        record["warnings"].append(
                            "PDF has no extractable text layer; OCR is not enabled."
                        )
                    record["metadata"] = {
                        "page_count": len(reader.pages),
                        "has_text_layer": has_text_layer,
                    }
                except ImportError:
                    pdf_extraction_available = False
                    record["metadata"] = {"document_type": ".pdf", "has_text_layer": None}
                    record["warnings"].append("pypdf is unavailable; PDF text inspection was skipped.")
            else:
                record["metadata"] = {"document_type": path.suffix.casefold()}
            if pdf_extraction_available:
                try:
                    from lecture.ingest import extract_script_text
                    extracted = extract_script_text(path)
                    record["metadata"]["text_characters"] = len(extracted)
                    record["document_text"] = extracted
                except ValueError as exc:
                    if path.suffix.casefold() == ".pdf" and "Không tìm thấy văn bản" in str(exc):
                        record["metadata"]["has_text_layer"] = False
                        record["warnings"].append("PDF is image-only or has no text layer; OCR is not enabled.")
                    else:
                        raise
        record["status"] = "ok" if not record["errors"] else "error"
    except subprocess.TimeoutExpired:
        record["errors"].append(f"ffprobe timed out after {timeout:g} seconds.")
    except (OSError, ValueError, RuntimeError) as exc:
        record["errors"].append(f"{type(exc).__name__}: {exc}")
    except Exception as exc:  # isolate unexpected per-file failures
        record["errors"].append(f"Unexpected {type(exc).__name__}: {exc}")
    return record
