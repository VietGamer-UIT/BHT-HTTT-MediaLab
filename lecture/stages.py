"""Run the pipeline from where it stands to the next approval gate."""

from __future__ import annotations

import math
import shutil
import time
import uuid
from pathlib import Path
from typing import Any

from lecture import publish
from lecture.analyze import Log, analyze
from lecture.cuts import propose_cuts
from lecture.join import join
from lecture.project import FAST, FPS, SPEEDS, Project, gated, keeps_from_cuts, stages
from lecture.render import render
from lib.observability import write_project_event

# The artifact a person reviews (and may edit) at each gate.
REVIEWED = {"ingest": "options", "cuts": "cuts", "privacy": "masks", "clips": "clips", "package": "publish"}


def _check_space(project: Project) -> None:
    need = project.load("source")["size_bytes"] * 3 + 3 * 10**9
    free = shutil.disk_usage(project.dir).free
    if free < need:
        raise RuntimeError(f"Ổ đĩa còn {free / 1e9:.0f} GB trống, cần khoảng {need / 1e9:.0f} GB để dựng video này.")


def _prepare(project: Project, stage: str, log: Log) -> None:
    def missing(name: str) -> bool:
        return not (project.artifacts / f"{name}.json").is_file()

    if stage == "analyze":
        _check_space(project)
        join(project, log)
        analyze(project, log)
    elif stage == "cuts" and missing("cuts"):  # never overwrite a reviewed list
        propose_cuts(project)
    elif stage == "render":
        render(project, log)
    elif stage == "clips" and missing("clips"):
        publish.propose_clips(project)
    elif stage == "package":
        if missing("publish"):
            publish.propose_text(project)
        publish.render_clips(project, log)
        publish.build_package(project, log)


def current(project: Project) -> str | None:
    return next((s for s in stages() if project.status(s) != "completed"), None)


def _input_summary(project: Project) -> dict[str, Any]:
    """Describe source characteristics without recording a source path or filename."""
    source = project.load("source", {}) or {}
    try:
        source_bytes = max(0, int(source.get("size_bytes") or 0))
    except (TypeError, ValueError):
        source_bytes = 0
    items = source.get("items") or []
    return {
        "source_extension": Path(str(source.get("path") or "")).suffix.casefold(),
        "source_bytes": source_bytes,
        "source_items": len(items) if isinstance(items, list) else 0,
    }


def advance(project: Project, log: Log) -> str | None:
    """Work until a person is needed. Returns the stage waiting, or None when done."""
    run_id = uuid.uuid4().hex[:16]
    input_summary = _input_summary(project)

    def event(name: str, stage: str | None, **details: Any) -> None:
        write_project_event(
            project.dir, run_id=run_id, project_id=project.slug,
            module="lecture.stages", event=name, stage=stage,
            input_summary=input_summary, **details,
        )

    from lecture.media_manifest import record_stage

    while stage := current(project):
        if (
            stage == "cuts"
            and project.status(stage) not in {"completed", "awaiting_human"}
            and project.load("options", {}).get("workflow") == "clip_factory"
        ):
            project.save("cuts", {"cuts": []})
            project.mark(stage, "completed", approved=True)
            record_stage(project, stage, "completed", details={
                "skipped": True, "reason": "Clip Factory preserves the full source timeline; clip timestamps are reviewed at the clips gate.",
            })
            event("stage_completed", stage, status="completed", skipped=True,
                  next_action="Review proposed clip timestamps at the clips stage.")
            continue

        if project.status(stage) == "awaiting_human":
            record_stage(project, stage, "awaiting_human")
            event("stage_awaiting_approval", stage, status="awaiting_human",
                  next_action="Review the current stage in the local MediaLab review page.")
            return stage

        started = time.monotonic()
        project.mark(stage, "in_progress")
        record_stage(project, stage, "in_progress")
        event("stage_started", stage, status="in_progress")
        try:
            _prepare(project, stage, log)
        except Exception as exc:
            project.mark(stage, "failed")
            record_stage(project, stage, "failed", details={"error_type": type(exc).__name__})
            event(
                "stage_failed", stage, status="failed",
                duration_ms=int((time.monotonic() - started) * 1000),
                error_type=type(exc).__name__,
                next_action="Inspect the local project error, correct the source or dependency, then retry this stage.",
            )
            raise

        if stage == "privacy" and not project.load("options").get("hide"):
            project.mark(stage, "completed", approved=True)
            record_stage(project, stage, "completed", details={"approved": True})
            event(
                "stage_completed", stage, status="completed",
                duration_ms=int((time.monotonic() - started) * 1000),
                next_action="Privacy masking was disabled by approved ingest options; continue to the next review gate.",
            )
            continue

        if gated(stage):
            project.mark(stage, "awaiting_human")
            record_stage(project, stage, "awaiting_human")
            event(
                "stage_awaiting_approval", stage, status="awaiting_human",
                duration_ms=int((time.monotonic() - started) * 1000),
                next_action="Review the generated artifact and approve or reopen this stage.",
            )
            return stage

        project.mark(stage, "completed")
        record_stage(project, stage, "completed")
        event("stage_completed", stage, status="completed",
              duration_ms=int((time.monotonic() - started) * 1000))

    event("pipeline_completed", None, status="completed",
          next_action="Inspect the full export package and complete the human publication checklist.")
    return None


