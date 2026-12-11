"""Bridge the legacy lecture editor into the Phase 3A job manifest."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from lecture.editing_contracts import validate_timeline
from lecture.job_manifest import new_manifest, safe_artifact_path, save_manifest
from lecture.project import FPS, frames_of


def _source_inputs(project: Any) -> list[str]:
    source = project.load("source", {}) or {}
    items = source.get("items") or []
    paths = [str(item["path"]) for item in items if item.get("path")]
    if paths:
        return paths
    path = source.get("origin") or source.get("path")
    return [str(path)] if path else []


def ensure_project_manifest(project: Any) -> dict[str, Any]:
    """Create or load a manifest in the project root without replacing prior job data."""
    root = Path(project.dir).resolve()
    path = safe_artifact_path(root, "manifest.json")
    if path.is_file():
        manifest = json.loads(path.read_text(encoding="utf-8"))
    else:
        manifest = new_manifest(_source_inputs(project))
    manifest.setdefault("editing", {"status": "not_started", "proposals": [], "timeline": []})
    manifest.setdefault("rendering", {"status": "not_started", "artifacts": []})
    manifest.setdefault("qa", {"status": "not_run", "checks": [], "problems": []})
    manifest.setdefault("stages", {})
    manifest.setdefault("artifacts", [])
    return manifest


def _add_artifact(manifest: dict[str, Any], root: Path, relative: str, kind: str) -> None:
    path = safe_artifact_path(root, relative)
    if not path.is_file():
        return
    row = {"path": path.relative_to(root).as_posix(), "type": kind}
    if row not in manifest["artifacts"]:
        manifest["artifacts"].append(row)


def _timeline(project: Any) -> list[dict[str, Any]]:
    source = project.load("source", {}) or {}
    duration = float(source.get("duration") or 0)
    path = str(source.get("path") or source.get("origin") or "")
    if duration <= 0 or not path:
        return []
    source_map = source.get("timeline_sources") or [{
        "source_id": "source-1", "source_path": path,
        "source_start": 0.0, "source_end": duration,
        "timeline_start": 0.0, "timeline_end": duration,
    }]
    source_durations = {
        str(item["source_id"]): float(item["source_end"]) for item in source_map
    }
    keeps = project.keeps()
    output_cursor = 0
    segments: list[dict[str, Any]] = []
    for start, end, speed in keeps:
        for item in source_map:
            item_start = round(float(item["timeline_start"]) * FPS)
            item_end = round(float(item["timeline_end"]) * FPS)
            left, right = max(start, item_start), min(end, item_end)
            if right <= left:
                continue
            source_start = float(item["source_start"]) + (left - item_start) / FPS
            source_end = float(item["source_start"]) + (right - item_start) / FPS
            segments.append({
                "source_id": str(item["source_id"]),
                "source_path": str(item["source_path"]),
                "source_start": source_start,
                "source_end": source_end,
                "output_start": output_cursor / FPS + (left - start) / (FPS * speed),
                "output_end": output_cursor / FPS + (right - start) / (FPS * speed),
                "speed": speed,
                "kind": item.get("kind", "video"),
                "orientation": item.get("orientation", "unknown"),
            })
        output_cursor += frames_of((start, end, speed))
    return validate_timeline(segments, source_durations)


def record_stage(
    project: Any,
    stage: str,
    status: str,
    *,
    details: dict[str, Any] | None = None,
) -> Path:
    """Persist edit decisions, rendered artifacts and post-render QA atomically."""
    root = Path(project.dir).resolve()
    manifest = ensure_project_manifest(project)
    now = datetime.now(timezone.utc).isoformat()
    manifest["stages"][stage] = {"status": status, "updated_at": now, **(details or {})}

    if stage in {"analyze", "cuts"}:
        editing = manifest["editing"]
        editing["status"] = status
        if (project.artifacts / "cuts.json").is_file():
            editing["proposals"] = project.load("cuts", {}).get("cuts", [])
            _add_artifact(manifest, root, "artifacts/cuts.json", "edit_proposals")
        if (project.artifacts / "source.json").is_file():
            _add_artifact(manifest, root, "artifacts/source.json", "source_metadata")
        if (project.artifacts / "transcript.json").is_file():
            _add_artifact(manifest, root, "artifacts/transcript.json", "transcript")
        if (project.artifacts / "cuts.json").is_file() and status in {"completed", "awaiting_human"}:
            editing["timeline"] = _timeline(project)

    if stage == "render":
        rendering = manifest["rendering"]
        rendering["status"] = status
        for relative, kind in (
            ("renders/final.mp4", "rendered_video"),
            ("renders/final.srt", "subtitle_srt"),
            ("artifacts/report.json", "render_report"),
            ("artifacts/cues.json", "subtitle_cues"),
        ):
            _add_artifact(manifest, root, relative, kind)
        report = project.load("report", {}) or {}
        checks = list(report.get("checks", []))
        problems = list(report.get("problems", []))
        clip_checks = project.load("clip_qa", {}).get("checks", [])
        checks.extend(clip_checks)
        problems.extend(item["text"] for item in clip_checks if not item.get("ok") and item.get("text") not in problems)
        manifest["qa"] = (
            {"status": "not_run", "checks": [], "problems": [], "updated_at": now}
            if status == "in_progress" else {
                "status": (
                    "failed" if status == "failed"
                    else "passed" if checks and all(check.get("ok") is True for check in checks) and not problems
                    else "needs_review" if checks or problems else "not_run"
                ),
                "checks": checks,
                "problems": problems,
                "checked_at": now,
            }
        )
        rendering["artifacts"] = [
            item for item in manifest["artifacts"]
            if item["type"] in {"rendered_video", "subtitle_srt", "render_report", "subtitle_cues"}
        ]
        rendering["subtitle_timing"] = [
            {
                "start": cue.get("start"),
                "end": cue.get("end"),
                "timestamp_status": cue.get("timestamp_status", "asr_estimated"),
            }
            for cue in project.load("cues", {}).get("cues", [])
        ]

    if stage == "package":
        report = project.load("report", {}) or {}
        checks = list(report.get("checks", []))
        clip_checks = (project.load("clip_qa", {}) or {}).get("checks", [])
        for check in clip_checks:
            if check not in checks:
                checks.append(check)
        problems = list(report.get("problems", []))
        problems.extend(
            item["text"] for item in clip_checks
            if not item.get("ok") and item.get("text") not in problems
        )
        manifest["qa"] = (
            {"status": "not_run", "checks": [], "problems": [], "updated_at": now}
            if status == "in_progress" else {
                "status": (
                    "failed" if status == "failed"
                    else "passed" if checks and all(check.get("ok") is True for check in checks) and not problems
                    else "needs_review" if checks or problems else "not_run"
                ),
                "checks": checks,
                "problems": problems,
                "checked_at": now,
            }
        )
        for relative, kind in (
            ("renders/package/video.mp4", "package_video"),
            ("renders/package/video.srt", "package_subtitles"),
            ("renders/package/thumbnail.jpg", "thumbnail"),
            ("renders/package/media-manifest.json", "package_manifest"),
        ):
            _add_artifact(manifest, root, relative, kind)

    if status == "failed":
        manifest["status"] = "failed"
    elif status in {"in_progress", "awaiting_human"}:
        manifest["status"] = "running"
    elif stage == "package" and status == "completed":
        manifest["status"] = "completed"
    else:
        manifest["status"] = manifest.get("status", "running")
    return save_manifest(root, manifest)
