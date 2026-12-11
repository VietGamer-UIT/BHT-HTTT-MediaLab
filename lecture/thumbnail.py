"""Choose attractive still frames from the finished video without adding artwork.

Uses FFmpeg + Pillow/NumPy so thumbnail scoring does not require OpenCV or a GPU.
"""

from __future__ import annotations

import io
import math
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


def score_frame(frame: np.ndarray) -> float | None:
    """Sharpness, contrast and exposure score; input is an RGB image array."""
    if frame is None or frame.size == 0:
        return None
    rgb = np.asarray(frame, dtype=np.uint8)
    if rgb.ndim != 3 or rgb.shape[2] < 3:
        return None
    image = Image.fromarray(rgb[:, :, :3], mode="RGB")
    width, height = image.size
    scale = min(1.0, 640.0 / max(width, height))
    if scale < 1.0:
        image = image.resize(
            (max(1, round(width * scale)), max(1, round(height * scale))),
            Image.Resampling.LANCZOS,
        )
    gray = np.asarray(image.convert("L"), dtype=np.float32)
    brightness = float(gray.mean())
    contrast = float(gray.std())
    if brightness < 28 or brightness > 232 or contrast < 14:
        return None

    # Four-neighbour Laplacian variance approximates local detail/sharpness.
    laplacian = (
        np.roll(gray, 1, axis=0)
        + np.roll(gray, -1, axis=0)
        + np.roll(gray, 1, axis=1)
        + np.roll(gray, -1, axis=1)
        - 4.0 * gray
    )
    sharpness = float(laplacian.var())
    exposure = max(0.0, 1.0 - abs(brightness - 126.0) / 126.0)
    return round(math.log1p(sharpness) * 3.0 + contrast * 0.8 + exposure * 12.0, 3)


def _probe_duration(video: Path) -> float:
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(video),
            ],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
        )
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError("ffprobe thumbnail duration check timed out after 30s.") from exc
    if result.returncode != 0:
        raise RuntimeError("Không đọc được thời lượng video: " + result.stderr[-1000:])
    try:
        duration = float(result.stdout.strip())
    except ValueError as exc:
        raise RuntimeError("Video không có duration hợp lệ.") from exc
    if duration <= 0:
        raise RuntimeError("Video có duration không hợp lệ.")
    return duration


def _decode_mjpeg_frames(data: bytes) -> list[np.ndarray]:
    """Decode concatenated JPEG frames emitted by FFmpeg image2pipe."""
    frames: list[np.ndarray] = []
    start = 0
    while True:
        soi = data.find(b"\xff\xd8", start)
        if soi < 0:
            break
        eoi = data.find(b"\xff\xd9", soi + 2)
        if eoi < 0:
            break
        payload = data[soi : eoi + 2]
        try:
            with Image.open(io.BytesIO(payload)) as image:
                frames.append(np.asarray(image.convert("RGB")).copy())
        except OSError:
            pass
        start = eoi + 2
    return frames


