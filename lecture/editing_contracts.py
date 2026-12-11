"""Strict contracts for reviewable edit proposals and source-linked timelines."""

from __future__ import annotations

import math
from typing import Any, Iterable

PROPOSAL_ACTIONS = {
    "keep",
    "cut_candidate",
    "shorten",
    "review",
    "preserve_animation",
    "preserve_explanation",
}
REVIEW_STATUSES = {"pending", "approved", "rejected"}
PLAYBACK_SPEEDS = {1, 2, 4, 8}


def edit_proposal(
    start: float,
    end: float,
    action: str,
    reason: str,
    *,
    confidence: float,
    evidence: dict[str, Any] | None = None,
    review_status: str = "pending",
    source_id: str | None = None,
) -> dict[str, Any]:
    """Build a proposal with explicit confidence, evidence and human-review state."""
    start, end, confidence = float(start), float(end), float(confidence)
    if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start:
        raise ValueError("Edit proposal must have a finite, non-negative, increasing time range.")
    if action not in PROPOSAL_ACTIONS:
        raise ValueError(f"Unsupported edit proposal action: {action!r}")
    if not math.isfinite(confidence) or not 0 <= confidence <= 1:
        raise ValueError("Proposal confidence must be between 0 and 1.")
    if review_status not in REVIEW_STATUSES:
        raise ValueError(f"Unsupported review status: {review_status!r}")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("Edit proposal requires a reason.")
    row: dict[str, Any] = {
        "start": round(start, 3),
        "end": round(end, 3),
        "action": action,
        "reason": reason.strip(),
        "confidence": round(confidence, 3),
        "evidence": dict(evidence or {}),
        "review_status": review_status,
    }
    if source_id:
        row["source_id"] = str(source_id)
    return row


def validate_cut_proposals(cuts: Iterable[dict[str, Any]], source_duration: float) -> None:
    """Reject invalid cut ranges instead of silently clamping them to the source."""
    duration = float(source_duration)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Source duration must be finite and greater than zero.")
    for index, cut in enumerate(cuts, 1):
        try:
            start, end = float(cut["start"]), float(cut["end"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Cut proposal {index} has invalid start/end values.") from exc
        if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start or end > duration + 1e-6:
            raise ValueError(f"Cut proposal {index} is outside the source duration or has an invalid range.")
        action = cut.get("action", "cut")
        if action not in {"keep", "cut", "fast"}:
            raise ValueError(f"Cut proposal {index} has an unsupported timeline action: {action!r}.")
        if action == "fast" and cut.get("speed", 8) not in {2, 4, 8}:
            raise ValueError(f"Cut proposal {index} has an unsupported playback speed.")


def validate_keep_timeline(keeps: Iterable[tuple], total_frames: int) -> list[tuple[int, int, int]]:
    """Validate half-open source-frame ranges; gaps are allowed, overlap is not."""
    if type(total_frames) is not int or total_frames <= 0:
        raise ValueError("Timeline source duration must be a positive frame count.")
    normalized: list[tuple[int, int, int]] = []
    previous_end = 0
    for index, item in enumerate(keeps, 1):
        if len(item) not in {2, 3}:
            raise ValueError(f"Timeline segment {index} must contain start, end and optional speed.")
        start, end = int(item[0]), int(item[1])
        speed = int(item[2]) if len(item) == 3 else 1
        if start < 0 or end <= start or end > total_frames:
            raise ValueError(f"Timeline segment {index} is outside the source frame range.")
        if start < previous_end:
            raise ValueError(f"Timeline segment {index} overlaps or reorders source footage.")
        if speed not in PLAYBACK_SPEEDS:
            raise ValueError(f"Timeline segment {index} has an unsupported playback speed.")
        normalized.append((start, end, speed))
        previous_end = end
    return normalized


def validate_timeline(
    segments: Iterable[dict[str, Any]],
    source_durations: dict[str, float],
) -> list[dict[str, Any]]:
    """Validate output ordering, source bounds, source provenance and playback speed."""
    result: list[dict[str, Any]] = []
    output_end = 0.0
    source_ends: dict[str, float] = {}
    for index, segment in enumerate(segments, 1):
        source_id = str(segment.get("source_id", ""))
        if source_id not in source_durations:
            raise ValueError(f"Timeline segment {index} references an unknown source.")
        try:
            source_start = float(segment["source_start"])
            source_end = float(segment["source_end"])
            output_start = float(segment["output_start"])
            output_stop = float(segment["output_end"])
            speed = int(segment.get("speed", 1))
            duration = float(source_durations[source_id])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Timeline segment {index} has invalid timing metadata.") from exc
        values = (source_start, source_end, output_start, output_stop, duration)
        if not all(math.isfinite(value) for value in values):
            raise ValueError(f"Timeline segment {index} contains non-finite timing.")
        if duration <= 0 or source_start < 0 or source_end <= source_start or source_end > duration + 1e-6:
            raise ValueError(f"Timeline segment {index} exceeds its source duration.")
        if output_start < 0 or output_stop <= output_start or output_start < output_end - 1e-6:
            raise ValueError(f"Timeline segment {index} overlaps or reorders output.")
        if speed not in PLAYBACK_SPEEDS:
            raise ValueError(f"Timeline segment {index} has an unsupported playback speed.")
        if source_start < source_ends.get(source_id, 0.0) - 1e-6:
            raise ValueError(f"Timeline segment {index} reorders source footage.")
        expected = (source_end - source_start) / speed
        if abs((output_stop - output_start) - expected) > 1 / 24:
            raise ValueError(f"Timeline segment {index} is not synchronized to its playback speed.")
        source_ends[source_id] = source_end
        output_end = output_stop
        result.append(dict(segment))
    return result
