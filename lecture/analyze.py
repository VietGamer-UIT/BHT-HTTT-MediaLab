"""Transcript, screen activity and face tiles of a long recording."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any, Callable

import numpy as np

from lecture.project import Project, ffmpeg, run
from lecture.glossary import apply_glossary, glossary_hotwords
from lecture.resource_profile import resolve_profile
from lib.models import face_model, whisper_model
from lib.paths import REPO_ROOT

RATE = 16000
CHUNK_SECONDS = 600
WHISPER_SIZE = "large-v3-turbo"  # "small" is faster but mishears most Vietnamese technical terms
SCAN_STEP = 2.0  # seconds between sampled frames
Log = Callable[[str], None]


def speech_wav(project: Project) -> Path:
    path = project.work / "speech16k.wav"
    if not path.is_file():
        project.work.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".part.wav")
        ffmpeg("-i", project.source, "-map", "0:a:0", "-ac", "1",
               "-af", f"aresample={RATE}:async=1:first_pts=0", "-c:a", "pcm_s16le", partial)
        partial.replace(path)
    return path


def loudness(path: Path, window: float = 0.05) -> np.ndarray:
    """RMS level in dB for each 50 ms window, read in blocks."""
    levels = []
    with wave.open(str(path)) as audio:
        size = int(audio.getframerate() * window)
        while True:
            data = np.frombuffer(audio.readframes(size * 2000), dtype=np.int16).astype(np.float32) / 32768
            if len(data) < size:
                break
            blocks = data[: len(data) // size * size].reshape(-1, size)
            levels.append(20 * np.log10(np.sqrt((blocks**2).mean(axis=1)) + 1e-6))
    return np.concatenate(levels) if levels else np.zeros(0, dtype=np.float32)


def quiet_level(level: np.ndarray) -> float:
    """Estimate silence without collapsing low-dynamic-range recordings.

    When the 10th and 90th percentiles are close, the ordinary speech ceiling
    (speech - 15 dB) can fall below the noise floor. Digital silence at -80 dB
    then looks non-silent. Use a conservative floor offset in that case, capped
    at -40 dB so steady, audible room tone is not discarded.
    """
    if not len(level):
        return -60.0

    floor, speech = np.percentile(level, 10), np.percentile(level, 90)
    if speech - floor < 15.0:
        return float(min(floor + 8.0, -40.0))
    return float(min(max(floor + 8.0, -60.0), speech - 15.0))


# Sign-offs Whisper learned from YouTube and adds to silence in Vietnamese recordings.
INVENTED = re.compile(
    r"(cảm ơn các bạn đã theo dõi\W*(và )?)?(hãy )?(subscribe|đăng ký kênh).*?(hấp dẫn|$)"
    r"|(hãy )?để không bỏ lỡ những.*?(hấp dẫn|$)"
    r"|cảm ơn các bạn đã theo dõi\W*(và )?hẹn gặp lại.*|hẹn gặp lại các bạn trong những video tiếp theo"
    r"|la la school|lalaschool|ghiền mì gõ", re.IGNORECASE)


def drop_invented(words: list[dict[str, Any]], level: np.ndarray, window: float = 0.05) -> list[dict[str, Any]]:
    """Remove text Whisper made up where the recording has no voice."""
    if not words or not len(level):
        return words
    # Made-up text glued to a real sentence has no sound to align to, so its words get no length.
    empty = [w["e"] - w["s"] < 0.03 for w in words]
    words = [w for i, w in enumerate(words)
             if not (empty[i] and any(all(empty[j: j + 3]) and j + 3 <= len(words) for j in range(max(0, i - 2), i + 1)))]
    limit, kept = quiet_level(level), []
    for line in sentences(words):
        part = level[int(line["start"] / window): int(line["end"] / window) + 1]
        voiced = float((part >= limit).mean()) if len(part) else 0.0
        if voiced < 0.25:
            continue
        text = "".join(w["w"] for w in line["words"])
        spans = [m.span() for m in INVENTED.finditer(text)]
        at = 0
        for word in line["words"]:
            middle, at = at + (len(word["w"]) + 1) / 2, at + len(word["w"])
            if not any(a <= middle < b for a, b in spans):
                kept.append(word)
    return kept


def _chunk_bounds(
    level: np.ndarray, window: float = 0.05, target_seconds: int = CHUNK_SECONDS,
) -> list[float]:
    """Chunk edges near the selected target, moved to the quietest half second."""
    total = len(level) * window
    target_seconds = max(60, int(target_seconds))
    edges = [0.0]
    smooth = np.convolve(level, np.ones(10) / 10, mode="same")
    while total - edges[-1] > target_seconds * 1.3:
        a = int((edges[-1] + target_seconds - 30) / window)
        b = int((edges[-1] + target_seconds + 30) / window)
        edges.append((a + int(np.argmin(smooth[a:b]))) * window)
    return [*edges, total]


def transcribe_chunks(project: Project, language: str) -> None:
    """Worker process: transcribe whatever chunks are still missing."""
    from tools.analysis.transcriber import Transcriber

    audio = speech_wav(project)
    profile = resolve_profile()
    edges = _chunk_bounds(loudness(audio), target_seconds=profile.chunk_seconds)
    folder = project.work / "transcript"
    folder.mkdir(parents=True, exist_ok=True)
    model_path = whisper_model(profile.whisper_size)
    runtime_path = folder / "run-metadata.json"
    runtime = json.loads(runtime_path.read_text(encoding="utf-8")) if runtime_path.is_file() else {
        "profile": profile.name, "model": profile.whisper_size, "device_mode": profile.device,
        "cpu_threads": profile.cpu_threads, "effective_devices": [], "compute_types": [],
    }
    terms = glossary_hotwords(
        project.load("options", {}).get("terms", ""),
        project.load("script", {}).get("text", ""),
    )
    for i, (start, end) in enumerate(zip(edges, edges[1:])):
        done = folder / f"{i:04d}.json"
        if done.is_file():
            continue
        clip = folder / f"{i:04d}.wav"
        ffmpeg("-ss", f"{start:.3f}", "-t", f"{end - start:.3f}", "-i", audio, "-c", "copy", clip)
        result = Transcriber().execute({
            "input_path": str(clip), "model_size": profile.whisper_size, "model_path": model_path, "language": language, "output_dir": str(folder),
            "hotwords": terms,
            "device": profile.device,
            "cpu_threads": profile.cpu_threads,
            # Each window on its own: over hours, carried-over mistakes spread.
            "condition_on_previous_text": False,
        })
        if not result.success:
            raise RuntimeError(result.error)
        result_data = result.data or {}
        runtime["effective_devices"] = sorted(set(runtime.get("effective_devices", [])) | {str(result_data.get("device", "unknown"))})
        runtime["compute_types"] = sorted(set(runtime.get("compute_types", [])) | {str(result_data.get("compute_type", "unknown"))})
        if result_data.get("gpu_fallback_reason"):
            runtime["gpu_fallback_error_type"] = str(result_data["gpu_fallback_reason"]).split(":", 1)[0][:120]
        words = [
            {"w": w["word"], "s": round(w["start"] + start, 2), "e": round(w["end"] + start, 2),
             "p": w["probability"]}
            for w in result.data["word_timestamps"]
        ]
        partial = done.with_suffix(".part")
        partial.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
        partial.replace(done)
        meta_part = runtime_path.with_suffix(".part")
        meta_part.write_text(json.dumps(runtime, ensure_ascii=False, indent=2), encoding="utf-8")
        meta_part.replace(runtime_path)
        clip.unlink()
        (folder / f"{i:04d}_transcript.json").unlink(missing_ok=True)
        print(f"Phiên âm {i + 1}/{len(edges) - 1}", flush=True)


def transcribe(project: Project, log: Log, language: str = "vi") -> None:
    """Transcribe in a child process, so a native crash only costs one chunk."""
    for attempt in range(4):
        proc = subprocess.Popen(
            [sys.executable, "-u", "-m", "lecture", "_transcribe", project.slug, language],
            cwd=REPO_ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONUTF8": "1"},
        )
        tail: list[str] = []
        for line in proc.stdout:
            tail = [*tail[-15:], line.rstrip()]
            if line.startswith("Phiên âm"):
                log(line.strip())
        if proc.wait() == 0:
            break
        if proc.returncode == 1 or attempt == 3:  # 1 = Python error: retrying will not help
            raise RuntimeError("Phiên âm lỗi:\n" + "\n".join(tail))
        log("Phiên âm bị ngắt, chạy tiếp từ phần đã xong.")
    words = []
    for part in sorted((project.work / "transcript").glob("[0-9]*.json")):
        words += json.loads(part.read_text(encoding="utf-8"))
    words = drop_invented(words, loudness(speech_wav(project)))
    words = apply_glossary(words)
    profile = resolve_profile()
    low_confidence = [
        {"word": str(word.get("w", "")).strip(), "start": float(word["s"]), "end": float(word["e"]),
         "probability": float(word.get("p", 1.0))}
        for word in words if float(word.get("p", 1.0)) < 0.55
    ]
    runtime_path = project.work / "transcript" / "run-metadata.json"
    runtime = json.loads(runtime_path.read_text(encoding="utf-8")) if runtime_path.is_file() else {}
    project.save("transcript", {
        "language": language,
        "words": words,
        "timing": {"source": "faster-whisper-word-timestamps", "status": "model_estimated", "human_aligned": False},
        "asr": {"backend": "faster-whisper", "model": profile.whisper_size, **runtime},
        "review": {"threshold": 0.55, "low_confidence_count": len(low_confidence), "human_proofread": False},
    })
    project.save("transcript_review", {
        "language": language, "timing_status": "model_estimated", "human_proofread": False,
        "low_confidence_threshold": 0.55, "items": low_confidence[:500],
        "omitted_items": max(0, len(low_confidence) - 500),
    })


def sentences(words: list[dict[str, Any]], gap: float = 0.9, limit: float = 15.0) -> list[dict[str, Any]]:
    """Group words into spoken sentences by punctuation and pauses."""
    result: list[dict[str, Any]] = []
    current: list[dict[str, Any]] = []
    for word in words:
        if current and (
            word["s"] - current[-1]["e"] > gap
            or current[-1]["w"].rstrip().endswith((".", "?", "!"))
            # Whisper sometimes drops the full stop but still starts the next sentence with a capital.
            or (word["w"].strip().istitle() and word["s"] - current[-1]["e"] > 0.3)
            or word["e"] - current[0]["s"] > limit
        ):
            result.append(_sentence(current))
            current = []
        current.append(word)
    if current:
        result.append(_sentence(current))
    return result


def _sentence(words: list[dict[str, Any]]) -> dict[str, Any]:
    return {"start": words[0]["s"], "end": words[-1]["e"], "text": "".join(w["w"] for w in words).strip(),
            "words": words}


# --- picture ---------------------------------------------------------------


def _keyframe_gap(path: Path) -> float:
    out = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-skip_frame", "nokey",
               "-read_intervals", "%+120", "-show_entries", "frame=pts_time", "-of", "csv=p=0", str(path)])
    times = [float(x.strip(",")) for x in out.split() if x.strip(",").replace(".", "").isdigit()]
    return max(np.diff([*times, 120 if len(times) > 1 else 1e9]), default=1e9)


def scan(path: Path, log: Log, step: float = SCAN_STEP, find_faces: bool = True) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Sample frames: (fraction of the screen that changed, faces as 0..1 boxes)."""
    os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
    import cv2

    info = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                           "stream=width,height:format=duration", "-of", "json", str(path)]))
    stream = info["streams"][0]
    width = min(1280, stream["width"]) // 2 * 2
    height = round(width * stream["height"] / stream["width"] / 2) * 2
    total = float(info["format"]["duration"])
    detector = cv2.FaceDetectorYN.create(face_model(), "", (width, height), score_threshold=0.6) if find_faces else None
    # Keyframes alone are far cheaper to decode, when they come often enough.
    fast = ["-skip_frame", "nokey"] if _keyframe_gap(path) <= step else []
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", *fast, "-i", str(path), "-an",
         "-vf", f"fps={1 / step}:start_time=0:round=down,scale={width}:{height}",
         "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
        stdout=subprocess.PIPE, stdin=subprocess.DEVNULL,
    )
    changed, faces, previous, index = [], [], None, 0
    size = width * height * 3
    while len(raw := proc.stdout.read(size)) == size:
        frame = np.frombuffer(raw, np.uint8).reshape(height, width, 3)
        small = cv2.cvtColor(cv2.resize(frame, (160, 90), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        changed.append(0.0 if previous is None else float((cv2.absdiff(small, previous) > 20).mean()))
        previous = small
        found = detector.detect(frame)[1] if detector else None
        for face in found if found is not None else []:
            x, y, w, h = (float(v) for v in face[:4])
            faces.append({"t": index * step, "x": x / width, "y": y / height, "w": w / width, "h": h / height})
        index += 1
        if index % 150 == 0:
            log(f"Xem hình {min(99, round(100 * index * step / total))}%")
    if proc.wait() != 0:
        raise RuntimeError("Không đọc được hình của video.")
    return np.array(changed), faces


def face_tiles(
    faces: list[dict[str, Any]], duration: float, aspect: float, step: float = SCAN_STEP,
) -> list[dict[str, Any]]:
    """Boxes over faces that stay in one spot, with the times they are there.

    A meeting tile keeps its face in place. Someone walking in a classroom does
    not, so there the boxes need drawing by hand.
    """
    tracks: list[dict[str, Any]] = []
    for face in faces:
        cx, cy = face["x"] + face["w"] / 2, face["y"] + face["h"] / 2
        near = [
            t for t in tracks
            if abs(t["cx"] - cx) < 0.9 * max(t["w"], face["w"])
            and abs(t["cy"] - cy) < 0.9 * max(t["h"], face["h"])
            and face["t"] - t["times"][-1] <= 180  # looking down for a while must not uncover the tile
        ]
        if near:
            track = min(near, key=lambda t: abs(t["cx"] - cx) + abs(t["cy"] - cy))
            n = len(track["times"])
            for key, value in (("cx", cx), ("cy", cy), ("w", face["w"]), ("h", face["h"])):
                track[key] = (track[key] * n + value) / (n + 1)
            track["times"].append(face["t"])
        else:
            tracks.append({"cx": cx, "cy": cy, "w": face["w"], "h": face["h"], "times": [face["t"]]})
    masks = []
    for track in tracks:
        # Tiles are 16:9 in pixels and the face fills roughly half their height.
        h = min(1.0, track["h"] * 2.5)
        w = min(1.0, h * (16 / 9) / aspect)
        x = min(max(track["cx"] - w / 2, 0), 1 - w)
        y = min(max(track["cy"] - h * 0.48, 0), 1 - h)
        masks.append({
            "id": f"m{len(masks) + 1}", "x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4),
            "start": round(max(0, track["times"][0] - 2 * step), 1),
            "end": round(min(duration, track["times"][-1] + 2 * step), 1),
            "seen": len(track["times"]),
            # One spot can show several people in turn, so a reviewer needs more than one frame.
            "previews": sorted({track["times"][round(i * (len(track["times"]) - 1) / 11)] for i in range(12)}),
            "enabled": True, "source": "auto",
        })
    return masks


def analyze(project: Project, log: Log) -> None:
    if not (project.artifacts / "transcript.json").is_file():
        log("Tách tiếng")
        speech_wav(project)
        log("Phiên âm (lâu nhất, có thể tắt máy và chạy tiếp sau)")
        transcribe(project, log)
    if not (project.artifacts / "screen.json").is_file():
        log("Xem hình")
        info = project.load("source")
        hide = project.load("options", {}).get("hide", False)
        changed, faces = scan(project.source, log, find_faces=hide)
        project.save("screen", {"step": SCAN_STEP, "changed": [round(float(v), 4) for v in changed], "faces": faces})
        project.save("masks", {"masks": face_tiles(faces, info["duration"], info["width"] / info["height"])})
