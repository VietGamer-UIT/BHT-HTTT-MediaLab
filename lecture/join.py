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
AUDIO = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".wma"}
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
    audio_assets: list[dict[str, Any]] = []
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

        if suffix in AUDIO:
            if is_generated_output_path(name):
                skipped.append(f"{name}: nằm trong thư mục đầu ra, không tự nhập")
                continue
            inventory.append({"name": name, "bytes": size, "mtime_ns": path.stat().st_mtime_ns})
            with path.open("rb") as stream:
                fingerprint = hashlib.sha256(stream.read(1 << 20)).hexdigest()
            mark = (size, fingerprint)
            if mark in seen:
                skipped.append(f"{name}: trùng với file khác")
                continue
            try:
                info = json.loads(run([
                    "ffprobe", "-v", "error", "-print_format", "json",
                    "-show_streams", "-show_format", str(path),
                ]))
                audio_stream = next(s for s in info["streams"] if s["codec_type"] == "audio")
                seconds = float(info["format"]["duration"])
                if not math.isfinite(seconds) or seconds < 0.5:
                    raise ValueError("duration")
            except (RuntimeError, StopIteration, KeyError, TypeError, ValueError):
                skipped.append(f"{name}: không đọc được audio")
                continue
            seen.add(mark)
            audio_assets.append({
                "id": f"a{len(audio_assets) + 1}",
                "name": name,
                "kind": "audio",
                "path": str(path),
                "seconds": round(seconds, 3),
                "bytes": size,
                "mtime_ns": path.stat().st_mtime_ns,
                "fingerprint": fingerprint,
                "codec": audio_stream.get("codec_name"),
                "sample_rate": int(audio_stream.get("sample_rate") or 0),
                "channels": int(audio_stream.get("channels") or 0),
            })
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
            "fingerprint": mark[1],
            "taken": taken, "basis": basis, "lines": min(width, height),
            "width": width, "height": height,
            "hdr": video.get("color_transfer") in ("arib-std-b67", "smpte2084"),
            "sound": any(s["codec_type"] == "audio" for s in info["streams"]),
            **classification,
        })

    if not items:
        raise ValueError(f"Không thấy video hoặc ảnh nguồn nào đọc được trong: {folder}")

    apply_batch_classification(items)
    numbers = [NUMBER.match(Path(i["name"]).name) for i in items]
    if all(numbers):
        for item, number in zip(items, numbers):
            item.update(number=int(number[1]), basis="số đầu tên file")
    items.sort(key=lambda i: (i.get("number", 0), i["taken"], i["name"]))
    for n, item in enumerate(items, 1):
        item["id"] = f"f{n}"

    height = min(1080, max(720, max(i["lines"] for i in items))) // 2 * 2
    return {
        "ingest_schema": INGEST_SCHEMA_VERSION,
        "inventory_signature": inventory_signature(inventory),
        "path": str(folder), "origin": str(folder), "items": items,
        "documents": documents, "audio_assets": audio_assets, "skipped": skipped,
        "duration": sum(i["seconds"] for i in items),
        "width": round(height * 16 / 9 / 2) * 2, "height": height,
        "size_bytes": sum(i["bytes"] for i in items) + sum(a["bytes"] for a in audio_assets),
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
    frames = round(item["seconds"] * FPS)
    if not picture.is_file():
        source = ["-loop", "1", "-framerate", FPS] if item["kind"] == "image" else []
        partial = picture.with_suffix(".part.mp4")
        ffmpeg(*source, "-i", item["path"], "-map", "0:v:0", "-vf",
               f"fps={FPS}:start_time=0,{HDR if item['hdr'] else ''}{look}{_finish(*size)},tpad=stop_mode=clone:stop_duration=10",
               "-frames:v", frames, *_encode(codec), partial)
        _check_frames(partial, frames)
        partial.replace(picture)
    if not sound.is_file():
        partial = sound.with_suffix(".part.wav")
        out = ["-ac", "1", "-ar", RATE, "-c:a", "pcm_s16le"]
        if item["sound"]:
            raw = sound.with_suffix(".raw.wav")
            clean_voice(Path(item["path"]), raw)
            # Every microphone ends at the same speech level; silence stays silent.
            speech = float(np.percentile(loudness(raw), 90))
            gain = min(30.0, max(-12.0, -20 - speech)) if speech > -65 else 0.0
            ffmpeg("-i", raw, "-af", f"volume={gain:.1f}dB,alimiter=limit=0.85:level=0,apad=whole_len={frames * RATE // FPS}", *out, partial)
            raw.unlink()
        else:
            ffmpeg("-f", "lavfi", "-i", f"anullsrc=r={RATE}:cl=mono", "-t", item["seconds"] + 0.1, *out, partial)
        partial.replace(sound)
    return picture, sound, frames



def output_size(items: list[dict[str, Any]], ratio: str = "auto") -> tuple[int, int]:
    """Resolve a canvas from the duration-weighted orientation of source videos."""
    profiles = {
        "vertical": (1080, 1920),
        "landscape": (1920, 1080),
        "square": (1080, 1080),
    }
    if ratio in profiles:
        return profiles[ratio]

    videos = [item for item in items if item.get("kind") in {"video", "image"}]
    if not videos:
        return profiles["landscape"]

    weights = {"portrait": 0.0, "landscape": 0.0, "square": 0.0}
    for item in videos:
        orientation = str(item.get("orientation") or "landscape").strip().casefold()
        if orientation not in weights:
            orientation = "landscape"
        try:
            seconds = float(item.get("seconds", 1.0))
        except (TypeError, ValueError):
            seconds = 0.0
        if not math.isfinite(seconds) or seconds < 0:
            seconds = 0.0
        weights[orientation] += seconds

    portrait_seconds = weights["portrait"]
    landscape_seconds = weights["landscape"]
    square_seconds = weights["square"]
    if portrait_seconds <= 0 and landscape_seconds <= 0 and square_seconds <= 0:
        return profiles["landscape"]
    # Stable content-preserving tie-break: landscape first, then portrait, then square.
    # A tie must not crop academic slides or screen recordings by default.
    if landscape_seconds >= max(portrait_seconds, square_seconds):
        return profiles["landscape"]
    if portrait_seconds >= square_seconds:
        return profiles["vertical"]
    return profiles["square"]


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
    size = output_size(items, profile)
    camera = options.get("type") != "slides"
    voice_id = options.get("voice_track_id")
    audio_assets = {item["id"]: item for item in source.get("audio_assets", [])}
    voice_asset = audio_assets.get(voice_id) if voice_id else None
    if voice_id and (voice_asset is None or options.get("voice_rights_confirmed") is not True):
        raise ValueError("Voiceover chưa có trong inventory hoặc chưa xác nhận quyền sử dụng.")
    if voice_id and voice_id == options.get("music_track_id"):
        raise ValueError("Một file audio không thể đồng thời là voiceover và nhạc nền.")
    voice_signature = (
        [voice_id, voice_asset.get("mtime_ns"), voice_asset.get("bytes"), voice_asset.get("fingerprint")]
        if voice_asset else None
    )
    key = hashlib.sha256(json.dumps([
        camera, profile, size, voice_signature,
        [[i["path"], i["mtime"], i["bytes"]] for i in items],
    ]).encode()).hexdigest()[:16]
    final = project.dir / "join" / "joined.mp4"
    # A lone screen recording is used as-is only when no sidecar voiceover was selected.
    alone = not voice_id and not camera and profile == "auto" and len(items) == 1 and items[0]["sound"] and not items[0]["hdr"]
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
        project.save("source", {**source, **probe(Path(path)), "width": size[0], "height": size[1], "output_ratio": profile, "path": path, "key": key, "joined": False, "still": []})
        return
    final.parent.mkdir(exist_ok=True)
    log("Đo màu và độ sáng")
    stats = {i["id"]: measure(Path(i["path"]), i["seconds"]) for i in items if camera and i["kind"] == "video" and not i["hdr"]}
    middles = [s["middle"] for s in stats.values() if s]
    target = float(np.median(middles)) if middles else 0.5
    codec, pieces, still, at = encoder(), [], [], 0
    for n, item in enumerate(items, 1):
        log(f"Chuẩn hóa {n}/{len(items)}: {item['name']}")
        pieces.append(_piece(project, item, size, codec, correction(stats.get(item["id"]), target)))
        if not item["sound"]:
            still.append([at / FPS, (at + pieces[-1][2]) / FPS])
        at += pieces[-1][2]
    log("Ghép các file")
    listing, track = project.work / "join.txt", project.work / "join.wav"
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for p, _, _ in pieces), encoding="utf-8")
    if voice_asset:
        timeline_seconds = at / FPS
        ffmpeg(
            "-i", voice_asset["path"],
            "-af", (
                f"aresample={RATE}:async=1:first_pts=0,"
                f"apad=pad_dur={timeline_seconds:.3f},atrim=duration={timeline_seconds:.3f},"
                "asetpts=PTS-STARTPTS"
            ),
            "-ac", "1", "-ar", RATE, "-c:a", "pcm_s16le", track,
        )
    else:
        with wave.open(str(track), "wb") as out:
            out.setparams((1, 2, RATE, 0, "NONE", ""))
            for _, sound, frames in pieces:
                length = frames * RATE // FPS
                with wave.open(str(sound)) as part:
                    out.writeframes(part.readframes(length).ljust(length * 2, b"\0"))
    partial = final.with_suffix(".part.mp4")
    ffmpeg("-f", "concat", "-safe", "0", "-i", listing, "-i", track, "-map", "0:v", "-map", "1:a",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", partial)
    partial.replace(final)
    track.unlink()
    info = probe(final)
    if abs(info["duration"] - at / FPS) > 0.1:
        raise RuntimeError(f"Bản ghép dài {info['duration']:.2f}s, cần {at / FPS:.2f}s.")
    project.save("source", {
        **source, **info, "path": str(final), "key": key, "joined": True, "still": still,
        "voice_track_id": voice_id,
    })


def spare(cuts: list[dict[str, Any]], ranges: list[list[float]]) -> list[dict[str, Any]]:
    """Pictures and clips without sound are silent on purpose: take them out of the cuts."""
    for a, b in ranges:
        cuts = [
            {**c, "start": s, "end": e}
            for c in cuts for s, e in ((c["start"], min(c["end"], a)), (max(c["start"], b), c["end"])) if e - s > 0.3
        ]
    return cuts
