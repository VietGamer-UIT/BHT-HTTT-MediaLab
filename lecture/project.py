"""Project workspace, ffmpeg helpers and the cut timeline."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path
from typing import Any, Iterable, Optional

from lib.checkpoint import init_project, read_checkpoint, write_checkpoint
from lib.paths import PROJECTS_DIR
from lib.pipeline_loader import load_pipeline
from lecture.editing_contracts import validate_cut_proposals, validate_keep_timeline

PIPELINE = "lecture-edit"
FAST = 8  # legacy action='fast' means x8 unless an explicit speed is stored
SPEEDS = (2, 4, 8)
FPS = 30  # every cut lands on this grid, so picture and sound stay aligned


PROCESS_TIMEOUT_SECONDS = 4 * 60 * 60


def run(
    cmd: list[str],
    cwd: Optional[Path] = None,
    *,
    timeout: float = PROCESS_TIMEOUT_SECONDS,
) -> str:
    cmd = [shutil.which(cmd[0]) or cmd[0], *map(str, cmd[1:])]
    try:
        proc = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
            stdin=subprocess.DEVNULL, timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError(f"{Path(cmd[0]).stem} vượt timeout {timeout:g}s; process đã bị dừng.") from exc
    if proc.returncode != 0:
        raise RuntimeError(f"{Path(cmd[0]).stem} lỗi: {(proc.stderr or proc.stdout)[-1500:]}")
    return proc.stdout


def ffmpeg(
    *args: Any,
    cwd: Optional[Path] = None,
    timeout: float = PROCESS_TIMEOUT_SECONDS,
) -> None:
    run(["ffmpeg", "-y", "-v", "error", *args], cwd=cwd, timeout=timeout)


def probe(path: Path) -> dict[str, Any]:
    info = json.loads(run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)]
    ))
    video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    audio = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    if not video or not audio:
        raise ValueError("File cần có cả hình và tiếng.")
    return {
        "duration": float(info["format"]["duration"]),
        "video_duration": float(video.get("duration") or info["format"]["duration"]),
        "audio_duration": float(audio.get("duration") or info["format"]["duration"]),
        "video_start_time": float(video.get("start_time") or 0.0),
        "audio_start_time": float(audio.get("start_time") or 0.0),
        "width": int(video["width"]),
        "height": int(video["height"]),
        "video_codec": video["codec_name"],
        "audio_codec": audio["codec_name"],
        "frame_rate": video["avg_frame_rate"],
        "size_bytes": int(info["format"]["size"]),
    }


def slugify(name: str) -> str:
    text = unicodedata.normalize("NFD", name.lower().replace("đ", "d"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    slug = re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:60].strip("-")
    return slug or "lecture"


def _save_ingest(project: "Project", info: dict[str, Any]) -> None:
    """Persist media metadata separately from the full, local-only script text."""
    found = dict(info)
    documents = found.pop("documents", [])
    found["documents"] = [
        {key: value for key, value in document.items() if key != "text"}
        for document in documents
    ]
    project.save("source", found)
    combined = "\n\n".join(
        f"## {document['name']}\n\n{document['text']}"
        for document in documents
    )
    project.save("script", {"documents": documents, "text": combined})


class Project:
    """One recording. Artifacts are JSON files; stage state is the checkpoints."""

    def __init__(self, slug: str):
        if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,58}[a-z0-9])?", slug):
            raise ValueError("Tên project không hợp lệ. Chỉ dùng chữ thường, số và dấu gạch nối (tối đa 60 ký tự).")
        root = Path(PROJECTS_DIR).resolve()
        project_dir = (root / slug).resolve()
        if project_dir.parent != root:
            raise ValueError("Thư mục project phải nằm trực tiếp bên trong thư mục projects.")
        self.slug = slug
        self.dir = project_dir
        self.artifacts = self.dir / "artifacts"
        self.work = self.dir / "work"
        self.renders = self.dir / "renders"

    @classmethod
    def create(cls, source: Path, slug: Optional[str] = None) -> "Project":
        from lecture.join import scan_folder

        source = source.resolve()
        if not source.exists():
            raise FileNotFoundError(f"Không thấy file hoặc thư mục: {source}")
        project = cls(slugify(slug) if slug else slugify(source.name if source.is_dir() else source.stem))
        if (project.artifacts / "source.json").is_file():
            saved = project.load("source")
            if Path(saved.get("origin", saved["path"])) != source:
                raise ValueError(
                    f"Project '{project.slug}' đang dùng một file khác. Đặt tên mới bằng --name."
                )
            if source.is_dir() and "items" in saved:
                found = scan_folder(source)
                old_media = sorted(
                    (item["name"], item["bytes"], item.get("mtime_ns"))
                    for item in saved.get("items", [])
                )
                new_media = sorted(
                    (item["name"], item["bytes"], item.get("mtime_ns"))
                    for item in found.get("items", [])
                )
                inventory_changed = (
                    saved.get("ingest_schema") != found.get("ingest_schema")
                    or saved.get("inventory_signature") != found.get("inventory_signature")
                    or not (project.artifacts / "script.json").is_file()
                )
                if inventory_changed:
                    options = project.load("options", {})
                    if old_media != new_media:
                        options.pop("order", None)
                    project.save("options", options)
                    _save_ingest(project, found)
                    project.reopen("ingest")
            elif not (project.artifacts / "script.json").is_file():
                project.save("script", {"documents": [], "text": ""})
            return project

        info = scan_folder(source)
        init_project(project.slug, title=source.stem, pipeline_type=PIPELINE, pipeline_dir=PROJECTS_DIR)
        _save_ingest(project, info)
        return project

    @property
    def source(self) -> Path:
        return Path(self.load("source")["path"])

    def load(self, name: str, default: Any = None) -> Any:
        path = self.artifacts / f"{name}.json"
        if not path.is_file() and default is not None:
            return default
        return json.loads(path.read_text(encoding="utf-8"))

    def save(self, name: str, data: Any) -> None:
        self.artifacts.mkdir(parents=True, exist_ok=True)
        path = self.artifacts / f"{name}.json"
        partial = path.with_suffix(".part")
        partial.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        partial.replace(path)

    # --- stage state -------------------------------------------------------

    def status(self, stage: str) -> Optional[str]:
        checkpoint = read_checkpoint(PROJECTS_DIR, self.slug, stage)
        return checkpoint["status"] if checkpoint else None

    def mark(self, stage: str, status: str, approved: bool = False) -> None:
        write_checkpoint(
            PROJECTS_DIR, self.slug, stage, status, {}, pipeline_type=PIPELINE,
            human_approved=approved, cost_snapshot={"total_spent_usd": 0.0},
        )

    def reopen(self, stage: str) -> None:
        """Go back to `stage`; it and everything after it must be approved again."""
        names = stages()
        from lecture.media_manifest import record_stage

        for name in reversed(names[names.index(stage):]):
            if self.status(name):
                self.mark(name, "in_progress")
                if name == "package":
                    publish = self.load("publish", {})
                    if publish:
                        publish["thumbnail_review_status"] = "pending"
                        self.save("publish", publish)
                record_stage(self, name, "in_progress", details={"reopened": True})

    # --- timeline ----------------------------------------------------------

    def keeps(self) -> list[tuple[int, int, int]]:
        """Kept ranges as (first frame, end frame, speed) of the source, at FPS."""
        duration = float(self.load("source")["duration"])
        total = int(duration * FPS)
        cuts = self.load("cuts", {"cuts": []})["cuts"]
        validate_cut_proposals(cuts, duration)
        return validate_keep_timeline(keeps_from_cuts(total, cuts), total)


def keep_ranges(total: int, cuts: Iterable[tuple[float, float]]) -> list[tuple[int, int]]:
    result, position = [], 0
    for start, end in sorted((round(a * FPS), round(b * FPS)) for a, b in cuts):
        if start > position:
            result.append((position, min(start, total)))
        position = max(position, end)
    if position < total:
        result.append((position, total))
    return [(a, b) for a, b in result if b > a]



def merge_intervals(intervals: Iterable[tuple[int, int]]) -> list[tuple[int, int]]:
    """Merge overlapping or adjacent half-open frame intervals."""
    merged: list[list[int]] = []
    for start, end in sorted((int(a), int(b)) for a, b in intervals if b > a):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(start, end) for start, end in merged]


def subtract_intervals(intervals: Iterable[tuple], blocked: Iterable[tuple[int, int]]) -> list[tuple]:
    """Subtract blocked frame intervals while preserving any interval metadata."""
    exclusions = merge_intervals(blocked)
    result: list[tuple] = []
    for interval in sorted(intervals, key=lambda item: (item[0], item[1])):
        start, end, *metadata = interval
        cursor = int(start)
        end = int(end)
        for left, right in exclusions:
            if right <= cursor:
                continue
            if left >= end:
                break
            if left > cursor:
                result.append((cursor, min(left, end), *metadata))
            cursor = max(cursor, right)
            if cursor >= end:
                break
        if cursor < end:
            result.append((cursor, end, *metadata))
    return result


def _normalise_fast(fast: Iterable[tuple]) -> list[tuple[int, int, int]]:
    """Normalize legacy (start, end) and explicit (start, end, speed) intervals."""
    rows: list[tuple[int, int, int]] = []
    for item in fast:
        if len(item) == 2:
            start, end = item
            speed = FAST
        elif len(item) >= 3:
            start, end, speed = item[:3]
        else:
            raise ValueError("Đoạn tua nhanh cần có mốc bắt đầu và kết thúc.")
        if type(speed) is not int or speed not in SPEEDS:
            raise ValueError(f"Tốc độ tua nhanh chỉ được chọn x2, x4 hoặc x8 (nhận {speed!r}).")
        start, end = int(start), int(end)
        if end > start:
            rows.append((start, end, speed))

    merged: list[list[int]] = []
    for start, end, speed in sorted(rows):
        if merged and start < merged[-1][1]:
            if speed != merged[-1][2]:
                raise ValueError("Hai đoạn tua nhanh chồng lấn nhưng chọn tốc độ khác nhau. Hãy chỉnh lại mốc thời gian.")
            merged[-1][1] = max(merged[-1][1], end)
        elif merged and start == merged[-1][1] and speed == merged[-1][2]:
            merged[-1][1] = end
        else:
            merged.append([start, end, speed])
    return [(start, end, speed) for start, end, speed in merged]


def keeps_from_cuts(total: int, cuts: list[dict[str, Any]]) -> list[tuple[int, int, int]]:
    """Build the final timeline. Explicit keep overrides cut/fast; cut wins over fast."""
    if type(total) is not int or total <= 0:
        raise ValueError("Timeline duration must be a positive frame count.")
    validate_cut_proposals(cuts, total / FPS)
    enabled = [cut for cut in cuts if cut.get("enabled", True)]
    removed: list[tuple[int, int]] = []
    overrides: list[tuple[int, int]] = []
    fast: list[tuple[int, int, int]] = []

    for cut in enabled:
        start = max(0, round(float(cut["start"]) * FPS))
        end = min(total, round(float(cut["end"]) * FPS))
        if end <= start:
            continue
        action = cut.get("action", "cut")
        if action == "keep":
            overrides.append((start, end))
        elif action == "cut":
            removed.append((start, end))
        elif action == "fast":
            fast.append((start, end, cut.get("speed", FAST)))
        else:
            raise ValueError(f"Cách xử lý đoạn không hợp lệ: {action!r}")

    overrides = merge_intervals(overrides)
    removed = subtract_intervals(merge_intervals(removed), overrides)
    fast = subtract_intervals(fast, overrides)
    fast = subtract_intervals(fast, removed)
    normalized_fast = _normalise_fast(fast)

    keeps = keep_ranges(total, [(start / FPS, end / FPS) for start, end in removed])
    return validate_keep_timeline(speed_up(keeps, normalized_fast), total)


def speed_up(keeps: list[tuple[int, int]], fast: list[tuple]) -> list[tuple[int, int, int]]:
    """Split kept ranges into normal-speed and explicitly sped-up frame ranges.

    Two-item legacy intervals retain the historical x8 behavior.
    """
    result: list[tuple[int, int, int]] = []
    intervals = _normalise_fast(fast)
    for start_keep, end_keep in keeps:
        cursor = start_keep
        for start, end, speed in intervals:
            if end <= cursor or start >= end_keep:
                continue
            first, last = max(cursor, start), min(end_keep, end)
            if first > cursor:
                result.append((cursor, first, 1))
            if last > first:
                result.append((first, last, speed))
                cursor = last
        if end_keep > cursor:
            result.append((cursor, end_keep, 1))
    return result


def speed_of(keep: tuple) -> int:
    return keep[2] if len(keep) > 2 else 1


def frames_of(keep: tuple) -> int:
    """Length of a kept range in the finished video."""
    return -(-(keep[1] - keep[0]) // speed_of(keep))


def to_output(keeps: list[tuple], seconds: float) -> float:
    """Source time -> time in the cut video. A removed moment maps to its cut point."""
    frame, output = seconds * FPS, 0
    for keep in keeps:
        a, b = keep[:2]
        if frame < a:
            break
        if frame < b:
            return (output + (frame - a) / speed_of(keep)) / FPS
        output += frames_of(keep)
    return output / FPS


def stages() -> list[str]:
    return [s["name"] for s in load_pipeline(PIPELINE)["stages"]]


def gated(stage: str) -> bool:
    return next(s for s in load_pipeline(PIPELINE)["stages"] if s["name"] == stage)["human_approval_default"]
