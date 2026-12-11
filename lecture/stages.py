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
from lecture.manifest import build_delivery_manifest, update_job_manifest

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
        status = details.get("status")
        update_job_manifest(
            project,
            run_id=run_id,
            active_stage=stage,
            status=str(status or name),
            error_type=details.get("error_type"),
        )

    while stage := current(project):
        if project.status(stage) == "awaiting_human":
            event("stage_awaiting_approval", stage, status="awaiting_human",
                  next_action="Review the current stage in the local MediaLab review page.")
            return stage

        started = time.monotonic()
        project.mark(stage, "in_progress")
        event("stage_started", stage, status="in_progress")
        try:
            _prepare(project, stage, log)
        except Exception as exc:
            project.mark(stage, "failed")
            event(
                "stage_failed", stage, status="failed",
                duration_ms=int((time.monotonic() - started) * 1000),
                error_type=type(exc).__name__,
                next_action="Inspect the local project error, correct the source or dependency, then retry this stage.",
            )
            raise

        if stage == "privacy" and not project.load("options").get("hide"):
            project.mark(stage, "completed", approved=True)
            event(
                "stage_completed", stage, status="completed",
                duration_ms=int((time.monotonic() - started) * 1000),
                next_action="Privacy masking was disabled by approved ingest options; continue to the next review gate.",
            )
            continue

        if gated(stage):
            project.mark(stage, "awaiting_human")
            event(
                "stage_awaiting_approval", stage, status="awaiting_human",
                duration_ms=int((time.monotonic() - started) * 1000),
                next_action="Review the generated artifact and approve or reopen this stage.",
            )
            return stage

        project.mark(stage, "completed")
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
        project.save(name, clean(project, name, project.load(name, {}), reviewed=True))
    if stage == "ingest" and not project.load("options").get("consent"):
        raise ValueError("Cần xác nhận người xuất hiện trong video đã đồng ý cho đăng.")
    if stage == "package":
        publish.build_package(project, log)  # rebuild after any metadata edits made during review
    project.mark(stage, "completed", approved=True)
    update_job_manifest(
        project,
        active_stage=stage,
        status="approved" if stage == "package" else "running",
    )
    if stage == "package" and (project.renders / "package").is_dir():
        build_delivery_manifest(project, project.renders / "package")


