"""Versioned, path-safe JSON manifest for a MediaLab media job."""
from __future__ import annotations

import json
import os
import re
import tempfile
import uuid
import jsonschema
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath
from typing import Any

MANIFEST_VERSION = "1.0"
JOB_ID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")


def new_manifest(inputs: list[str]) -> dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    return {
        "schema_version": MANIFEST_VERSION,
        "job_id": str(uuid.uuid4()),
        "created_at": now,
        "updated_at": now,
        "status": "created",
        "input_files": [{"path": str(Path(item).expanduser()), "status": "pending"} for item in inputs],
        "ingestion": {"status": "pending"},
        "inspection": {"status": "pending", "results": []},
        "transcription": {"status": "not_requested", "artifacts": []},
        "editing": {"status": "not_started", "proposals": [], "timeline": []},
        "rendering": {"status": "not_started", "artifacts": []},
        "qa": {"status": "not_run", "checks": [], "problems": []},
        "artifacts": [],
        "tool_versions": {},
        "warnings": [],
        "errors": [],
        "stages": {},
    }


def _validate_relative_artifact_path(relative_path: str) -> Path:
    """Validate path syntax without depending on the process working directory."""
    if not isinstance(relative_path, str) or not relative_path.strip():
        raise ValueError("Artifact path must be a non-empty relative path.")
    candidate = Path(relative_path)
    windows_candidate = PureWindowsPath(relative_path)
    if (
        candidate.is_absolute()
        or candidate.drive
        or windows_candidate.is_absolute()
        or windows_candidate.drive
        or any(part == ".." for part in candidate.parts)
        or any(part == ".." for part in windows_candidate.parts)
    ):
        raise ValueError("Artifact path must be relative and cannot contain '..'.")
    if candidate == Path(".") or windows_candidate == PureWindowsPath("."):
        raise ValueError("Artifact path must identify an artifact, not the job directory.")
    return candidate


def safe_artifact_path(job_dir: Path, relative_path: str) -> Path:
    """Resolve a relative artifact path and reject traversal and symlink escapes."""
    candidate = _validate_relative_artifact_path(relative_path)
    root = Path(job_dir).resolve()
    resolved = (root / candidate).resolve()
    if resolved != root and root not in resolved.parents:
        raise ValueError("Artifact path escapes the job directory.")
    return resolved


def validate_manifest(data: dict[str, Any]) -> None:
    if data.get("schema_version") != MANIFEST_VERSION:
        raise ValueError("Unsupported manifest schema_version.")
    if not JOB_ID_RE.fullmatch(str(data.get("job_id", ""))):
        raise ValueError("Invalid job_id.")
    if data.get("status") not in {"created", "running", "completed", "partial", "failed"}:
        raise ValueError("Invalid job status.")
    for artifact in data.get("artifacts", []):
        if not isinstance(artifact, dict) or "path" not in artifact:
            raise ValueError("Each artifact requires a relative path.")
        _validate_relative_artifact_path(artifact["path"])
    for item in data.get("input_files", []):
        if not isinstance(item.get("path"), str):
            raise ValueError("Each input file requires a path string.")
    schema_path = Path(__file__).resolve().parents[1] / "schemas" / "lecture" / "media_job_manifest.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.validate(instance=data, schema=schema)


def save_manifest(job_dir: Path, data: dict[str, Any]) -> Path:
    validate_manifest(data)
    root = Path(job_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    for artifact in data.get("artifacts", []):
        safe_artifact_path(root, artifact["path"])
    target = safe_artifact_path(root, "manifest.json")
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    fd, temp_name = tempfile.mkstemp(prefix=".manifest-", suffix=".tmp", dir=root)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, target)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    return target
