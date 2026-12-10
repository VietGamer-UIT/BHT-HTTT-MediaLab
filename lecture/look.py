"""Even out exposure, white balance and sharpness between cameras."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional

import numpy as np


def measure(path: Path, seconds: float) -> Optional[dict]:
    frames = []
    for i in range(8):
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", f"{seconds * (i + 0.5) / 8:.2f}", "-i", str(path), "-frames:v", "1",
             "-vf", "scale=160:90", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            capture_output=True, stdin=subprocess.DEVNULL).stdout
        if len(raw) == 160 * 90 * 3:
            frames.append(np.frombuffer(raw, np.uint8).reshape(-1, 3) / 255)
    if not frames:
        return None
    pixels = np.concatenate(frames)
    light = pixels @ [0.2126, 0.7152, 0.0722]
    bright = pixels[light >= np.percentile(light, 95)].mean(axis=0)
    low, high = min(float(np.percentile(light, 1)), 0.12), max(float(np.percentile(light, 99)), 0.6)
    middle = min(0.95, max(0.05, (float(np.median(light)) - low) / (high - low)))
    return {"low": low, "high": high, "middle": middle, "white": [float(v) for v in bright]}


def correction(stats: Optional[dict], target: float) -> str:
    """Filters that bring one clip to the shared look. Gentle: a wrong guess must still look natural."""
    if not stats:
        return ""
    white = np.array(stats["white"])
    ratio = white / max(white.max(), 1e-3)
    # Strongly coloured highlights are a coloured object, not a colour cast.
    ratio = np.clip(ratio, 0.88, 1) if ratio.min() > 0.72 else np.ones(3)
    tops = [max(stats["low"] + 0.3, stats["high"] * r) for r in ratio]
    gamma = float(np.clip(np.log(stats["middle"]) / np.log(min(0.95, max(0.05, target))), 0.8, 1.25))
    levels = ":".join(f"{c}imin={stats['low']:.3f}:{c}imax={t:.3f}" for c, t in zip("rgb", tops))
    return f"hqdn3d=1.5:1.5:4:4,colorlevels={levels},eq=gamma={gamma:.3f},unsharp=5:5:0.6:3:3:0,"
