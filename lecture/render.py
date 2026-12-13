"""Render the cleaned full video in small resumable parts, with sound cut to match."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
from fractions import Fraction
import wave
from pathlib import Path
from typing import Any, Optional

import numpy as np

from lecture.analyze import Log, scan, sentences, face_tiles
from lecture.project import FPS, Project, ffmpeg, frames_of, probe, run, speed_of, to_output
from lecture.verify import verify
from lecture.voice import clean_voice
from lib.branding import CHIME, load_brand, render_card

AUDIO_RATE = 48000  # 1600 samples per frame at 30 fps
PART_FRAMES = 300 * FPS
PART_CUTS = 40
FONT = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "segoeuib.ttf"


def encoder() -> list[str]:
    """Fastest H.264 encoder that really works here; software is the fallback."""
    choice = os.environ.get("LECTURE_ENCODER")
    options = {
        "nvenc": ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "23", "-b:v", "0"],
        "amf": ["-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp", "-qp_i", "21", "-qp_p", "23"],
        "x264": ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21"],
    }
    preference = choice if choice in options else None
    order = ([preference] if preference else []) + [
        name for name in ("nvenc", "amf", "x264") if name != preference
    ]
    for name in order:
        try:
            ffmpeg("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=0.5", "-pix_fmt", "yuv420p",
                   *options[name], "-f", "null", "-")
            return options[name]
        except RuntimeError:
            continue
    raise RuntimeError("Không có bộ mã hóa H.264 nào chạy được.")


def plan_parts(keeps: list[tuple]) -> list[list[tuple[int, int, int]]]:
    """Group kept ranges into parts of at most five minutes."""
    parts: list[list[tuple[int, int, int]]] = [[]]
    size = 0
    for keep in keeps:
        (a, b), speed = keep[:2], speed_of(keep)
        while a < b:
            if size >= PART_FRAMES or len(parts[-1]) >= PART_CUTS:
                parts.append([])
                size = 0
            end = min(b, a + (PART_FRAMES - size) * speed)
            parts[-1].append((a, end, speed))
            size += frames_of(parts[-1][-1])
            a = end
    return [p for p in parts if p]



def validate_bht_brand(brand: dict[str, Any]) -> dict[str, Any]:
    """Fail closed unless the official BHT identity, logo, intro and outro exist."""
    if (
        not isinstance(brand, dict)
        or brand.get("name") != "Ban Học tập"
        or brand.get("department") != "Khoa Hệ thống Thông tin"
    ):
        raise RuntimeError("Không tải được bộ nhận diện chính thức Ban Học tập Khoa Hệ thống Thông tin.")
    profile_value = brand.get("profile_path")
    if not profile_value or not Path(profile_value).is_file():
        raise RuntimeError("Không tìm thấy file brand.yaml của Ban Học tập.")
    logo_value = brand.get("logo_path")
    if not logo_value or not Path(logo_value).is_file():
        raise RuntimeError("Thiếu logo.png chính thức của Ban Học tập. Không thể dựng video khi thiếu logo.")
    mark = brand.get("watermark")
    if not isinstance(mark, dict) or mark.get("enabled") is not True:
        raise RuntimeError("Watermark logo Ban Học tập đang bị tắt trong brand.yaml.")
    for key, low, high in (("opacity", 0.0, 1.0), ("width_ratio", 0.0, 1.0), ("margin_ratio", 0.0, 0.5)):
        value = mark.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low < value <= high:
            raise RuntimeError(f"Thông số watermark '{key}' trong brand.yaml không hợp lệ.")
    profile_dir = Path(profile_value).parent
    for kind in ("intro", "outro"):
        section = brand.get(kind) or {}
        if section.get("enabled") is not True:
            raise RuntimeError(f"{kind} của Ban Học tập đang bị tắt; video không được phép thiếu phần nhận diện này.")
        video = section.get("video")
        if not isinstance(video, str) or not video.strip():
            raise RuntimeError(f"Thiếu đường dẫn video {kind} trong brand.yaml.")
        candidates = [profile_dir / video]
        fallback = section.get("fallback_video")
        if isinstance(fallback, str) and fallback.strip():
            candidates.append(profile_dir / fallback)
        asset = next((path for path in candidates if path.is_file()), candidates[0])
        if not asset.is_file():
            raise RuntimeError(f"Không tìm thấy asset {kind} bắt buộc: {asset}")
        try:
            seconds = float(section["seconds"])
        except (KeyError, TypeError, ValueError):
            raise RuntimeError(f"Thời lượng {kind} trong brand.yaml không hợp lệ.") from None
        if not math.isfinite(seconds) or seconds <= 0:
            raise RuntimeError(f"Thời lượng {kind} trong brand.yaml phải lớn hơn 0.")
    return brand


def _output_size(info: dict[str, Any]) -> tuple[int, int]:
    """Use the selected ingest canvas, normalized to standard Full-HD profiles."""
    ratio = info["width"] / max(1, info["height"])
    if ratio < 0.8:
        return 1080, 1920
    if ratio > 1.25:
        return 1920, 1080
    return 1080, 1080


def _finish(width: int, height: int) -> str:
    return (f"scale={width}:{height}:force_original_aspect_ratio=decrease:out_range=tv:out_color_matrix=bt709,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p")


def _render_part(
    project: Project, part: list[tuple[int, int, int]], masks: list[dict[str, Any]], size: tuple[int, int],
    watermark: Optional[tuple[Path, float, str]], color: str, codec: list[str],
) -> Path:
    width, height = size
    # Screen recordings often have sparse frames, so decoding starts early.
    origin = max(0, part[0][0] - 15 * FPS)
    start, end = origin / FPS, part[-1][1] / FPS
    frames = sum(map(frames_of, part))
    chain = [f"fps={FPS}:start_time=0"]
    for m in masks:
        if m["end"] > start and m["start"] < end:
            chain.append(
                f"drawbox=x=iw*{m['x']}:y=ih*{m['y']}:w=iw*{m['w']}:h=ih*{m['h']}:color={color}:t=fill"
                f":enable='between(t,{m['start'] - start:.3f},{m['end'] - start:.3f})'"
            )
    if FONT.is_file():
        font = FONT.as_posix().replace(":", "\\:")
        for speed in sorted({speed for _, _, speed in part if speed > 1}):
            fast = "+".join(
                f"between(n,{a - origin},{b - origin - 1})"
                for a, b, item_speed in part if item_speed == speed
            )
            chain.append(f"drawtext=fontfile='{font}':text='Tua nhanh x{speed}':fontsize=h/36:fontcolor=white"
                         f":box=1:boxcolor=black@0.55:boxborderw=10:x=h/30:y=h-th-h/24:enable='{fast}'")
    picks = "+".join(f"between(n,{a - origin},{b - origin - 1})" + (f"*not(mod(n-{a - origin},{speed}))" if speed > 1 else "")
                     for a, b, speed in part)
    chain += [f"select='{picks}'", f"setpts=N/({FPS}*TB)", _finish(width, height),
              "tpad=stop_mode=clone:stop_duration=10"]
    inputs = ["-ss", f"{start:.6f}", "-t", f"{end - start + 1:.6f}", "-i", str(project.source)]
    graph = f"[0:v:0]{','.join(chain)}[v]"
    if watermark:
        path, opacity, place = watermark
        inputs += ["-i", str(path)]
        graph = (f"[0:v:0]{','.join(chain)}[b];[1:v]format=rgba,colorchannelmixer=aa={opacity}[w];"
                 f"[b][w]overlay={place}[v]")
    key = hashlib.sha256(json.dumps([graph, inputs, frames, codec]).encode()).hexdigest()[:16]
    output = project.work / "parts" / f"{key}.mp4"
    if not output.is_file():
        output.parent.mkdir(parents=True, exist_ok=True)
        partial = output.with_suffix(".part.mp4")
        try:
            ffmpeg(*inputs, "-filter_complex", graph, "-map", "[v]", "-frames:v", frames, *_encode(codec), partial)
            _check_frames(partial, frames)
            partial.replace(output)
        finally:
            partial.unlink(missing_ok=True)
    return output


def _encode(codec: list[str]) -> list[str]:
    return [*codec, "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS * 2), "-bf", "0",
            "-video_track_timescale", "30000", "-color_range", "tv", "-colorspace", "bt709",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-an"]


def _check_frames(path: Path, expected: int) -> None:
    count = int(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
                     "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(path)]).strip().strip(","))
    if count != expected:
        raise RuntimeError(f"Đoạn render thiếu hình: {count}/{expected} khung.")


def _card_part(project: Project, kind: str, brand: dict[str, Any], size: tuple[int, int], codec: list[str]) -> tuple[Path, int]:
    seconds = float(brand[kind]["seconds"])
    frames = round(seconds * FPS)
    card = render_card(kind, brand, *size, seconds)
    output = project.work / "parts" / f"{card.stem}-{hashlib.sha256(str(codec).encode()).hexdigest()[:6]}.mp4"
    if not output.is_file():
        output.parent.mkdir(parents=True, exist_ok=True)
        partial = output.with_suffix(".part.mp4")
        try:
            ffmpeg("-i", card, "-vf", f"fps={FPS},{_finish(*size)},tpad=stop_mode=clone:stop_duration=2",
                   "-frames:v", frames, *_encode(codec), partial)
            _check_frames(partial, frames)
            partial.replace(output)
        finally:
            partial.unlink(missing_ok=True)
    return output, frames


def _clean_audio(project: Project) -> Path:
    path = project.work / "audio48k.wav"
    if not path.is_file():
        partial = path.with_suffix(".part.wav")
        voice = project.source
        if not project.load("source").get("joined"):  # joined recordings were cleaned clip by clip
            voice = project.work / "voice.wav"
            clean_voice(project.source, voice)
        try:
            ffmpeg("-i", voice, "-map", "0:a:0", "-ac", "1", "-af",
                   f"aresample={AUDIO_RATE}:async=1:first_pts=0,loudnorm=I=-16:TP=-1.5:LRA=11,aresample={AUDIO_RATE}",
                   "-c:a", "pcm_s16le", partial)
            partial.replace(path)
        finally:
            partial.unlink(missing_ok=True)
            (project.work / "voice.wav").unlink(missing_ok=True)
    return path


def _cut_audio(project: Project, keeps: list[tuple[int, int]], cards: dict[str, int]) -> Path:
    per_frame = AUDIO_RATE // FPS
    fade = AUDIO_RATE // 100
    output = project.work / "audio_cut.wav"
    partial = output.with_suffix(".part.wav")
    try:
        with wave.open(str(_clean_audio(project))) as source, wave.open(str(partial), "wb") as out:
            out.setparams((1, 2, AUDIO_RATE, 0, "NONE", ""))

            def chime(kind: str) -> None:
                if kind in cards:
                    clip = project.work / "chime.wav"
                    seconds = cards[kind] / FPS
                    ffmpeg("-f", "lavfi", "-i", f"aevalsrc={CHIME}:d={seconds}:s={AUDIO_RATE}",
                           "-c:a", "pcm_s16le", clip)
                    with wave.open(str(clip)) as c:
                        data = c.readframes(c.getnframes())[: cards[kind] * per_frame * 2]
                    out.writeframes(data.ljust(cards[kind] * per_frame * 2, b"\0"))

            chime("intro")
            for keep in keeps:
                a, b = keep[:2]
                if speed_of(keep) > 1:
                    out.writeframes(b"\0" * (frames_of(keep) * per_frame * 2))
                    continue
                source.setpos(min(a * per_frame, source.getnframes()))
                left, first = (b - a) * per_frame, True
                while left:
                    want = min(left, AUDIO_RATE * 60)
                    data = np.frombuffer(source.readframes(want).ljust(want * 2, b"\0"), np.int16).astype(np.float32)
                    if first:
                        data[:fade] *= np.linspace(0, 1, fade)[: len(data)]
                    if want == left:
                        data[-fade:] *= np.linspace(1, 0, fade)[-len(data):]
                    out.writeframes(data.astype(np.int16).tobytes())
                    left, first = left - want, False
            chime("outro")
        partial.replace(output)
        return output
    finally:
        partial.unlink(missing_ok=True)


def subtitle_cues(words: list[dict[str, Any]], keeps: list[tuple[int, int]], offset: float) -> list[dict[str, Any]]:
    """Two-line cues in output time; words inside a cut disappear with it."""
    kept = []
    for word in words:
        middle = (word["s"] + min(word["e"], word["s"] + 1)) / 2 * FPS
        home = next((k for k in keeps if k[0] <= middle < k[1]), None)
        if home is not None and speed_of(home) == 1:
            a, b = home[:2]
            kept.append({**word, "s": to_output(keeps, max(word["s"], a / FPS)) + offset,
                         "e": to_output(keeps, min(word["e"], (b - 1) / FPS)) + offset})
    cues: list[dict[str, Any]] = []
    for line in sentences(kept, gap=0.8, limit=12):
        # Mumbled formulas come out as nonsense; no subtitle is better than a wrong one.
        if sum(w.get("p", 1) for w in line["words"]) / len(line["words"]) < 0.5:
            continue
        first = len(cues)
        # Equal shares, so a long sentence never leaves one word alone in the last cue.
        count = max(1, math.ceil(len(line["text"]) / 80), math.ceil((line["end"] - line["start"]) / 6))
        share, row, used = len(line["text"]) / count, [], 0
        for word in line["words"]:
            if row and used + len(word["w"]) / 2 > share * (count_done := len(cues) - first + 1) and count_done < count:
                cues.append(_cue(row))
                row = []
            row.append(word)
            used += len(word["w"])
        cues.append(_cue(row))
    for cue, after in zip(cues, [*cues[1:], None]):
        limit = after["start"] - 0.04 if after else cue["end"] + 1
        cue["end"] = max(cue["start"] + 0.2, min(max(cue["end"], cue["start"] + 1.2), limit))
    return cues


def _cue(words: list[dict[str, Any]]) -> dict[str, Any]:
    text = "".join(w["w"] for w in words).strip()
    if len(text) > 42:
        spaces = [i for i, c in enumerate(text) if c == " "]
        if spaces:
            middle = min(spaces, key=lambda i: abs(i - len(text) / 2))
            text = text[:middle] + "\n" + text[middle + 1:]
    statuses = {str(word.get("timestamp_status", "asr_estimated")) for word in words}
    timestamp_status = (
        "human_edited" if "human_edited" in statuses
        else "verified" if "verified" in statuses
        else "asr_estimated"
    )
    return {
        "start": words[0]["s"], "end": words[-1]["e"], "text": text,
        "timestamp_status": timestamp_status,
    }


def write_srt(cues: list[dict[str, Any]], path: Path) -> None:
    def stamp(seconds: float) -> str:
        ms = round(max(0, seconds) * 1000)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

    path.write_text("".join(
        f"{i}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}\n\n" for i, c in enumerate(cues, 1)
    ), encoding="utf-8")


def render(project: Project, log: Log, *, _brand_loader=None) -> None:
    """Render with mandatory BHT branding; _brand_loader is only a test seam."""
    info = project.load("source")
    keeps = project.keeps()
    if project.load("cues", {}).get("keeps") != [list(k) for k in keeps]:
        # Clips and chapters are timed on the finished video, so new cuts void them.
        for name in ("clips", "publish"):
            (project.artifacts / f"{name}.json").unlink(missing_ok=True)
    if not keeps:
        raise RuntimeError("Danh sách cắt đang bỏ toàn bộ video.")
    size = _output_size(info)
    masks = [m for m in project.load("masks")["masks"] if m["enabled"]]
    codec = encoder()
    options = {"logo": "top-center", **project.load("options", {})}
    # Older project artifacts may contain cards=False or a branding override.
    # Neither may disable or replace the official BHT intro/outro in production.
    options["cards"] = True
    options.pop("branding", None)
    brand = _brand_loader() if _brand_loader is not None else load_brand()
    if brand is None and _brand_loader is None:
        raise RuntimeError("Không tải được bộ nhận diện Ban Học tập. Kiểm tra config.yaml và assets/branding.")
    if brand is not None:
        brand = validate_bht_brand(brand)
    watermark, cards, files = None, {}, []
    color = "black"
    if brand:
        log("Chuẩn bị intro, outro, logo")
        color = brand["colors"]["surface"].replace("#", "0x")
        mark = brand.get("watermark") or {}
        if mark.get("enabled") and options["logo"]:
            # Ratios in brand.yaml describe the short side of the frame.
            side, margin = round(size[1] * mark["width_ratio"] * 0.7) * 2, round(size[1] * mark["margin_ratio"])
            x = {"left": margin, "center": "(W-w)/2", "right": f"W-w-{margin}"}[options["logo"].split("-")[1]]
            y = margin if options["logo"].startswith("top") else f"H-h-{margin}"
            watermark = (render_card("watermark", brand, side, side), mark["opacity"], f"{x}:{y}")
        if options["cards"] and (brand.get("intro") or {}).get("enabled"):
            path, cards["intro"] = _card_part(project, "intro", brand, size, codec)
            files.append(path)
    parts = plan_parts(keeps)
    for i, part in enumerate(parts):
        log(f"Dựng hình {i + 1}/{len(parts)}")
        files.append(_render_part(project, part, masks, size, watermark, color, codec))
    if brand and options["cards"] and (brand.get("outro") or {}).get("enabled"):
        path, cards["outro"] = _card_part(project, "outro", brand, size, codec)
        files.append(path)
    log("Dựng tiếng")
    sound = _cut_audio(project, keeps, cards)
    listing = project.work / "parts.txt"
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in files).replace("\\", "/"), encoding="utf-8")
    project.renders.mkdir(parents=True, exist_ok=True)
    final = project.renders / "final.mp4"
    partial = final.with_suffix(".part.mp4")
    log("Ghép file")
    try:
        ffmpeg("-f", "concat", "-safe", "0", "-i", listing, "-i", sound, "-map", "0:v", "-map", "1:a",
               "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", partial)
        partial.replace(final)
    finally:
        partial.unlink(missing_ok=True)
    for stale in set((project.work / "parts").glob("*.mp4")) - set(files):
        stale.unlink()
    offset = cards.get("intro", 0) / FPS
    cues = subtitle_cues(project.load("transcript")["words"], keeps, offset)
    write_srt(cues, project.renders / "final.srt")
    project.save("cues", {
        "cues": cues,
        "offset": offset,
        "keeps": keeps,
        "timing_source": "Whisper ASR word-level timestamps",
        "timing_status": "estimated",
        "human_verified": False,
        "glossary_applied": True,
    })
    project.save("report", check(project, keeps, cards, masks, log))


def _srt_seconds(value: str) -> float | None:
    match = re.fullmatch(r"(\d{2,}):(\d{2}):(\d{2}),(\d{3})", value.strip())
    if not match:
        return None
    hours, minutes, seconds, millis = map(int, match.groups())
    if minutes >= 60 or seconds >= 60:
        return None
    return hours * 3600 + minutes * 60 + seconds + millis / 1000


def _validate_srt(path: Path, duration: float, expected_speech: bool) -> tuple[bool, str]:
    """Validate subtitle cues against the actual output timeline."""
    if not path.is_file():
        return False, "Không tìm thấy file phụ đề SRT."
    try:
        content = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return False, "Không đọc được file phụ đề SRT."
    if not content.strip():
        if expected_speech:
            return False, "SRT không có cue dù timeline có lời nói được giữ."
        return True, "SRT tồn tại; không có cue lời nói được giữ."

    blocks = [block for block in re.split(r"\r?\n\s*\r?\n", content.strip()) if block.strip()]
    previous_end = -1.0
    for index, block in enumerate(blocks, 1):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if len(lines) < 3 or not lines[0].isdigit() or " --> " not in lines[1]:
            return False, f"Cue SRT số {index} sai cấu trúc."
        start_text, end_text = lines[1].split(" --> ", 1)
        start, end = _srt_seconds(start_text), _srt_seconds(end_text)
        if start is None or end is None or start >= end:
            return False, f"Cue SRT số {index} có timestamp không hợp lệ."
        if start < previous_end - 0.001:
            return False, f"Cue SRT số {index} chồng lên cue trước."
        if end > duration + 0.15:
            return False, f"Cue SRT số {index} vượt thời lượng video."
        previous_end = end

    return True, f"SRT hợp lệ: {len(blocks)} cue trong {duration:.2f}s video."


def check(project: Project, keeps: list, cards: dict[str, int], masks: list, log: Log) -> dict[str, Any]:
    """Measure the finished file instead of trusting the render."""
    final = project.renders / "final.mp4"
    log("Kiểm tra bản cuối")
    expected = (sum(map(frames_of, keeps)) + sum(cards.values())) / FPS
    info = probe(final)
    streams = json.loads(run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "json", str(final)]))["streams"]
    video, audio = (float(next(s for s in streams if s["codec_type"] == k)["duration"]) for k in ("video", "audio"))
    problems = []
    if abs(video - expected) > 0.1 or abs(audio - expected) > 0.1:
        problems.append(f"Thời lượng lệch: hình {video:.2f}s, tiếng {audio:.2f}s, cần {expected:.2f}s.")
    tiles = []
    if project.load("options", {}).get("hide"):
        tiles = face_tiles(scan(final, log)[1], info["duration"], info["width"] / info["height"])
    visible = [{"start": t["start"], "end": t["end"], "previews": t["previews"], "x": t["x"], "y": t["y"], "w": t["w"], "h": t["h"]}
               for t in tiles if t["seen"] >= 2]
    source, checks = project.load("source"), verify(project, keeps, cards, log)

    checks.append({
        "ok": info["size_bytes"] > 0,
        "text": f"File output có dung lượng {info['size_bytes']} bytes" if info["size_bytes"] > 0 else "File output rỗng",
    })

    expected_width, expected_height = _output_size(source)
    actual_size = (info["width"], info["height"])
    checks.append({
        "ok": actual_size == (expected_width, expected_height),
        "text": (
            f"Resolution {info['width']}x{info['height']} đúng profile"
            if actual_size == (expected_width, expected_height)
            else f"Resolution sai profile: {info['width']}x{info['height']}, cần {expected_width}x{expected_height}"
        ),
    })

    try:
        actual_fps = float(Fraction(info["frame_rate"]))
        fps_valid = abs(actual_fps - FPS) <= 0.01
    except (ValueError, ZeroDivisionError, TypeError):
        actual_fps, fps_valid = 0.0, False
    checks.append({
        "ok": fps_valid,
        "text": f"FPS {actual_fps:g} đúng chuẩn {FPS}" if fps_valid else f"FPS không hợp lệ: {info['frame_rate']!r}; cần {FPS}",
    })

    transcript_words = project.load("transcript", {}).get("words", [])
    expected_speech = False
    for word in transcript_words:
        midpoint = (float(word["s"]) + float(word["e"])) * FPS / 2
        if any(keep[0] <= midpoint < keep[1] and speed_of(keep) == 1 for keep in keeps):
            expected_speech = True
            break
    srt_ok, srt_message = _validate_srt(project.renders / "final.srt", info["duration"], expected_speech)
    checks.append({"ok": srt_ok, "text": srt_message})

    problems += [c["text"] for c in checks if not c["ok"]]
    return {
        "checks": checks,
        "duration": round(info["duration"], 2), "source_duration": round(source["duration"], 2),
        "removed": round(source["duration"] - sum(map(frames_of, keeps)) / FPS, 2),
        "resolution": f"{info['width']}x{info['height']}", "fps": actual_fps, "size_bytes": info["size_bytes"],
        "hide": bool(project.load("options", {}).get("hide")), "masks": len(masks), "faces_visible": visible, "problems": problems,
    }