def clean(project: Project, name: str, data: dict[str, Any], *, reviewed: bool = False) -> dict[str, Any]:
    """Validate an edited artifact. Its numbers end up inside ffmpeg commands."""
    length = project.load("source")["duration"]

    def span(item: dict[str, Any], limit: float) -> dict[str, Any]:
        start, end = max(0.0, float(item["start"])), min(limit, float(item["end"]))
        if not end > start:
            raise ValueError(f"Mốc thời gian không hợp lệ: {item['start']} - {item['end']}")
        return {"start": round(start, 2), "end": round(end, 2), "enabled": bool(item.get("enabled", True))}

    if name == "options":
        kind = data.get("type") if data.get("type") in ("board", "paper", "slides", "other") else "board"
        # The club's slides already carry the logo.
        logo = data.get("logo", "" if kind == "slides" else "top-center")
        if logo not in ("", "top-left", "top-center", "top-right", "bottom-left", "bottom-right"):
            raise ValueError("Vị trí logo không hợp lệ.")
        output_ratio = data.get("output_ratio", "auto")
        if output_ratio not in ("auto", "vertical", "landscape", "square"):
            raise ValueError("Tỷ lệ video chỉ được chọn tự động, dọc 9:16, ngang 16:9 hoặc vuông 1:1.")
        result = {"type": kind, "logo": logo, "output_ratio": output_ratio, "cards": True,
                  "pace": "tight" if data.get("pace") == "tight" else "full",
                  "hide": data.get("hide") is True, "consent": data.get("consent") is True,
                  "terms": str(data.get("terms", ""))[:500]}
        audio_assets = {item["id"]: item for item in project.load("source").get("audio_assets", [])}
        voice_id = str(data.get("voice_track_id") or "").strip()
        voice_asset = audio_assets.get(voice_id) if voice_id else None
        if voice_id:
            if voice_asset is None:
                raise ValueError("Không tìm thấy file voiceover đã chọn. Hãy tải lại danh sách nguồn.")
            if data.get("voice_rights_confirmed") is not True:
                raise ValueError("Cần xác nhận bạn có quyền sử dụng file voiceover này.")
            if not Path(voice_asset["path"]).is_file():
                raise ValueError("File voiceover không còn tồn tại trong thư mục nguồn.")
        music_id = str(data.get("music_track_id") or "").strip()
        if music_id:
            asset = audio_assets.get(music_id)
            if asset is None:
                raise ValueError("Không tìm thấy file nhạc nền đã chọn. Hãy tải lại danh sách nguồn.")
            if music_id == voice_id:
                raise ValueError("Một file audio không thể đồng thời là voiceover và nhạc nền.")
            if data.get("music_rights_confirmed") is not True:
                raise ValueError("Cần xác nhận bạn có quyền sử dụng file nhạc nền này.")
            try:
                gain = float(data.get("music_gain_db", -24))
            except (TypeError, ValueError) as exc:
                raise ValueError("Mức nhạc nền phải là số dB hợp lệ.") from exc
            if not math.isfinite(gain) or not -36 <= gain <= -12:
                raise ValueError("Mức nhạc nền phải nằm trong khoảng -36 đến -12 dB.")
            if not Path(asset["path"]).is_file():
                raise ValueError("File nhạc nền không còn tồn tại trong thư mục nguồn.")
            result.update({
                "music_track_id": music_id,
                "music_gain_db": round(gain, 1),
                "music_rights_confirmed": True,
            })
        else:
            result.update({
                "music_track_id": None,
                "music_gain_db": -24.0,
                "music_rights_confirmed": False,
            })
        result.update({
            "voice_track_id": voice_id or None,
            "voice_rights_confirmed": bool(voice_id and data.get("voice_rights_confirmed") is True),
        })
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
            confidence = float(item.get("confidence", 0.5))
            if not math.isfinite(confidence) or not 0.0 <= confidence <= 1.0:
                raise ValueError("Độ tin cậy của đề xuất phải nằm trong khoảng 0 đến 1.")
            proposal_action = str(item.get("proposal_action", "cut_candidate" if item.get("enabled", True) else "review"))
            if action == "keep":
                proposal_action = "preserve_animation" if item.get("kind") == "silence" else "preserve_explanation"
            elif action == "fast":
                proposal_action = "shorten"
            elif not item.get("enabled", True):
                proposal_action = "review"
            if proposal_action not in {"keep", "cut_candidate", "shorten", "review", "preserve_animation", "preserve_explanation"}:
                raise ValueError(f"proposal_action không hợp lệ: {proposal_action!r}")
            raw_evidence = item.get("source_evidence", {})
            evidence: dict[str, Any] = {}
            if isinstance(raw_evidence, dict):
                for key in (
                    "source", "audio_state", "window", "screen_activity_ratio",
                    "screen_activity_samples", "screen_sample_count", "motion_threshold",
                    "motion_preserved_by_pipeline", "transcript_words", "matched_rule",
                    "adjacent_silence_windows", "first_intro_sentence_start",
                    "previous_sentence_start", "current_sentence", "cta_occurrences",
                    "visual_motion_pixels", "visual_motion_threshold", "writing_motion_preserved",
                    "kind",
                ):
                    value = raw_evidence.get(key)
                    if isinstance(value, (str, bool, int, float)) and (not isinstance(value, float) or math.isfinite(value)):
                        evidence[key] = value
                    elif isinstance(value, list) and len(value) <= 8:
                        numeric = [float(part) for part in value if isinstance(part, (int, float)) and math.isfinite(float(part))]
                        if len(numeric) == len(value):
                            evidence[key] = numeric
            row = {**span(item, length), "kind": str(item.get("kind", "manual")),
                   "reason": str(item.get("reason", ""))[:500], "text": str(item.get("text", ""))[:1000],
                   "action": action, "proposal_action": proposal_action,
                   "confidence": round(confidence, 3), "source_evidence": evidence,
                   "review_status": "pending"}
            if reviewed:
                row["review_status"] = "approved" if action == "keep" or row["enabled"] else "rejected"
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
        return {"clips": [{"id": f"k{i}", **span(c, final), "title": str(c["title"])[:120]}
                          for i, c in enumerate(data["clips"], 1)]}
    if name == "publish":
        chapters = sorted(({"time": max(0.0, float(c["time"])), "title": str(c["title"]).strip()}
                           for c in data["chapters"] if str(c["title"]).strip()), key=lambda c: c["time"])
        candidates = []
        for item in data.get("thumbnail_candidates", []):
            try:
                at, score = float(item["time"]), float(item.get("score", 0))
            except (KeyError, TypeError, ValueError):
                continue
            if 0 <= at < final and len(candidates) < 10:
                candidates.append({"time": round(at, 2), "score": round(score, 3)})
        return {"title": str(data["title"]).strip()[:100], "description": str(data["description"]),
                "hashtags": [str(t).lstrip("#").strip() for t in data["hashtags"] if str(t).strip("# ")],
                "chapters": chapters,
                "thumbnail_time": min(final - 0.1, max(0.0, float(data["thumbnail_time"]))),
                "thumbnail_candidates": candidates}
    raise ValueError(name)