def approve(project: Project, stage: str, log: Log = print) -> None:
    if current(project) != stage or project.status(stage) != "awaiting_human":
        raise ValueError(f"Bước '{stage}' chưa tới lượt duyệt.")
    if stage in REVIEWED:
        name = REVIEWED[stage]
        reviewed = clean(project, name, project.load(name, {}))
        if stage == "cuts":
            for proposal in reviewed.get("cuts", []):
                if proposal.get("review_status") == "pending":
                    proposal["review_status"] = "approved" if proposal.get("enabled", True) else "rejected"
        project.save(name, reviewed)
    if stage == "ingest":
        options = project.load("options", {})
        if not options.get("consent"):
            raise ValueError("Cần xác nhận người xuất hiện trong video đã đồng ý cho đăng.")

        source_items = project.load("source").get("items", [])
        order = options.get("order") or [
            {"id": item["id"], "enabled": item.get("include_by_default", True)}
            for item in source_items
        ]
        selected_ids = {row.get("id") for row in order if row.get("enabled", True)}
        selected_videos = [
            item for item in source_items
            if item.get("id") in selected_ids and item.get("kind") == "video"
        ]
        if len(selected_videos) > 1 and not options.get("same_session_confirmed"):
            raise ValueError(
                "Có nhiều video nguồn. Hãy xác nhận chúng thuộc cùng một bài/chương "
                "và đã kiểm tra thứ tự trước khi ghép; không tự nối nhiều buổi học."
            )

        if options.get("workflow") == "lecture":
            silent = [item.get("name", item.get("id", "video"))
                      for item in selected_videos if not item.get("sound")]
            if silent:
                names = ", ".join(silent[:4])
                raise ValueError(
                    f"Video bài giảng không có audio stream: {names}. "
                    "MediaLab không tự đồng bộ file ghi âm rời. Hãy bỏ chọn file, "
                    "ghi lại có micro hoặc xử lý đồng bộ thủ công trước khi ingest."
                )
    if stage == "package":
        text = project.load("publish", {})
        text["thumbnail_review_status"] = "approved"
        project.save("publish", text)
        publish.build_package(project, log)  # the text may have changed during review
    project.mark(stage, "completed", approved=True)
    from lecture.media_manifest import record_stage

    record_stage(project, stage, "completed", details={"approved": True})


