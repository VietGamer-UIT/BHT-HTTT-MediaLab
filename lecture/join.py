"""Turn a folder of raw clips and pictures into one even recording."""

from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import wave
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

from lecture.analyze import Log, loudness
from lecture.look import correction, measure
from lecture.project import FPS, Project, ffmpeg, probe, run
from lecture.voice import POLISH, clean_voice
from lecture.ingest import (
    INGEST_SCHEMA_VERSION, apply_batch_classification, classify_media,
    extract_script_text, inventory_signature, is_document_path, is_generated_output_path,
)

VIDEO = {".mp4", ".mov", ".mkv", ".avi", ".m4v", ".webm", ".mts", ".m2ts", ".ts", ".wmv", ".3gp", ".flv", ".mpg", ".mpeg"}
IMAGE = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic"}
IMAGE_SECONDS = 5.0
RATE = 48000
STAMP = re.compile(r"(20\d\d)[-_.]?(\d\d)[-_.]?(\d\d)[-_ T.]*(\d\d)[-_.:h]?(\d\d)[-_.:m]?(\d\d)")
NUMBER = re.compile(r"\s*(\d{1,3})(?!\d)")
HDR = ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
       "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")


def _taken(path: Path, tags: dict[str, str]) -> tuple[float, str]:
    """When it was shot: camera metadata, then the file name, then the file date."""
    try:
        taken = datetime.fromisoformat(tags["creation_time"].replace("Z", "+00:00")).timestamp()
        if taken > datetime(2005, 1, 1).timestamp():  # cameras without a clock write 1904 or 1970
            return taken, "máy quay ghi"
    except (KeyError, ValueError, OSError):
        pass
    if match := STAMP.search(path.stem):
        try:
            return datetime(*map(int, match.groups())).timestamp(), "theo tên file"
        except ValueError:
            pass
    return path.stat().st_mtime, "ngày của file, dễ sai"


def scan_folder(folder: Path) -> dict[str, Any]:
    """Inventory media and script documents without mixing generated exports in."""
    items: list[dict[str, Any]] = []
    documents: list[dict[str, Any]] = []
    skipped, seen, inventory = [], set(), []
    paths = sorted(folder.rglob("*")) if folder.is_dir() else [folder]

    for path in paths:
        if not path.is_file():
            continue
        name = path.relative_to(folder).as_posix() if path != folder else path.name
        suffix = path.suffix.casefold()
        size = path.stat().st_size

        if is_document_path(path):
            if is_generated_output_path(name):
                skipped.append(f"{name}: nằm trong thư mục đầu ra, không tự nhập")
                continue
            inventory.append({"name": name, "bytes": size, "mtime_ns": path.stat().st_mtime_ns})
            try:
                text = extract_script_text(path)
                documents.append({
                    "id": f"d{len(documents) + 1}", "name": name, "path": str(path),
                    "format": suffix.lstrip("."), "bytes": size, "mtime": path.stat().st_mtime,
                    "mtime_ns": path.stat().st_mtime_ns, "characters": len(text),
                    "words": len(text.split()), "text": text,
                })
            except ValueError as exc:
                skipped.append(f"{name}: không đọc được kịch bản ({exc})")
            continue

        kind = "video" if suffix in VIDEO else "image" if suffix in IMAGE else None
        if not kind:
            continue
        if is_generated_output_path(name):
            skipped.append(f"{name}: nằm trong thư mục đầu ra, không tự nhập")
            continue

        inventory.append({"name": name, "bytes": size, "mtime_ns": path.stat().st_mtime_ns})
        with path.open("rb") as f:
            mark = (size, hashlib.sha256(f.read(1 << 20)).hexdigest())
        if mark in seen:
            skipped.append(f"{name}: trùng với file khác")
            continue
        try:
            info = json.loads(run([
                "ffprobe", "-v", "error", "-print_format", "json",
                "-show_streams", "-show_format", str(path),
            ]))
            video = next(s for s in info["streams"] if s["codec_type"] == "video")
            audio = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
            seconds = IMAGE_SECONDS if kind == "image" else float(info["format"]["duration"])
            if seconds < 0.5:
                raise ValueError
        except (RuntimeError, StopIteration, KeyError, ValueError):
            skipped.append(f"{name}: không đọc được")
            continue

        seen.add(mark)
        taken, basis = _taken(path, info["format"].get("tags", {}))
        width, height = int(video["width"]), int(video["height"])
        classification = classify_media(name, kind=kind, width=width, height=height)
        items.append({
            "path": str(path), "name": name, "kind": kind, "seconds": round(seconds, 3),
            "bytes": size, "mtime": path.stat().st_mtime, "mtime_ns": path.stat().st_mtime_ns,
            "taken": taken, "basis": basis, "lines": min(width, height),
            "width": width, "height": height,
            "video_codec": video.get("codec_name"),
            "frame_rate": video.get("avg_frame_rate") or video.get("r_frame_rate"),
            "hdr": video.get("color_transfer") in ("arib-std-b67", "smpte2084"),
            "sound": audio is not None,
            "audio_codec": audio.get("codec_name") if audio else None,
            "audio_sample_rate": audio.get("sample_rate") if audio else None,
            "audio_channels": audio.get("channels") if audio else None,
            **classification,
        })

    if not any(i["kind"] == "video" for i in items):
        raise ValueError(f"Không thấy video nguồn nào đọc được trong: {folder}")

    apply_batch_classification(items)
    numbers = [NUMBER.match(Path(i["name"]).name) for i in items]
    if all(numbers):
        for item, number in zip(items, numbers):
            item.update(number=int(number[1]), basis="số đầu tên file")
    items.sort(key=lambda i: (i.get("number", 0), i["taken"], i["name"]))
    for n, item in enumerate(items, 1):
        item["id"] = f"f{n}"

    height = min(1080, max(720, max(i["lines"] for i in items if i["kind"] == "video"))) // 2 * 2
    return {
        "ingest_schema": INGEST_SCHEMA_VERSION,
        "inventory_signature": inventory_signature(inventory),
        "path": str(folder), "origin": str(folder), "items": items,
        "documents": documents, "skipped": skipped,
        "duration": sum(i["seconds"] for i in items),
        "width": round(height * 16 / 9 / 2) * 2, "height": height,
        "size_bytes": sum(i["bytes"] for i in items),
    }

