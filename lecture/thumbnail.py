"""Choose attractive still frames from the finished video without adding artwork."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np


def score_frame(frame: np.ndarray) -> float | None:
    """Sharpness, contrast and exposure score; reject blank, black and blown-out frames."""
    if frame is None or frame.size == 0:
        return None
    height, width = frame.shape[:2]
    scale = min(1.0, 320.0 / max(height, width))
    small = cv2.resize(
        frame,
        (max(1, round(width * scale)), max(1, round(height * scale))),
        interpolation=cv2.INTER_AREA,
    ) if scale < 1.0 else frame
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    brightness = float(gray.mean())
    contrast = float(gray.std())
    if brightness < 28 or brightness > 232 or contrast < 14:
        return None
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    exposure = max(0.0, 1.0 - abs(brightness - 126.0) / 126.0)
    return round(math.log1p(sharpness) * 3.0 + contrast * 0.8 + exposure * 12.0, 3)


def choose_thumbnail_candidates(
    video: Path,
    *,
    intro_seconds: float = 0.0,
    outro_seconds: float = 0.0,
    limit: int = 5,
    sample_every: float = 2.0,
    min_spacing: float = 8.0,
) -> list[dict[str, Any]]:
    """Sample the real rendered footage, avoid branding cards, and rank diverse moments."""
    capture = cv2.VideoCapture(str(video))
    if not capture.isOpened():
        raise RuntimeError(f"Không mở được video để chọn thumbnail: {video}")
    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0)
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if fps <= 0 or frame_count <= 0:
        capture.release()
        raise RuntimeError("Không đọc được FPS/thời lượng để chọn thumbnail.")

    duration = frame_count / fps
    start = max(0.0, intro_seconds + 1.0)
    end = max(start, duration - max(0.0, outro_seconds) - 1.0)
    step = max(1, round(fps * sample_every))
    ranked: list[dict[str, Any]] = []
    for frame_number in range(round(start * fps), min(frame_count, round(end * fps)), step):
        capture.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        ok, frame = capture.read()
        if not ok:
            continue
        score = score_frame(frame)
        if score is not None:
            ranked.append({"time": round(frame_number / fps, 2), "score": score})
    capture.release()

    selected: list[dict[str, Any]] = []
    for item in sorted(ranked, key=lambda row: row["score"], reverse=True):
        if all(abs(item["time"] - chosen["time"]) >= min_spacing for chosen in selected):
            selected.append(item)
        if len(selected) >= limit:
            break
    return sorted(selected, key=lambda row: row["score"], reverse=True)


def extract_thumbnail(video: Path, timestamp: float, output: Path) -> Path:
    """Export an untouched video frame; no title panel, rectangle, logo or text overlay."""
    output.parent.mkdir(parents=True, exist_ok=True)
    import subprocess

    completed = subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-ss", f"{max(0.0, timestamp):.3f}",
            "-i", str(video), "-frames:v", "1", "-q:v", "2", str(output),
        ],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if completed.returncode != 0 or not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("Không trích xuất được frame thumbnail: " + (completed.stderr[-1000:] or "không có thông tin lỗi"))
    return output
