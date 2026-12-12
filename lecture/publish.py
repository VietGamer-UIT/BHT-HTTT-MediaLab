"""Short vertical clips and the ready-to-upload package."""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import textwrap
from pathlib import Path
from statistics import median
from typing import Any

from PIL import Image

from lecture.analyze import Log, sentences
from lecture.cuts import plain
from lecture.project import Project, ffmpeg, probe, to_output
from lecture.render import encoder
from lib.branding import load_brand, resolve_font_family
from lecture.thumbnail import choose_thumbnail_candidates, extract_thumbnail

HOOKS = re.compile(
    r"vi du|luu y|quan trong|tom lai|nho (la|rang|ky)|sai lam|hay (bi )?nham|meo|bi quyet|tai sao|vi sao|khac nhau|cong thuc|dinh nghia"
)
TOPICS = re.compile(
    r"(phan|chuong|muc|bai) (tiep theo|ke tiep|thu|mot|hai|ba|bon|nam|\d)|chuyen sang|tiep theo (la|chung ta|minh|ta)|qua phan|bat dau voi"
)


def final_lines(project: Project) -> list[dict[str, Any]]:
    """Sentences of the finished video, in its own time."""
    keeps, offset, lines = project.keeps(), project.load("cues")["offset"], []
    for line in sentences(project.load("transcript")["words"]):
        start, end = to_output(keeps, line["start"]), to_output(keeps, line["end"])
        if end - start > 0.6 * (line["end"] - line["start"]):
            lines.append({"start": start + offset, "end": end + offset, "text": line["text"]})
    return lines


def _short(text: str, limit: int = 60) -> str:
    text = text.strip(" .,")
    text = text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"
    return text[:1].upper() + text[1:]


def propose_clips(project: Project, count: int = 4) -> None:
    """Propose reviewable candidates from transcript keywords and time continuity."""
    transcript_words = project.load("transcript", {}).get("words", [])
    confidence = []
    for word in transcript_words:
        try:
            value = float(word.get("p"))
        except (TypeError, ValueError):
            continue
        if math.isfinite(value) and 0.0 <= value <= 1.0:
            confidence.append(value)
    median_confidence = median(confidence) if confidence else None
    low_confidence = len(confidence) < 10 or median_confidence is None or median_confidence < 0.55
    method = "keyword + transcript continuity heuristic (not semantic understanding)"

    if low_confidence:
        project.save("clips", {
            "clips": [],
            "proposal_status": "manual_selection_required",
            "proposal_method": method,
            "transcript_confidence_median": round(median_confidence, 3) if median_confidence is not None else None,
            "proposal_warning": (
                "Transcript thiếu từ có confidence hoặc median Whisper dưới ngưỡng review 0.55. "
                "Không tự đề xuất Shorts; hãy tự chọn mốc trong player và kiểm tra lời mở đầu/kết luận."
            ),
        })
        return

    lines = final_lines(project)
    options = []
    for i, line in enumerate(lines):
        if not HOOKS.search(plain(line["text"])):
            continue
        end = i
        while end + 1 < len(lines) and lines[end + 1]["end"] - line["start"] <= 75 and lines[end + 1]["start"] - lines[end]["end"] < 4:
            end += 1
        length = lines[end]["end"] - line["start"]
        if length < 30:
            continue
        body = " ".join(x["text"] for x in lines[i: end + 1])
        score = len(HOOKS.findall(plain(body))) + len(body.split()) / length / 3
        options.append((score, line["start"], lines[end]["end"], _short(line["text"])))
    chosen: list[tuple] = []
    for option in sorted(options, reverse=True):
        if len(chosen) < count and all(option[2] <= c[1] or option[1] >= c[2] for c in chosen):
            chosen.append(option)
    clips = [
        {"id": f"k{i + 1}", "start": round(max(0, s - 0.2), 2), "end": round(e + 0.3, 2),
         "title": title, "enabled": True}
        for i, (_, s, e, title) in enumerate(sorted(chosen, key=lambda c: c[1]))
    ]
    project.save("clips", {
        "clips": clips,
        "proposal_status": "heuristic_suggestions" if clips else "no_candidates",
        "proposal_method": method,
        "transcript_confidence_median": round(float(median_confidence), 3),
        "proposal_warning": (
            "Máy chọn clip theo từ khóa và mốc thời gian, chưa hiểu hết nội dung. "
            "Xem mỗi clip có tự hiểu được không, đủ câu mở và câu kết, công thức và lời giải. "
            "Phụ đề nghe sai nhiều thì nên tự chọn clip."
        ),
    })