def chosen(project: Project) -> list[dict[str, Any]]:
    items = {i["id"]: i for i in project.load("source")["items"]}
    order = project.load("options", {}).get("order") or [
        {"id": item_id, "enabled": item.get("include_by_default", True)}
        for item_id, item in items.items()
    ]
    return [items[o["id"]] for o in order if o["enabled"] and o["id"] in items]


def _piece(project: Project, item: dict[str, Any], size: tuple[int, int], codec: list[str], look: str) -> tuple[Path, Path, int]:
    """One clip at the shared size and frame rate, with sound of exactly the same length."""
    from lecture.render import _check_frames, _encode, _finish

    key = hashlib.sha256(json.dumps([item["path"], item["mtime"], item["bytes"], size, codec, look, POLISH]).encode()).hexdigest()[:16]
    picture, sound = (project.dir / "join" / f"{key}{ext}" for ext in (".mp4", ".wav"))
    picture.parent.mkdir(parents=True, exist_ok=True)
    sound.parent.mkdir(parents=True, exist_ok=True)
    frames = round(item["seconds"] * FPS)
    if not picture.is_file():
        source = ["-loop", "1", "-framerate", FPS] if item["kind"] == "image" else []
        partial = picture.with_suffix(".part.mp4")
        try:
            ffmpeg(*source, "-i", item["path"], "-map", "0:v:0", "-vf",
                   f"fps={FPS}:start_time=0,{HDR if item['hdr'] else ''}{look}{_finish(*size)},tpad=stop_mode=clone:stop_duration=10",
                   "-frames:v", frames, *_encode(codec), partial)
            _check_frames(partial, frames)
            partial.replace(picture)
        finally:
            partial.unlink(missing_ok=True)
    if not sound.is_file():
        partial = sound.with_suffix(".part.wav")
        raw = sound.with_suffix(".raw.wav")
        out = ["-ac", "1", "-ar", RATE, "-c:a", "pcm_s16le"]
        try:
            if item["sound"]:
                clean_voice(Path(item["path"]), raw)
                # Every microphone ends at the same speech level; silence stays silent.
                speech = float(np.percentile(loudness(raw), 90))
                gain = min(30.0, max(-12.0, -20 - speech)) if speech > -65 else 0.0
                ffmpeg("-i", raw, "-af", f"volume={gain:.1f}dB,alimiter=limit=0.85:level=0,apad=whole_len={frames * RATE // FPS}", *out, partial)
            else:
                ffmpeg("-f", "lavfi", "-i", f"anullsrc=r={RATE}:cl=mono", "-t", item["seconds"] + 0.1, *out, partial)
            partial.replace(sound)
        finally:
            partial.unlink(missing_ok=True)
            raw.unlink(missing_ok=True)
    return picture, sound, frames



def can_passthrough(item: dict[str, Any], size: tuple[int, int]) -> bool:
    """A source can bypass normalization only when its canvas matches the chosen profile."""
    width, height = size
    expected = "square" if width == height else "portrait" if height > width else "landscape"
    return item.get("orientation") == expected and (item.get("width"), item.get("height")) == size