def clean(project: Project, name: str, data: dict[str, Any]) -> dict[str, Any]:
    """Validate an edited artifact. Its numbers end up inside ffmpeg commands."""
    length = project.load("source")["duration"]

    def span(item: dict[str, Any], limit: float) -> dict[str, Any]:
        try:
            start, end = float(item["start"]), float(item["end"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Mốc thời gian phải là số hợp lệ.") from exc
        if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start or end > limit + 1e-6:
            raise ValueError(f"Mốc thời gian nằm ngoài nguồn hoặc không hợp lệ: {item.get('start')} - {item.get('end')}")
        return {"start": round(start, 2), "end": round(end, 2), "enabled": bool(item.get("enabled", True))}

    if name == "options":
        kind = data.get("type") if data.get("type") in ("board", "paper", "slides", "other", "talking_head", "hybrid") else "board"
        workflow = data.get("workflow", "talking_head")
        if workflow not in ("talking_head", "lecture", "clip_factory", "hybrid_event"):
            raise ValueError("Workflow không hợp lệ.")
        # The club's slides already carry the logo.
        logo = data.get("logo", "" if kind == "slides" else "top-center")
        if logo not in ("", "top-left", "top-center", "top-right", "bottom-left", "bottom-right"):
            raise ValueError("Vị trí logo không hợp lệ.")
        output_ratio = data.get("output_ratio", "auto")
        if output_ratio not in ("auto", "vertical", "landscape", "square"):
            raise ValueError("Tỷ lệ video chỉ được chọn tự động, dọc 9:16, ngang 16:9 hoặc vuông 1:1.")
        result = {"type": kind, "workflow": workflow, "logo": logo, "output_ratio": output_ratio, "cards": True,
                  "pace": "tight" if data.get("pace") == "tight" else "full",
                  "hide": data.get("hide") is True, "consent": data.get("consent") is True,
                  "same_session_confirmed": data.get("same_session_confirmed") is True,
                  "terms": str(data.get("terms", ""))[:500]}
        items = {i["id"] for i in project.load("source").get("items", [])}
        if items:
            order = [{"id": o["id"], "enabled": o.get("enabled") is not False} for o in data.get("order") or []]
            if order and sorted(o["id"] for o in order) != sorted(items):
                raise ValueError("Danh sách file đã đổi. Tải lại trang.")
            if order:
                result["order"] = order
        return result
    if name == "cuts":
        rows = []
        for item in data["cuts"]:
            action = item.get("action", "cut")
            if action not in ("keep", "cut", "fast"):
                raise ValueError(f"Cách xử lý đoạn không hợp lệ: {action!r}.")
            row = {**span(item, length), "kind": str(item.get("kind", "manual")),
                   "reason": str(item.get("reason", "")), "text": str(item.get("text", "")),
                   "action": action}
            if item.get("proposal_action") is not None:
                from lecture.editing_contracts import PROPOSAL_ACTIONS, REVIEW_STATUSES

                proposal_action = item["proposal_action"]
                review_status = item.get("review_status", "pending")
                confidence = float(item.get("confidence", 0.5))
                if proposal_action not in PROPOSAL_ACTIONS or review_status not in REVIEW_STATUSES:
                    raise ValueError("Edit proposal action or review status is invalid.")
                if not math.isfinite(confidence) or not 0 <= confidence <= 1:
                    raise ValueError("Proposal confidence must be between 0 and 1.")
                evidence = item.get("evidence", {})
                if not isinstance(evidence, dict):
                    raise ValueError("Proposal evidence must be an object.")
                row.update({
                    "proposal_action": proposal_action,
                    "confidence": round(confidence, 3),
                    "evidence": evidence,
                    "review_status": review_status,
                })
            if action == "fast":
                speed = item.get("speed", FAST)  # legacy action="fast" remains x8
                if type(speed) is not int or speed not in SPEEDS:
                    raise ValueError("Tốc độ tua nhanh chỉ được chọn x2, x4 hoặc x8.")
                row["speed"] = speed
            rows.append(row)
        rows.sort(key=lambda c: c["start"])
        # Validate overlaps before an approved artifact reaches the renderer.
        keeps_from_cuts(round(length * FPS), rows)
        return {"cuts": [{"id": f"c{i}", **c} for i, c in enumerate(rows, 1)]}
    if name == "masks":
        rows = []
        for m in data["masks"]:
            x, y = (min(0.99, max(0.0, float(m[k]))) for k in "xy")
            w, h = min(1 - x, max(0.01, float(m["w"]))), min(1 - y, max(0.01, float(m["h"])))
            rows.append({**span(m, length), "x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4),
                         "seen": int(m.get("seen", 0)), "previews": [float(p) for p in m.get("previews", [])],
                         "source": str(m.get("source", "manual"))})
        return {"masks": [{"id": f"m{i}", **m} for i, m in enumerate(rows, 1)]}
    final = project.load("report")["duration"]
    if name == "clips":
        status = data.get("proposal_status", "manual_selection_required")
        if status not in ("heuristic_suggestions", "manual_selection_required", "no_candidates"):
            status = "manual_selection_required"
        confidence = data.get("transcript_confidence_median")
        try:
            confidence = float(confidence) if confidence is not None else None
        except (TypeError, ValueError):
            confidence = None
        if confidence is not None and not math.isfinite(confidence):
            confidence = None
        return {
            "clips": [{"id": f"k{i}", **span(item, final), "title": str(item["title"])[:120]}
                      for i, item in enumerate(data["clips"], 1)],
            "proposal_status": status,
            "proposal_method": str(data.get("proposal_method", ""))[:200],
            "transcript_confidence_median": round(confidence, 3) if confidence is not None else None,
            "proposal_warning": str(data.get("proposal_warning", ""))[:600],
        }
    if name == "publish":
        chapters = sorted(({"time": max(0.0, float(c["time"])), "title": str(c["title"]).strip()}
                           for c in data["chapters"] if str(c["title"]).strip()), key=lambda c: c["time"])
        candidates = []
        for item in data.get("thumbnail_candidates", []):
            try:
                at, score = float(item["time"]), float(item.get("score", 0))
            except (KeyError, TypeError, ValueError):
                continue
            if not math.isfinite(at) or not math.isfinite(score):
                continue
            if 0 <= at < final and len(candidates) < 10:
                candidates.append({
                    "time": round(at, 2), "score": round(score, 3),
                    "fallback": bool(item.get("fallback", False)),
                    "reason": str(item.get("reason", ""))[:300],
                    "review_status": "pending", "approved": False,
                })
        return {"title": str(data["title"]).strip()[:100], "description": str(data["description"]),
                "hashtags": [str(t).lstrip("#").strip() for t in data["hashtags"] if str(t).strip("# ")],
                "chapters": chapters,
                "thumbnail_time": min(final - 0.1, max(0.0, float(data["thumbnail_time"]))),
                "thumbnail_review_status": (
                    "approved" if data.get("thumbnail_review_status") == "approved" else "pending"
                ),
                "thumbnail_candidates": candidates}
    raise ValueError(name)
