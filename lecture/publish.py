"""Short vertical clips and the ready-to-upload package."""

from __future__ import annotations

import json
import re
import shutil
import textwrap
from pathlib import Path
from typing import Any

from PIL import Image

from lecture.analyze import Log, sentences
from lecture.cuts import plain
from lecture.project import Project, ffmpeg, to_output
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
    """Rule-based picks; an agent or the reviewer can rewrite clips.json."""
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
    project.save("clips", {"clips": [
        {"id": f"k{i + 1}", "start": round(max(0, s - 0.2), 2), "end": round(e + 0.3, 2), "title": title, "enabled": True}
        for i, (_, s, e, title) in enumerate(sorted(chosen, key=lambda c: c[1]))
    ]})


def propose_text(project: Project) -> None:
    lines, report = final_lines(project), project.load("report")
    title = " ".join(re.sub(r"[_-]", " ", Path(project.load("source").get("origin", project.source)).stem).split())
    gap = max(120, report["duration"] / 12)
    chapters = [{"time": 0, "title": "Mở đầu"}]
    for line in lines:
        if TOPICS.search(plain(line["text"])) and line["start"] - chapters[-1]["time"] >= gap and report["duration"] - line["start"] > 30:
            chapters.append({"time": round(line["start"], 1), "title": _short(line["text"], 50)})

    source = project.load("source")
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
    """9:16: title above, the recording across the middle, large subtitles below."""
    colors, codec = _colors(project), encoder()
    folder = project.renders / "clips"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    cues = project.load("cues")["cues"]
    clips = [c for c in project.load("clips")["clips"] if c["enabled"]]
    for i, clip in enumerate(clips):
        log(f"Dựng clip {i + 1}/{len(clips)}")
        length = clip["end"] - clip["start"]
        events = [(0, length, "Title", clip["title"])] + [
            (c["start"] - clip["start"], min(length, c["end"] - clip["start"]), "Sub", c["text"])
            for c in cues if c["end"] > clip["start"] and c["start"] < clip["end"] - 0.1
        ]
        ass = project.work / f"{clip['id']}.ass"
        _ass(ass, (1080, 1920), {"Title": (72, colors["accent"], 2, 1390), "Sub": (60, colors["text"], 8, 1250)}, events)
        # Run inside the folder: drive letters cannot be escaped reliably in the ass filter.
        ffmpeg("-ss", clip["start"], "-t", f"{length:.2f}", "-i", project.renders / "final.mp4", "-vf",
               f"scale=1080:-2,pad=1080:1920:0:580:color={colors['background'].replace('#', '0x')},ass={ass.name},format=yuv420p",
               "-af", f"afade=t=in:d=0.1,afade=t=out:st={length - 0.2:.2f}:d=0.2", *codec, "-c:a", "aac", "-b:a", "160k",
               "-movflags", "+faststart", folder / f"{clip['id']}.mp4", cwd=project.work)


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
    clips = [f"{c['id']}.mp4: {c['title']}" for c in project.load("clips")["clips"] if c["enabled"]]
    (folder / "noi-dung-dang.txt").write_text(
        f"TIÊU ĐỀ\n{text['title']}\n\nMÔ TẢ\n" + "\n\n".join(b for b in blocks if b)
        + ("\n\nCLIP NGẮN\n" + "\n".join(clips) if clips else "") + "\n", encoding="utf-8")

    report = project.load("report")
    checks = report.get("checks", [])
    problems = report.get("problems", [])
    ready = bool(checks) and all(item.get("ok") is True for item in checks) and not problems
    source = project.load("source")
    assets = []
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            assets.append({
                "path": path.relative_to(folder).as_posix(),
                "size_bytes": path.stat().st_size,
            })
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
        "thumbnail": {
            "selected_time_seconds": text["thumbnail_time"],
            "selected_status": "pending_human_approval",
            "selected_is_fallback": bool(next((item.get("fallback") for item in text.get("thumbnail_candidates", [])
                                               if abs(float(item.get("time", -1)) - float(text["thumbnail_time"])) < 0.01), False)),
            "candidates": text.get("thumbnail_candidates", []),
            "strategy": "clean_still_scored_by_sharpness_contrast_and_exposure",
            "file": "thumbnail.jpg",
            "size_bytes": thumbnail_path.stat().st_size,
            "resolution": f"{thumbnail_size[0]}x{thumbnail_size[1]}",
        },
        "quality": {"checks": checks, "problems": problems},
        "assets": assets,
    }
    (folder / "media-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return folder
