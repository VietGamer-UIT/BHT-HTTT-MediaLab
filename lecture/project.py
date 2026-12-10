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

PIPELINE = "lecture-edit"
FAST = 8  # silent writing plays at this speed
FPS = 30  # every cut lands on this grid, so picture and sound stay aligned


def run(cmd: list[str], cwd: Optional[Path] = None) -> str:
    cmd = [shutil.which(cmd[0]) or cmd[0], *map(str, cmd[1:])]
    proc = subprocess.run(
        cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
        stdin=subprocess.DEVNULL,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"{Path(cmd[0]).stem} lỗi: {(proc.stderr or proc.stdout)[-1500:]}")
    return proc.stdout


def ffmpeg(*args: Any, cwd: Optional[Path] = None) -> None:
    run(["ffmpeg", "-y", "-v", "error", *args], cwd=cwd)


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
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:60] or "lecture"


class Project:
    """One recording. Artifacts are JSON files; stage state is the checkpoints."""

    def __init__(self, slug: str):
        self.slug = slug
        self.dir = PROJECTS_DIR / slug
        self.artifacts = self.dir / "artifacts"
        self.work = self.dir / "work"
        self.renders = self.dir / "renders"

    @classmethod
    def create(cls, source: Path, slug: Optional[str] = None) -> "Project":
        from lecture.join import scan_folder

        source = source.resolve()
        if not source.exists():
            raise FileNotFoundError(f"Không thấy file hoặc thư mục: {source}")
        project = cls(slug or slugify(source.name if source.is_dir() else source.stem))
        if (project.artifacts / "source.json").is_file():
            saved = project.load("source")
            if Path(saved.get("origin", saved["path"])) != source:
                raise ValueError(
                    f"Project '{project.slug}' đang dùng một file khác. Đặt tên mới bằng --name."
                )
            if source.is_dir() and "items" in saved:
                found = scan_folder(source)
                files = [[(i["name"], i["bytes"]) for i in s["items"]] for s in (found, saved)]
                if sorted(files[0]) != sorted(files[1]):  # clips were added, replaced or removed
                    options = project.load("options", {})
                    options.pop("order", None)
                    project.save("options", options)
                    project.save("source", found)
                    project.reopen("ingest")
            return project
        info = scan_folder(source)
        init_project(project.slug, title=source.stem, pipeline_type=PIPELINE, pipeline_dir=PROJECTS_DIR)
        project.save("source", info)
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
        for name in reversed(names[names.index(stage):]):
            if self.status(name):
                self.mark(name, "in_progress")

    # --- timeline ----------------------------------------------------------

    def keeps(self) -> list[tuple[int, int, int]]:
        """Kept ranges as (first frame, end frame, speed) of the source, at FPS."""
        total = int(self.load("source")["duration"] * FPS)
        cuts = [c for c in self.load("cuts", {"cuts": []})["cuts"] if c["enabled"]]
        fast = [(round(c["start"] * FPS), round(c["end"] * FPS)) for c in cuts if c.get("action") == "fast"]
        return speed_up(keep_ranges(total, [(c["start"], c["end"]) for c in cuts if c.get("action") != "fast"]), fast)


def keep_ranges(total: int, cuts: Iterable[tuple[float, float]]) -> list[tuple[int, int]]:
    result, position = [], 0
    for start, end in sorted((round(a * FPS), round(b * FPS)) for a, b in cuts):
        if start > position:
            result.append((position, min(start, total)))
        position = max(position, end)
    if position < total:
        result.append((position, total))
    return [(a, b) for a, b in result if b > a]


def speed_up(keeps: list[tuple[int, int]], fast: list[tuple[int, int]]) -> list[tuple[int, int, int]]:
    """Split the kept ranges so that each `fast` stretch plays at FAST times the speed."""
    result = []
    for a, b in keeps:
        for start, end in sorted(fast):
            start, end = max(a, start), min(b, end)
            if end - start < FPS:
                continue
            if start > a:
                result.append((a, start, 1))
            result.append((start, end, FAST))
            a = end
        if b > a:
            result.append((a, b, 1))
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
