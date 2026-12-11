"""Reproducible, privacy-conscious job and delivery manifests for lecture-edit."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import platform
import shutil
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import jsonschema

from lecture.project import FPS, Project, gated, stages

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "lecture" / "media_manifest.schema.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _job_id(project: Project) -> tuple[str, str]:
    job = project.load("job", {}) or {}
    job_id = str(job.get("job_id") or uuid.uuid4().hex)
    created_at = str(job.get("created_at") or _now())
    if job.get("job_id") != job_id or job.get("created_at") != created_at:
        project.save("job", {"job_id": job_id, "created_at": created_at})
    return job_id, created_at


def update_job_manifest(
    project: Project,
    *,
    run_id: str | None = None,
    active_stage: str | None = None,
    status: str | None = None,
    error_type: str | None = None,
) -> dict[str, Any]:
    """Persist resumable job state without source paths, transcript text or exception messages."""
    job_id, created_at = _job_id(project)
    previous = project.load("job_manifest", {}) or {}
    effective_run_id = run_id or previous.get("run_id") or "manual"
    stage_rows = []
    for name in stages():
        stage_status = project.status(name)
        approval_required = gated(name)
        stage_rows.append({
            "name": name,
            "status": stage_status or "not_started",
            "human_approval_required": approval_required,
            "human_approval_status": (
                "approved" if approval_required and stage_status == "completed"
                else "pending" if approval_required
                else "not_required"
            ),
        })
    source = project.load("source", {}) or {}
    result: dict[str, Any] = {
        "schema_version": 1,
        "job_id": job_id,
        "run_id": effective_run_id,
        "project_id": project.slug,
        "pipeline": "lecture-edit",
        "created_at": created_at,
        "updated_at": _now(),
        "status": status or previous.get("status") or "queued",
        "active_stage": active_stage,
        "stages": stage_rows,
        "input_summary": {
            "inventory_signature": source.get("inventory_signature"),
            "visual_source_count": len(source.get("items", [])),
            "audio_asset_count": len(source.get("audio_assets", [])),
            "document_count": len(source.get("documents", [])),
            "source_duration_seconds": source.get("duration"),
            "source_size_bytes": source.get("size_bytes"),
        },
        "human_review_required": True,
        "external_publication_performed": False,
    }
    if error_type:
        result["error"] = {"type": str(error_type)[:120]}
    project.save("job_manifest", result)
    return result


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _version(package: str) -> str | None:
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        return None


def _tool_versions() -> dict[str, Any]:
    versions: dict[str, Any] = {
        "python": platform.python_version(),
        "platform": platform.system().lower(),
        "numpy": _version("numpy"),
        "pillow": _version("Pillow"),
        "faster_whisper": _version("faster-whisper"),
        "ctranslate2": _version("ctranslate2"),
        "piper_tts": _version("piper-tts"),
        "opencv_headless": _version("opencv-python-headless"),
        "node": None,
        "npm": None,
        "remotion": None,
    }
    for command in ("ffmpeg", "ffprobe", "node", "npm"):
        executable = shutil.which(command)
        versions[command] = None
        if executable:
            try:
                flag = "--version" if command in {"node", "npm"} else "-version"
                completed = subprocess.run(
                    [executable, flag],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace", timeout=5, check=False,
                )
                if completed.returncode == 0:
                    versions[command] = (completed.stdout.splitlines() or [""])[0][:180]
            except (OSError, subprocess.TimeoutExpired):
                versions[command] = "unavailable"
    package_json = Path(__file__).resolve().parents[1] / "remotion-composer" / "package.json"
    try:
        package = json.loads(package_json.read_text(encoding="utf-8"))
        lock_path = package_json.with_name("package-lock.json")
        if lock_path.is_file():
            lock = json.loads(lock_path.read_text(encoding="utf-8"))
            installed = (lock.get("packages") or {}).get("node_modules/remotion") or {}
            versions["remotion"] = installed.get("version") or (package.get("dependencies") or {}).get("remotion")
        else:
            versions["remotion"] = (package.get("dependencies") or {}).get("remotion")
    except (OSError, json.JSONDecodeError):
        versions["remotion"] = None
    return versions


def _probe_output(video: Path) -> dict[str, Any]:
    completed = subprocess.run(
        [
            shutil.which("ffprobe") or "ffprobe", "-v", "error", "-show_streams",
            "-show_format", "-of", "json", str(video),
        ],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=30, check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError("Không thể probe video đầu ra để lập manifest.")
    payload = json.loads(completed.stdout)
    streams = payload.get("streams", [])
    picture = next((stream for stream in streams if stream.get("codec_type") == "video"), None)
    sound = next((stream for stream in streams if stream.get("codec_type") == "audio"), None)
    if picture is None:
        raise RuntimeError("Video đầu ra không có video stream.")
    fmt = payload.get("format", {})
    return {
        "duration_seconds": float(fmt.get("duration") or picture.get("duration") or 0),
        "size_bytes": int(fmt.get("size") or video.stat().st_size),
        "format_name": fmt.get("format_name"),
        "video_codec": picture.get("codec_name"),
        "width": int(picture.get("width") or 0),
        "height": int(picture.get("height") or 0),
        "frame_rate": picture.get("avg_frame_rate") or picture.get("r_frame_rate"),
        "pixel_format": picture.get("pix_fmt"),
        "has_audio": sound is not None,
        "audio_codec": sound.get("codec_name") if sound else None,
        "audio_sample_rate": int(sound.get("sample_rate") or 0) if sound else None,
        "audio_channels": int(sound.get("channels") or 0) if sound else None,
    }


def _source_inventory(source: dict[str, Any]) -> dict[str, Any]:
    visual_fields = (
        "id", "name", "kind", "seconds", "bytes", "mtime_ns", "fingerprint",
        "orientation", "width", "height", "hdr", "sound", "role",
        "classification_label", "include_by_default",
    )
    audio_fields = (
        "id", "name", "kind", "seconds", "bytes", "mtime_ns", "fingerprint",
        "codec", "sample_rate", "channels",
    )
    document_fields = ("id", "name", "format", "bytes", "mtime_ns", "characters", "words")
    return {
        "inventory_signature": source.get("inventory_signature"),
        "duration_seconds": source.get("duration"),
        "size_bytes": source.get("size_bytes"),
        "visual_assets": [
            {key: item.get(key) for key in visual_fields if item.get(key) is not None}
            for item in source.get("items", [])
        ],
        "audio_assets": [
            {key: item.get(key) for key in audio_fields if item.get(key) is not None}
            for item in source.get("audio_assets", [])
        ],
        "documents": [
            {key: item.get(key) for key in document_fields if item.get(key) is not None}
            for item in source.get("documents", [])
        ],
        "skipped": [str(item)[:500] for item in source.get("skipped", [])],
    }


def _glossary_summary() -> dict[str, Any]:
    from lecture.glossary import GLOSSARY_PATH, load_glossary
    if not GLOSSARY_PATH.is_file():
        return {"file": None, "sha256": None, "term_count": 0}
    return {
        "file": GLOSSARY_PATH.name,
        "sha256": _sha256(GLOSSARY_PATH),
        "term_count": len(load_glossary()),
    }


def _transcription_summary(transcript: dict[str, Any], review: dict[str, Any]) -> dict[str, Any]:
    timing = transcript.get("timing", {}) or {}
    asr = transcript.get("asr", {}) or {}
    return {
        "language": transcript.get("language", "vi"),
        "backend": asr.get("backend", "faster-whisper"),
        "model": asr.get("model"),
        "resource_profile": asr.get("profile") or asr.get("name"),
        "requested_device": asr.get("device_mode") or asr.get("device"),
        "effective_devices": asr.get("effective_devices") or ([asr["device"]] if asr.get("device") else []),
        "compute_types": asr.get("compute_types") or ([asr["compute_type"]] if asr.get("compute_type") else []),
        "cpu_threads": asr.get("cpu_threads"),
        "gpu_fallback_error_type": asr.get("gpu_fallback_error_type"),
        "word_count": len(transcript.get("words", [])),
        "timing": {
            "source": timing.get("source", "faster-whisper-word-timestamps"),
            "status": timing.get("status", "model_estimated"),
            "human_aligned": bool(timing.get("human_aligned", False)),
        },
        "review": {
            "low_confidence_threshold": review.get("low_confidence_threshold", 0.55),
            "low_confidence_count": review.get("low_confidence_count", len(review.get("items", []))),
            "human_proofread": bool(review.get("human_proofread", False)),
            "omitted_items": review.get("omitted_items", 0),
        },
        "glossary": _glossary_summary(),
    }


def _branding_summary() -> dict[str, Any]:
    try:
        from lib.branding import load_brand
        brand = load_brand()
        if not brand:
            return {"profile": None, "enabled": False}
        return {
            "profile": brand.get("name"),
            "department": brand.get("department"),
            "colors": brand.get("colors", {}),
            "logo_file": Path(brand["logo_path"]).name if brand.get("logo_path") else None,
            "logo_sha256": _sha256(Path(brand["logo_path"])) if brand.get("logo_path") else None,
            "intro_enabled": bool((brand.get("intro") or {}).get("enabled")),
            "outro_enabled": bool((brand.get("outro") or {}).get("enabled")),
            "intro_asset": (brand.get("intro") or {}).get("video"),
            "outro_asset": (brand.get("outro") or {}).get("video"),
            "watermark_enabled": bool((brand.get("watermark") or {}).get("enabled")),
        }
    except Exception as exc:
        return {"profile": None, "enabled": False, "load_error_type": type(exc).__name__}


def _package_assets(folder: Path) -> list[dict[str, Any]]:
    assets = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.name == "media-manifest.json":
            continue
        assets.append({
            "path": path.relative_to(folder).as_posix(),
            "size_bytes": path.stat().st_size,
            "sha256": _sha256(path),
        })
    return assets


def build_delivery_manifest(project: Project, package_folder: Path) -> dict[str, Any]:
    """Create and validate the package manifest. It never includes absolute paths or transcript text."""
    source = project.load("source")
    options = project.load("options", {}) or {}
    report = project.load("report", {}) or {}
    transcript = project.load("transcript", {}) or {}
    transcript_review = project.load("transcript_review", {}) or {}
    cuts_artifact = project.load("cuts", {"cuts": []}) or {"cuts": []}
    publish = project.load("publish", {}) or {}
    job_id, created_at = _job_id(project)
    package_stage_status = project.status("package")
    package_job_status = "approved" if package_stage_status == "completed" else "awaiting_human"
    job_state = update_job_manifest(
        project,
        active_stage="package",
        status=package_job_status,
    )

    selected_voice = None
    voice_id = options.get("voice_track_id")
    if voice_id:
        voice_asset = next((item for item in source.get("audio_assets", []) if item.get("id") == voice_id), None)
        if voice_asset:
            selected_voice = {
                "id": voice_asset.get("id"),
                "name": voice_asset.get("name"),
                "rights_confirmed": options.get("voice_rights_confirmed") is True,
            }
    selected_audio = None
    selected_id = options.get("music_track_id")
    for asset in source.get("audio_assets", []):
        if asset.get("id") == selected_id:
            selected_audio = {
                "id": asset.get("id"),
                "name": asset.get("name"),
                "gain_db": options.get("music_gain_db", -24.0),
                "rights_confirmed": options.get("music_rights_confirmed") is True,
            }
            break

    media_probe: dict[str, Any] = {}
    output_video = package_folder / "video.mp4"
    if output_video.is_file():
        media_probe = _probe_output(output_video)

    checks = report.get("checks", [])
    problems = report.get("problems", [])
    quality_ready = bool(checks) and all(item.get("ok") is True for item in checks) and not problems

    stage_rows = list(job_state.get("stages", []))
    for row in stage_rows:
        if row["name"] == "package" and job_state.get("status") == "awaiting_human":
            row["status"] = "awaiting_human"
            row["human_approval_status"] = "pending"
    required_gates = [row["name"] for row in stage_rows if row["human_approval_required"]]
    pending_gates = [row["name"] for row in stage_rows if row["human_approval_status"] == "pending"]

    cuts = []
    for item in cuts_artifact.get("cuts", []):
        cuts.append({
            key: item.get(key)
            for key in (
                "id", "start", "end", "enabled", "action", "speed", "kind", "reason",
                "proposal_action", "confidence", "source_evidence", "review_status",
            )
            if item.get(key) is not None
        })

    keeps = project.keeps()
    timeline_keeps = [
        {
            "source_start_frame": int(start),
            "source_end_frame": int(end),
            "speed": int(speed),
            "output_frames": int((end - start + speed - 1) // speed),
        }
        for start, end, speed in keeps
    ]

    manifest: dict[str, Any] = {
        "schema_version": 1,
        "product": "MediaLab",
        "job": {
            "job_id": job_id,
            "project_id": project.slug,
            "pipeline": "lecture-edit",
            "pipeline_version": "1.0",
            "created_at": created_at,
            "run_id": job_state.get("run_id"),
            "stages": stage_rows,
            "status": job_state.get("status"),
        },
        "source": _source_inventory(source),
        "selection": {
            "media_type": options.get("type", "board"),
            "visual_order": [
                {"id": item.get("id"), "enabled": item.get("enabled", True)}
                for item in options.get("order", [])
            ],
            "output_profile": options.get("output_ratio", "auto"),
            "pace": options.get("pace", "full"),
            "privacy_masking": bool(options.get("hide")),
            "consent_confirmed": bool(options.get("consent")),
        },
        "timeline": {
            "source_duration_seconds": source.get("duration"),
            "cuts": cuts,
            "kept_segments": timeline_keeps,
        },
        "transcription": _transcription_summary(transcript, transcript_review),
        "subtitles": {
            "file": "video.srt",
            "language": transcript.get("language", "vi"),
            "timing_status": (transcript.get("timing") or {}).get("status", "model_estimated"),
            "human_aligned": bool((transcript.get("timing") or {}).get("human_aligned", False)),
        },
        "audio": {
            "voiceover": selected_voice,
            "voiceover_rights_confirmed": bool(selected_voice and selected_voice["rights_confirmed"]),
            "background_music": selected_audio,
            "background_music_rights_confirmed": bool(selected_audio and selected_audio["rights_confirmed"]),
        },
        "branding": _branding_summary(),
        "render": {
            **media_probe,
            "fps_target": FPS,
            "profile_requested": options.get("output_ratio", "auto"),
        },
        "tools": _tool_versions(),
        "quality": {
            "ready_for_human_approval": quality_ready,
            "checks": checks,
            "problems": problems,
        },
        "thumbnail": {
            "file": "thumbnail.jpg",
            "selected_time_seconds": publish.get("thumbnail_time"),
            "candidates": publish.get("thumbnail_candidates", []),
            "strategy": "clean_still_ranked_by_sharpness_contrast_and_exposure",
            "warning_present": (project.artifacts / "thumbnail_warning.json").is_file(),
        },
        "assets": _package_assets(package_folder),
        "approval": {
            "human_review_required": True,
            "required_gates": required_gates,
            "pending_gates": pending_gates,
            "publication_status": "not_published_human_review_required",
            "external_publication_performed": False,
        },
        "warnings": {
            "skipped_sources": [str(item)[:500] for item in source.get("skipped", [])],
            "thumbnail_fallback": (project.artifacts / "thumbnail_warning.json").is_file(),
            "transcript_needs_human_proofread": not bool(transcript_review.get("human_proofread", False)),
            "qa_problem_count": len(problems),
        },
    }
    with SCHEMA_PATH.open(encoding="utf-8") as stream:
        schema = json.load(stream)
    jsonschema.validate(instance=manifest, schema=schema)
    package_manifest = package_folder / "media-manifest.json"
    partial = package_manifest.with_suffix(".part")
    partial.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    partial.replace(package_manifest)
    project.save("media_manifest", manifest)
    return manifest