def choose_thumbnail_candidates(
    video: Path,
    *,
    intro_seconds: float = 0.0,
    outro_seconds: float = 0.0,
    limit: int = 5,
    sample_every: float = 2.0,
    min_spacing: float = 8.0,
) -> list[dict[str, Any]]:
    """Sample real frames in one FFmpeg pass, skip brand cards, and rank diverse moments."""
    video = Path(video)
    if not video.is_file():
        raise FileNotFoundError(f"Không tìm thấy video để chọn thumbnail: {video}")
    if limit < 1 or sample_every <= 0:
        raise ValueError("limit phải >= 1 và sample_every phải > 0.")

    duration = _probe_duration(video)
    start = max(0.0, intro_seconds + 1.0)
    end = max(start, duration - max(0.0, outro_seconds) - 1.0)
    sample_duration = end - start
    fallback_time = min(max(duration * 0.5, 0.0), max(0.0, duration - 0.1))
    if sample_duration < 0.5:
        return [{
            "time": round(fallback_time, 2), "score": 0.0, "fallback": True,
            "reason": "Không còn cảnh đủ dài ngoài intro/outro; chọn frame giữa video để con người duyệt.",
            "review_status": "pending", "approved": False,
        }]

    scale_filter = "scale=w='min(640,iw)':h=-2:flags=lanczos"
    filters = f"fps=1/{sample_every},{scale_filter}"
    try:
        completed = subprocess.run(
            [
                "ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", str(video),
                "-t", f"{sample_duration:.3f}", "-vf", filters, "-an",
                "-q:v", "4", "-f", "image2pipe", "-vcodec", "mjpeg", "pipe:1",
            ],
            capture_output=True, timeout=30 * 60,
        )
    except subprocess.TimeoutExpired:
        return [{
            "time": round(fallback_time, 2), "score": 0.0, "fallback": True,
            "reason": "Trích frame vượt timeout 30 phút; dùng frame dự phòng để con người duyệt.",
            "review_status": "pending", "approved": False,
        }]
    if completed.returncode != 0:
        error = completed.stderr.decode("utf-8", errors="replace")[-1000:]
        return [{
            "time": round(fallback_time, 2), "score": 0.0, "fallback": True,
            "reason": "FFmpeg không trích được frame ứng viên: " + (error or "unknown error"),
            "review_status": "pending", "approved": False,
        }]

    frames = _decode_mjpeg_frames(completed.stdout)
    ranked: list[dict[str, Any]] = []
    for index, frame in enumerate(frames):
        score = score_frame(frame)
        if score is not None:
            ranked.append({
                "time": round(start + index * sample_every, 2),
                "score": score,
                "fallback": False,
                "review_status": "pending",
                "approved": False,
            })

    if not ranked:
        return [{
            "time": round(fallback_time, 2), "score": 0.0, "fallback": True,
            "reason": "Không frame nào vượt ngưỡng exposure/contrast/sharpness; frame dự phòng cần người duyệt.",
            "review_status": "pending", "approved": False,
        }]

    selected: list[dict[str, Any]] = []
    for item in sorted(ranked, key=lambda row: row["score"], reverse=True):
        if all(abs(item["time"] - chosen["time"]) >= min_spacing for chosen in selected):
            selected.append(item)
        if len(selected) >= limit:
            break
    return sorted(selected, key=lambda row: row["score"], reverse=True)


def extract_thumbnail(video: Path, timestamp: float, output: Path) -> Path:
    """Export an untouched, verified frame; no title panel, logo or text overlay."""
    timestamp = float(timestamp)
    if not math.isfinite(timestamp) or timestamp < 0:
        raise ValueError("Thumbnail timestamp must be finite and non-negative.")
    duration = _probe_duration(Path(video))
    if timestamp >= duration:
        raise ValueError("Thumbnail timestamp exceeds the source duration.")
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        completed = subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-ss", f"{timestamp:.3f}",
                "-i", str(video), "-frames:v", "1", "-q:v", "2", str(output),
            ],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
        )
    except subprocess.TimeoutExpired as exc:
        output.unlink(missing_ok=True)
        raise TimeoutError("Thumbnail extraction timed out after 120s.") from exc
    if completed.returncode != 0 or not output.is_file() or output.stat().st_size == 0:
        output.unlink(missing_ok=True)
        raise RuntimeError("Không trích xuất được frame thumbnail: " + (completed.stderr[-1000:] or "không có thông tin lỗi"))
    try:
        with Image.open(output) as image:
            image.verify()
        with Image.open(output) as image:
            if image.width < 16 or image.height < 16:
                raise ValueError("Thumbnail dimensions are too small.")
    except (OSError, ValueError) as exc:
        output.unlink(missing_ok=True)
        raise RuntimeError(f"Thumbnail image is corrupt or invalid: {exc}") from exc
    return output