def resolve_output_profile(
    items: list[dict[str, Any]],
    ratio: str = "auto",
    content_type: str = "auto",
) -> dict[str, Any]:
    """Resolve the output canvas and describe every fit/padding decision.

    Auto is duration-weighted for every content type, including slides and
    screen recordings. Sources are fitted inside the canvas; they are never
    cropped to force a target ratio.
    """
    profiles = {
        "vertical": (1080, 1920),
        "landscape": (1920, 1080),
        "square": (1080, 1080),
    }
    labels = {"vertical": "9:16", "landscape": "16:9", "square": "1:1"}
    weights = {"portrait": 0.0, "landscape": 0.0, "square": 0.0}
    if ratio in profiles:
        selected = ratio
        reason = f"Operator chọn thủ công tỷ lệ {labels[selected]}."
    else:
        for item in items:
            orientation = str(item.get("orientation") or "").strip().casefold()
            width, height = item.get("width"), item.get("height")
            if orientation not in weights and width and height:
                orientation = "square" if width == height else "portrait" if height > width else "landscape"
            if orientation not in weights:
                continue
            try:
                seconds = float(item.get("seconds", 0.0))
            except (TypeError, ValueError):
                seconds = 0.0
            if not math.isfinite(seconds) or seconds < 0:
                seconds = 0.0
            weights[orientation] += seconds

        # Stable tie-break: landscape, then portrait, then square. A tie is
        # still surfaced as mixed input so the operator can override Auto.
        priority = {"landscape": 2, "portrait": 1, "square": 0}
        if max(weights.values(), default=0.0) <= 0:
            selected = "landscape"
            reason = "Không có thời lượng/tỷ lệ nguồn hợp lệ; dùng mặc định 16:9."
        else:
            selected_orientation = max(weights, key=lambda value: (weights[value], priority[value]))
            selected = {"portrait": "vertical", "landscape": "landscape", "square": "square"}[selected_orientation]
            total = sum(weights.values())
            share = weights[selected_orientation] / total if total else 0.0
            reason = (
                f"Auto chọn {labels[selected]} vì nguồn {selected_orientation} chiếm "
                f"{weights[selected_orientation]:.1f}s/{total:.1f}s ({share:.0%}) theo tổng thời lượng."
            )

    width, height = profiles[selected]
    target_aspect = width / height
    source_layouts: list[dict[str, Any]] = []
    for item in items:
        source_width, source_height = item.get("width"), item.get("height")
        padding = False
        if source_width and source_height:
            try:
                source_aspect = float(source_width) / float(source_height)
                padding = not math.isclose(source_aspect, target_aspect, rel_tol=0.005, abs_tol=0.005)
            except (TypeError, ValueError, ZeroDivisionError):
                padding = True
        source_layouts.append({
            "source_id": item.get("id"),
            "name": item.get("name"),
            "orientation": item.get("orientation", "unknown"),
            "source_width": source_width,
            "source_height": source_height,
            "seconds": item.get("seconds", 0.0),
            "padding_required": padding,
            "fit_policy": "scale_down_and_pad" if padding else "native_canvas",
        })

    orientations = {
        str(item.get("orientation") or "").strip().casefold()
        for item in items
        if str(item.get("orientation") or "").strip().casefold() in {"portrait", "landscape", "square"}
    }
    warnings = []
    if len(orientations) > 1:
        warnings.append(
            "Project có nhiều orientation nguồn. Auto dùng tổng thời lượng; "
            "các nguồn khác tỷ lệ sẽ được fit và padding, không crop."
        )
    padded = [item for item in source_layouts if item["padding_required"]]
    if padded:
        warnings.append(
            f"{len(padded)} nguồn cần padding/letterbox để vừa canvas {labels[selected]}; "
            "hãy kiểm tra preview và độ dễ đọc của slide."
        )

    return {
        "requested_ratio": ratio,
        "selected_profile": selected,
        "ratio": labels[selected],
        "width": width,
        "height": height,
        "content_type": content_type,
        "reason": reason,
        "duration_by_orientation": {key: round(value, 3) for key, value in weights.items()}
        if ratio not in profiles else None,
        "mixed_orientations": len(orientations) > 1,
        "padding_required": bool(padded),
        "padding_source_ids": [item["source_id"] for item in padded],
        "layout_policy": "fit_pad_no_crop",
        "source_layouts": source_layouts,
        "warnings": warnings,
    }


def output_size(
    items: list[dict[str, Any]],
    ratio: str = "auto",
    content_type: str = "auto",
) -> tuple[int, int]:
    """Return the canvas dimensions from the shared output-profile decision."""
    profile = resolve_output_profile(items, ratio, content_type)
    return profile["width"], profile["height"]