def propose_text(project: Project) -> None:
    lines, report = final_lines(project), project.load("report")
    title = " ".join(re.sub(r"[_-]", " ", Path(project.load("source").get("origin", project.source)).stem).split())
    gap = max(120, report["duration"] / 12)
    chapters = [{"time": 0, "title": "Mở đầu"}]
    for line in lines:
        if TOPICS.search(plain(line["text"])) and line["start"] - chapters[-1]["time"] >= gap and report["duration"] - line["start"] > 30:
            chapters.append({"time": round(line["start"], 1), "title": _short(line["text"], 50)})

    intro_seconds = float(project.load("cues", {}).get("offset", 0.0))
    brand = load_brand()
    outro_seconds = float((brand or {}).get("outro", {}).get("seconds", 0.0))
    candidates = []
    try:
        candidates = choose_thumbnail_candidates(
            project.renders / "final.mp4",
            intro_seconds=intro_seconds,
            outro_seconds=outro_seconds,
            limit=5,
        )
    except (RuntimeError, OSError) as exc:
        # Thumbnail scoring is advisory. The original video render must remain usable.
        project.save("thumbnail_warning", {"reason": str(exc)})

    fallback = min(max(intro_seconds + 1.0, report["duration"] * 0.35), max(0.0, report["duration"] - outro_seconds - 1.0))
    thumbnail_time = candidates[0]["time"] if candidates else fallback
    project.save("publish", {
        "title": title,
        "description": "",
        "hashtags": [],
        "chapters": chapters,
        "thumbnail_time": round(thumbnail_time, 2),
        "thumbnail_candidates": candidates,
    })


# --- drawing ----------------------------------------------------------------


def _ass_color(value: str) -> str:
    value = value.lstrip("#")
    return f"&H00{value[4:6]}{value[2:4]}{value[0:2]}".upper()


def _ass_time(seconds: float) -> str:
    cs = round(max(0, seconds) * 100)
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _ass(path: Path, size: tuple[int, int], styles: dict[str, tuple[int, str, int, int]], events: list[tuple[float, float, str, str]]) -> None:
    """Write readable ASS captions using an installed Vietnamese-capable brand font."""
    def clean(text: str) -> str:
        return text.replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", r"\N")

    font = resolve_font_family()
    rows = [
        f"Style: {name},{font},{font_size},{_ass_color(color)},&H00000000,&H00000000,1,0,1,2,1,{alignment},72,72,{margin},1"
        for name, (font_size, color, alignment, margin) in styles.items()
    ]

    def wrap_caption(text: str, style: str) -> str:
        font_size = styles[style][0]
        max_chars = max(14, int(size[0] / (font_size * 0.55)))
        return "\n".join(textwrap.wrap(text, width=max_chars, break_long_words=True, break_on_hyphens=False))

    path.write_text(
        f"[Script Info]\nScriptType: v4.00+\nPlayResX: {size[0]}\nPlayResY: {size[1]}\nWrapStyle: 0\n\n"
        "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n" + "\n".join(rows) +
        "\n\n[Events]\nFormat: Layer, Start, End, Style, Text\n" +
        "".join(f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},{style},{clean(wrap_caption(text, style))}\n"
                for start, end, style, text in events),
        encoding="utf-8",
    )


def _colors(project: Project) -> dict[str, str]:
    brand = load_brand({"metadata": project.load("options", {}) or {}})
    return brand["colors"] if brand else {"background": "#101418", "surface": "#20262C", "text": "#FFFFFF", "accent": "#FFB84D"}


