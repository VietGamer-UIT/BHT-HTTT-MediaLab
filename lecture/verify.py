"""Measure the finished video instead of trusting the render."""

from __future__ import annotations

import math
import re
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any

import numpy as np

from lecture.analyze import Log, loudness, sentences, speech_wav
from lecture.project import FPS, Project, ffmpeg, frames_of, probe, speed_of, to_output

HEARD = -42.0  # the mix puts speech near -16 dB
CLIP_SAMPLE_LIMIT = 32760
CLIP_RATIO_LIMIT = 0.00001


def audio_peak_stats(path: Path) -> tuple[float, float]:
    """Return decoded PCM sample peak (dBFS) and near-full-scale sample ratio."""
    peak = 0
    near_full = 0
    count = 0
    with wave.open(str(path), "rb") as audio:
        if audio.getsampwidth() != 2:
            raise ValueError("Audio peak QA expects 16-bit PCM WAV.")
        while True:
            chunk = audio.readframes(audio.getframerate() * 10)
            if not chunk:
                break
            samples = np.frombuffer(chunk, dtype="<i2").astype(np.int32)
            if not samples.size:
                continue
            magnitudes = np.abs(samples)
            peak = max(peak, int(magnitudes.max()))
            near_full += int(np.count_nonzero(magnitudes >= CLIP_SAMPLE_LIMIT))
            count += int(samples.size)
    peak_dbfs = 20 * math.log10(peak / 32768) if peak else -120.0
    return peak_dbfs, near_full / max(1, count)


def clock(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def verify(project: Project, keeps: list, cards: dict[str, int], log: Log) -> list[dict[str, Any]]:
    """Every check with its result, good or bad, for the person who approves the video."""
    final = project.renders / "final.mp4"
    info, checks = probe(final), []

    def result(good: bool, text: str) -> None:
        checks.append({"ok": bool(good), "text": text})

    log("Kiểm chứng: đọc lại toàn bộ video")
    expected = (sum(map(frames_of, keeps)) + sum(cards.values())) / FPS
    try:
        proc = subprocess.run(
            [shutil.which("ffmpeg") or "ffmpeg", "-v", "info", "-nostats", "-i", str(final),
             "-vf", "scale=320:-2,blackdetect=d=1.5:pix_th=0.05", "-f", "null", "-"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            stdin=subprocess.DEVNULL, timeout=4 * 60 * 60,
        )
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError("Media QA vượt timeout 4 giờ; FFmpeg process đã bị dừng.") from exc
    broken = proc.returncode or re.search(r"error while decoding|corrupt|invalid data", proc.stderr, re.IGNORECASE)
    result(not broken, "File có đoạn bị hỏng" if broken else "File đọc được từ đầu tới cuối")
    result(abs(info["duration"] - expected) < 0.15,
           f"Thời lượng {info['duration']:.1f} giây, phần được giữ dài {expected:.1f} giây")
    stream_duration_delta = abs(info["video_duration"] - info["audio_duration"])
    stream_start_delta = abs(info.get("video_start_time", 0.0) - info.get("audio_start_time", 0.0))
    result(stream_duration_delta <= 0.15,
           f"Chênh lệch thời lượng stream hình/tiếng {stream_duration_delta:.3f}s")
    result(stream_start_delta <= 0.15,
           f"Chênh lệch mốc bắt đầu stream hình/tiếng {stream_start_delta:.3f}s")
    black = re.findall(r"black_start:([\d.]+)", proc.stderr)
    result(not black, "Hình đen lúc " + ", ".join(clock(float(b)) for b in black[:8]) if black else "Không có đoạn hình đen")

    log("Kiểm chứng: so từng câu nói với bản gốc")
    sound = project.work / "final16k.wav"
    ffmpeg("-i", final, "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", sound)
    level = loudness(sound)
    peak_dbfs, near_full_ratio = audio_peak_stats(sound)
    result(
        near_full_ratio <= CLIP_RATIO_LIMIT,
        f"Sample peak {peak_dbfs:.1f} dBFS; {near_full_ratio:.5%} mẫu gần full-scale "
        + ("(có nguy cơ clipping, cần nghe lại)" if near_full_ratio > CLIP_RATIO_LIMIT else "(không phát hiện clipping đáng kể)"),
    )
    sound.unlink()
    original = loudness(speech_wav(project))
    voiced = np.percentile(original, 90) - 26  # as far below speech as HEARD is in the mix
    offset = cards.get("intro", 0) / FPS
    heard, lost, removed = 0, [], []
    for word in project.load("transcript")["words"]:
        middle = (word["s"] + min(word["e"], word["s"] + 1)) / 2
        home = next((k for k in keeps if k[0] <= middle * FPS < k[1]), None)
        if home is None or speed_of(home) > 1:
            removed.append(word)
            continue
        # The whole word: Whisper often stretches one into the silence after it.
        first, last = (int((to_output(keeps, t) + offset) * 20) for t in (word["s"], word["e"]))
        near = level[max(0, first - 1): last + 2]
        before = original[max(0, int(word["s"] * 20) - 1): int(word["e"] * 20) + 2]
        if len(near) and near.max() > HEARD:
            heard += 1
        elif len(before) and before.max() > voiced:  # else the recording is silent there too: a wrong word time
            lost.append(word)
    where = ", ".join(clock(to_output(keeps, s["start"]) + offset) for s in sentences(lost)[:8])
    result(not lost, f"Nghe được {heard}/{heard + len(lost)} từ của phần được giữ" + (f". Nghe lại lúc {where}" if lost else ""))
    cut = sentences(removed)
    result(not cut, f"{len(cut)} câu nằm trong đoạn bị cắt, xem có đúng ý không: " + "; ".join(
        f"{clock(s['start'])} “{s['text'][:60]}”" for s in cut[:6]) if cut else "Không có lời nói nào nằm trong đoạn bị cắt")
    body = level[int(offset * 20): len(level) - int(cards.get("outro", 0) / FPS * 20)]
    if len(body):
        speech, floor = np.percentile(body, 90), np.percentile(body, 5)
        result(-26 < speech < -8, f"Giọng nói ở mức {speech:.0f} dB, nền lúc im lặng {max(floor, -90):.0f} dB")
        edges = np.flatnonzero(np.diff(np.concatenate([[0], body < -50, [0]])))
        gaps = [(a / 20, (b - a) / 20) for a, b in edges.reshape(-1, 2) if b - a > 120]
        result(not gaps, "Còn khoảng lặng dài lúc " + ", ".join(f"{clock(a + offset)} ({n:.0f} giây)" for a, n in gaps[:8])
               if gaps else "Không còn khoảng lặng nào quá 6 giây")
    return checks