def join(project: Project, log: Log) -> None:
    """Build the single recording every later stage reads."""
    from lecture.render import encoder

    source = project.load("source")
    if "items" not in source:
        return
    items = chosen(project)
    if not items:
        raise RuntimeError("Chưa chọn video nào để ghép.")
    options = project.load("options", {})
    profile = options.get("output_ratio", "auto")
    output_profile = resolve_output_profile(items, profile, options.get("type", "auto"))
    size = (output_profile["width"], output_profile["height"])
    camera = options.get("type") != "slides"
    key = hashlib.sha256(json.dumps([camera, profile, size, [[i["path"], i["mtime"], i["bytes"]] for i in items]]).encode()).hexdigest()[:16]
    final = project.dir / "join" / "joined.mp4"
    # A lone screen recording is used as-is only when the user selected automatic sizing.
    alone = (
        not camera and profile == "auto" and len(items) == 1
        and items[0]["sound"] and not items[0]["hdr"] and can_passthrough(items[0], size)
    )
    if source.get("key") == key and (alone or final.is_file()):
        return
    # A new order moves every timestamp, so nothing measured before is valid.
    shutil.rmtree(project.work, ignore_errors=True)
    for old in project.artifacts.glob("*.json"):
        if old.stem not in ("source", "options", "script"):
            old.unlink()
    project.work.mkdir(parents=True)
    if alone:
        path = items[0]["path"]
        info = probe(Path(path))
        duration = float(info["duration"])
        timeline_sources = [{
            "source_id": items[0]["id"], "source_path": path,
            "source_start": 0.0, "source_end": duration,
            "timeline_start": 0.0, "timeline_end": duration,
            "kind": items[0]["kind"], "orientation": items[0].get("orientation", "unknown"),
            "padding_applied": output_profile["source_layouts"][0]["padding_required"],
        }]
        project.save("source", {**source, **info, "width": size[0], "height": size[1], "output_ratio": profile,
                                "output_profile": output_profile,
                                "path": path, "key": key, "joined": False, "still": [],
                                "timeline_sources": timeline_sources})
        return
    final.parent.mkdir(exist_ok=True)
    log("Đo màu và độ sáng")
    stats = {i["id"]: measure(Path(i["path"]), i["seconds"]) for i in items if camera and i["kind"] == "video" and not i["hdr"]}
    middles = [s["middle"] for s in stats.values() if s]
    target = float(np.median(middles)) if middles else 0.5
    codec, pieces, still, at = encoder(), [], [], 0
    timeline_sources = []
    for n, item in enumerate(items, 1):
        log(f"Chuẩn hóa {n}/{len(items)}: {item['name']}")
        pieces.append(_piece(project, item, size, codec, correction(stats.get(item["id"]), target)))
        frames = pieces[-1][2]
        if not item["sound"]:
            still.append([at / FPS, (at + frames) / FPS])
        timeline_sources.append({
            "source_id": item["id"], "source_path": item["path"],
            "source_start": 0.0, "source_end": frames / FPS,
            "timeline_start": at / FPS, "timeline_end": (at + frames) / FPS,
            "kind": item["kind"], "orientation": item.get("orientation", "unknown"),
            "padding_applied": output_profile["source_layouts"][n - 1]["padding_required"],
        })
        at += frames
    log("Ghép các file")
    listing, track = project.work / "join.txt", project.work / "join.wav"
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for p, _, _ in pieces), encoding="utf-8")
    with wave.open(str(track), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", ""))
        for _, sound, frames in pieces:
            length = frames * RATE // FPS
            with wave.open(str(sound)) as part:
                out.writeframes(part.readframes(length).ljust(length * 2, b"\0"))
    partial = final.with_suffix(".part.mp4")
    try:
        ffmpeg("-f", "concat", "-safe", "0", "-i", listing, "-i", track, "-map", "0:v", "-map", "1:a",
               "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", partial)
        partial.replace(final)
    finally:
        partial.unlink(missing_ok=True)
        track.unlink(missing_ok=True)
    info = probe(final)
    if abs(info["duration"] - at / FPS) > 0.1:
        raise RuntimeError(f"Bản ghép dài {info['duration']:.2f}s, cần {at / FPS:.2f}s.")
    project.save("source", {**source, **info, "path": str(final), "key": key, "joined": True,
                            "output_profile": output_profile,
                            "still": still, "timeline_sources": timeline_sources})


def spare(cuts: list[dict[str, Any]], ranges: list[list[float]]) -> list[dict[str, Any]]:
    """Pictures and clips without sound are silent on purpose: take them out of the cuts."""
    for a, b in ranges:
        cuts = [
            {**c, "start": s, "end": e}
            for c in cuts for s, e in ((c["start"], min(c["end"], a)), (max(c["start"], b), c["end"])) if e - s > 0.3
        ]
    return cuts