def render_clips(project: Project, log: Log) -> None:
    """Render approved 9:16 clips with a contained source frame and per-clip QA."""
    colors, codec = _colors(project), encoder()
    folder = project.renders / "clips"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    cues = project.load("cues")["cues"]
    clips_data = project.load("clips", {})
    clips = [clip for clip in clips_data.get("clips", []) if clip.get("enabled", True)]
    qa_checks: list[dict[str, Any]] = []
    transcript_words = project.load("transcript", {}).get("words", [])
    timeline_lines = final_lines(project) if transcript_words else []

    for i, clip in enumerate(clips):
        log(f"Dựng clip {i + 1}/{len(clips)}")
        length = clip["end"] - clip["start"]
        events = [(0, length, "Title", clip["title"])] + [
            (cue["start"] - clip["start"], min(length, cue["end"] - clip["start"]), "Sub", cue["text"])
            for cue in cues if cue["end"] > clip["start"] and cue["start"] < clip["end"] - 0.1
        ]
        ass = project.work / f"{clip['id']}.ass"
        _ass(
            ass, (1080, 1920),
            {"Title": (68, colors["accent"], 8, 70), "Sub": (54, colors["text"], 2, 110)},
            events,
        )
        output = folder / f"{clip['id']}.mp4"
        partial = output.with_suffix(".part.mp4")
        # Reserve top/bottom safe zones. The entire source is scaled down into a
        # 1080x1440 media window and padded; no source pixels are cropped.
        background = colors["background"].replace("#", "0x")
        video_filter = (
            "scale=1080:1440:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            f"pad=1080:1440:(ow-iw)/2:(oh-ih)/2:color={background},"
            f"pad=1080:1920:0:240:color={background},"
            f"ass={ass.name},format=yuv420p"
        )
        try:
            ffmpeg(
                "-ss", clip["start"], "-t", f"{length:.2f}", "-i", project.renders / "final.mp4",
                "-vf", video_filter,
                "-af", f"afade=t=in:d=0.1,afade=t=out:st={max(0.0, length - 0.2):.2f}:d=0.2",
                *codec, "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", partial,
                cwd=project.work,
            )
            partial.replace(output)
        except Exception as exc:
            qa_checks.append({
                "clip_id": clip["id"], "check": "render", "ok": False,
                "text": f"{clip['id']}: render failed: {type(exc).__name__}: {exc}",
            })
            project.save("clip_qa", {
                "checks": qa_checks,
                "layout": {"canvas": "1080x1920", "media_window": "1080x1440 at y=240", "policy": "fit_pad_no_crop"},
                "manual_review_required": True,
            })
            raise
        finally:
            partial.unlink(missing_ok=True)

        try:
            info = probe(output)
            sync_delta = abs(info["video_duration"] - info["audio_duration"])
            starts_mid_sentence = [
                line for line in timeline_lines
                if line["start"] + 0.15 < clip["start"] < line["end"] - 0.15
            ]
            ends_mid_sentence = [
                line for line in timeline_lines
                if line["start"] + 0.15 < clip["end"] < line["end"] - 0.15
            ]
            qa_checks.extend([
                {"clip_id": clip["id"], "check": "file_size", "ok": info["size_bytes"] > 0,
                 "text": f"{clip['id']}: {info['size_bytes']} bytes"},
                {"clip_id": clip["id"], "check": "duration", "ok": abs(info["duration"] - length) <= 0.5,
                 "text": f"{clip['id']}: duration {info['duration']:.2f}s, expected {length:.2f}s"},
                {"clip_id": clip["id"], "check": "resolution_aspect", "ok": (info["width"], info["height"]) == (1080, 1920),
                 "text": f"{clip['id']}: {info['width']}x{info['height']}"},
                {"clip_id": clip["id"], "check": "audio_video_sync", "ok": sync_delta <= 0.15,
                 "text": f"{clip['id']}: A/V stream duration delta {sync_delta:.3f}s"},
                {"clip_id": clip["id"], "check": "subtitle_burn_in", "ok": ass.is_file() and ass.stat().st_size > 0,
                 "text": f"{clip['id']}: ASS subtitle source present"},
                {"clip_id": clip["id"], "check": "sentence_opening", "ok": not starts_mid_sentence,
                 "text": (
                     f"{clip['id']}: điểm đầu nằm giữa câu: {starts_mid_sentence[0]['text'][:80]}"
                     if starts_mid_sentence else f"{clip['id']}: không phát hiện cắt giữa câu ở điểm đầu"
                 )},
                {"clip_id": clip["id"], "check": "sentence_conclusion", "ok": not ends_mid_sentence,
                 "text": (
                     f"{clip['id']}: điểm cuối nằm giữa câu: {ends_mid_sentence[0]['text'][:80]}"
                     if ends_mid_sentence else f"{clip['id']}: không phát hiện cắt giữa câu ở điểm cuối"
                 )},
            ])
            decoded = subprocess.run(
                [shutil.which("ffmpeg") or "ffmpeg", "-v", "info", "-nostats", "-i", str(output),
                 "-vf", "scale=320:-2,blackdetect=d=1.5:pix_th=0.05", "-f", "null", "-"],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                stdin=subprocess.DEVNULL, timeout=4 * 60 * 60,
            )
            decode_ok = decoded.returncode == 0 and not re.search(
                r"error while decoding|corrupt|invalid data", decoded.stderr, re.IGNORECASE
            )
            black = re.findall(r"black_start:([\d.]+)", decoded.stderr)
            qa_checks.append({
                "clip_id": clip["id"], "check": "decode", "ok": decode_ok,
                "text": f"{clip['id']}: full decode {'passed' if decode_ok else 'failed'}",
            })
            qa_checks.append({
                "clip_id": clip["id"], "check": "black_frames", "ok": not black,
                "text": f"{clip['id']}: black frames at {', '.join(black[:5])}" if black else f"{clip['id']}: no black intervals",
            })
        except subprocess.TimeoutExpired:
            qa_checks.append({"clip_id": clip["id"], "check": "decode", "ok": False,
                              "text": f"{clip['id']}: QA decode timed out; FFmpeg was terminated"})
        except Exception as exc:
            qa_checks.append({"clip_id": clip["id"], "check": "probe", "ok": False,
                              "text": f"{clip['id']}: {type(exc).__name__}: {exc}"})

    project.save("clip_qa", {
        "checks": qa_checks,
        "layout": {"canvas": "1080x1920", "media_window": "1080x1440 at y=240", "policy": "fit_pad_no_crop"},
        "manual_review_required": True,
        "proposal_status": clips_data.get("proposal_status", "manual_selection"),
    })
    failures = [item for item in qa_checks if not item.get("ok")]
    if failures:
        raise RuntimeError("Clip QA failed: " + "; ".join(item["text"] for item in failures[:8]))


