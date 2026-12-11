"""Privacy-conscious structured event logging for local MediaLab workflows."""
from __future__ import annotations
import json
import logging
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_WRITE_LOCK = threading.Lock()
_LOG_NAME = "medialab-events.jsonl"
_INPUT_FIELDS = ("source_extension", "source_bytes", "source_items")


def write_project_event(
    project_dir: Path,
    *,
    run_id: str,
    project_id: str,
    event: str,
    module: str,
    stage: str | None = None,
    status: str | None = None,
    duration_ms: int | None = None,
    error_type: str | None = None,
    next_action: str | None = None,
    input_summary: dict[str, Any] | None = None,
) -> bool:
    """Append one JSONL event. Return False if local logging is unavailable."""
    record: dict[str, Any] = {
        "schema_version": 1,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "job_id": run_id,
        "project_id": project_id,
        "module": module,
        "event": event,
    }
    if stage is not None:
        record["stage"] = stage
    if status is not None:
        record["status"] = status
    if duration_ms is not None:
        record["duration_ms"] = max(0, int(duration_ms))
    if error_type is not None:
        record["error_type"] = str(error_type)[:120]
    if next_action is not None:
        record["next_action"] = str(next_action)[:240]
    safe_input: dict[str, Any] = {}
    for key in _INPUT_FIELDS:
        value = (input_summary or {}).get(key)
        if key == "source_extension" and isinstance(value, str):
            safe_input[key] = value[:16]
        elif key in {"source_bytes", "source_items"} and isinstance(value, int) and not isinstance(value, bool):
            safe_input[key] = max(0, value)
    if safe_input:
        record["input"] = safe_input
    path = Path(project_dir) / "logs" / _LOG_NAME
    try:
        serialized = json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\\n"
        with _WRITE_LOCK:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8", newline="\\n") as stream:
                stream.write(serialized)
                stream.flush()
    except OSError as exc:
        logging.getLogger(__name__).warning(
            "Could not persist local stage event (error_type=%s)", type(exc).__name__
        )
        return False
    return True
