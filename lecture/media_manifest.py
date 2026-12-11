"""Bridge the legacy lecture editor into the Phase 3A job manifest."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from lecture.editing_contracts import validate_timeline
from lecture.job_manifest import new_manifest, safe_artifact_path, save_manifest
from lecture.project import FPS, frames_of, speed_of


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
    source_id = "joined-source" if source.get("joined") else "source-1"
    if duration <= 0 or not path:
        return []
    keeps = project.keeps()
    cursor = 0
    segments: list[dict[str, Any]] = []
    for start, end, speed in keeps:
        output_frames = frames_of((start, end, speed))
        segments.append({
            "source_id": source_id,
            "source_path": path,
            "source_start": start / FPS,
            "source_end": end / FPS,
            "output_start": cursor / FPS,
            "output_end": (cursor + output_frames) / FPS,
            "speed": speed,
        })
        cursor += output_frames
    return validate_timeline(segments, {source_id: duration})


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
        checks = report.get("checks", [])
        problems = report.get("problems", [])
        manifest["qa"] = {
            "status": (
                "passed" if checks and all(check.get("ok") is True for check in checks) and not problems
                else "needs_review" if checks or problems else "not_run"
            ),
            "checks": checks,
            "problems": problems,
            "checked_at": now,
        }
        rendering["artifacts"] = [
            item for item in manifest["artifacts"]
            if item["type"] in {"rendered_video", "subtitle_srt", "render_report", "subtitle_cues"}
        ]

    if stage == "package":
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