def _clock(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def build_package(project: Project, log: Log) -> Path:
    """Everything needed to upload by hand, in one folder."""
    log("Đóng gói")
    text = project.load("publish")
    folder = project.renders / "package"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    for name in ("final.mp4", "final.srt"):
        # A hard link costs no disk space for a multi-gigabyte file.
        try:
            (folder / name.replace("final", "video")).hardlink_to(project.renders / name)
        except OSError:
            shutil.copy2(project.renders / name, folder / name.replace("final", "video"))
    if (project.renders / "clips").is_dir() and any((project.renders / "clips").iterdir()):
        shutil.copytree(project.renders / "clips", folder / "clips")
    # The thumbnail is a clean still from the finished picture, not a title card.
    thumbnail_path = extract_thumbnail(project.renders / "final.mp4", text["thumbnail_time"], folder / "thumbnail.jpg")
    with Image.open(thumbnail_path) as image:
        thumbnail_size = image.size
    report = project.load("report")
    expected_ratio = report["resolution"].split("x")
    ratio_ok = abs(thumbnail_size[0] / thumbnail_size[1] - int(expected_ratio[0]) / int(expected_ratio[1])) < 0.02
    checks = list(report.get("checks", []))
    checks.append({
        "ok": thumbnail_path.stat().st_size > 0 and ratio_ok,
        "text": (
            f"Thumbnail hợp lệ {thumbnail_size[0]}x{thumbnail_size[1]}, đúng tỷ lệ video"
            if thumbnail_path.stat().st_size > 0 and ratio_ok
            else "Thumbnail rỗng hoặc sai tỷ lệ khung hình video"
        ),
    })
    report["checks"] = checks
    report["problems"] = list(report.get("problems", [])) + [item["text"] for item in checks if not item["ok"] and item["text"] not in report.get("problems", [])]
    project.save("report", report)
    blocks = [text["description"].strip()]
    # YouTube only shows chapters when there are at least three, starting at 0:00.
    if len(text["chapters"]) >= 3:
        blocks.append("Nội dung:\n" + "\n".join(f"{_clock(c['time'])} {c['title']}" for c in text["chapters"]))
    blocks.append(" ".join("#" + t.lstrip("#") for t in text["hashtags"]))
    clips = [f"{c['id']}.mp4: {c['title']}" for c in project.load("clips")["clips"] if c.get("enabled", True)]
    (folder / "noi-dung-dang.txt").write_text(
        f"TIÊU ĐỀ\n{text['title']}\n\nMÔ TẢ\n" + "\n\n".join(b for b in blocks if b)
        + ("\n\nCLIP NGẮN\n" + "\n".join(clips) if clips else "") + "\n", encoding="utf-8")

    report = project.load("report")
    checks = list(report.get("checks", []))
    problems = list(report.get("problems", []))
    clip_checks = project.load("clip_qa", {}).get("checks", [])
    checks.extend(clip_checks)
    problems.extend(item["text"] for item in clip_checks if not item.get("ok") and item.get("text") not in problems)
    report["checks"], report["problems"] = checks, problems
    project.save("report", report)
    ready = bool(checks) and all(item.get("ok") is True for item in checks) and not problems
    source = project.load("source")
    assets = []
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            assets.append({
                "path": path.relative_to(folder).as_posix(),
                "size_bytes": path.stat().st_size,
            })
    selected_thumbnail_status = (
        "approved" if text.get("thumbnail_review_status") == "approved" else "pending_human_approval"
    )
    thumbnail_candidates = []
    for candidate in text.get("thumbnail_candidates", []):
        row = dict(candidate)
        if abs(float(row.get("time", -1)) - float(text["thumbnail_time"])) < 0.01:
            row["review_status"] = "approved" if selected_thumbnail_status == "approved" else "pending"
            row["approved"] = selected_thumbnail_status == "approved"
        thumbnail_candidates.append(row)

    manifest = {
        "product": "MediaLab",
        "publication_status": "ready_for_human_approval" if ready else "needs_review",
        "human_review_required": True,
        "source": {
            "documents": [
                {"name": doc.get("name"), "format": doc.get("format"), "words": doc.get("words")}
                for doc in source.get("documents", [])
            ],
            "skipped": source.get("skipped", []),
        },
        "output": {
            "duration_seconds": report.get("duration"),
            "resolution": report.get("resolution"),
            "aspect_ratio": source.get("output_ratio", "auto"),
        },
        "subtitles": {
            "file": "video.srt",
            "timing_source": project.load("cues", {}).get("timing_source", "Whisper ASR word-level timestamps"),
            "timing_status": project.load("cues", {}).get("timing_status", "estimated"),
            "human_verified": project.load("cues", {}).get("human_verified", False),
            "glossary_applied": project.load("cues", {}).get("glossary_applied", False),
            "note": "ASR timestamps are estimates; verify Vietnamese diacritics, names and technical terms before publication.",
        },
        "thumbnail": {
            "selected_time_seconds": text["thumbnail_time"],
            "selected_status": selected_thumbnail_status,
            "selected_is_fallback": bool(next((item.get("fallback") for item in text.get("thumbnail_candidates", [])
                                               if abs(float(item.get("time", -1)) - float(text["thumbnail_time"])) < 0.01), False)),
            "candidates": thumbnail_candidates,
            "strategy": "clean_still_scored_by_sharpness_contrast_and_exposure",
            "file": "thumbnail.jpg",
            "size_bytes": thumbnail_path.stat().st_size,
            "resolution": f"{thumbnail_size[0]}x{thumbnail_size[1]}",
        },
        "quality": {"checks": checks, "problems": problems},
        "clip_quality": clip_checks,
        "clip_layout": project.load("clip_qa", {}).get("layout", {
            "canvas": "1080x1920",
            "media_window": "1080x1440 at y=240",
            "policy": "fit_pad_no_crop",
        }),
        "clip_proposal": {
            "status": project.load("clips", {}).get("proposal_status", "manual_selection"),
            "method": project.load("clips", {}).get("proposal_method", "manual"),
            "transcript_confidence_median": project.load("clips", {}).get("transcript_confidence_median"),
            "human_review_required": True,
        },
        "assets": assets,
    }
    (folder / "media-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return folder
