"""Shared brand packaging: intro, outro and watermark for every final render.

`video_compose` calls `apply_branding` on each rendered MP4, whatever runtime
made it, so projects never author their own intro/outro. The profile comes from
`branding.default_profile` in config.yaml; a video overrides it with
`edit_decisions.metadata.branding` (a profile path, or false for no branding).
"""

from __future__ import annotations

import base64
import hashlib
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional

import yaml

from lib.config_model import OpenMontageConfig

REPO_ROOT = Path(__file__).resolve().parent.parent
COMPOSER_DIR = REPO_ROOT / "remotion-composer"
CARD_ENTRY = COMPOSER_DIR / "src" / "BrandCard.tsx"
CACHE_DIR = COMPOSER_DIR / "out" / "branding"

# Two soft decaying notes, so the cards are not dead air.
CHIME = (
    "0.10*sin(2*PI*523.25*t)*exp(-3*t)*min(t*60\\,1)"
    "+0.08*sin(2*PI*783.99*t)*exp(-2.5*(t-0.28))*gte(t\\,0.28)*min((t-0.28)*60\\,1)"
)


def load_brand(edit_decisions: Optional[dict[str, Any]] = None) -> Optional[dict[str, Any]]:
    """Resolve the active brand profile, or None when branding is off."""
    metadata = (edit_decisions or {}).get("metadata") or {}
    choice = metadata.get("branding")
    if choice is None:
        choice = OpenMontageConfig.load().branding.default_profile
    if not choice:
        return None
    path = Path(choice)
    if not path.is_absolute():
        path = REPO_ROOT / path
    brand = yaml.safe_load(path.read_text(encoding="utf-8"))
    logo = path.parent / brand["logo"] if brand.get("logo") else None
    brand["logo_path"] = str(logo) if logo and logo.is_file() else None
    brand["profile_path"] = str(path)
    if metadata.get("brand_intro") is False and brand.get("intro"):
        # Short lesson videos open straight on the question; the logo plays at the end.
        brand["intro"] = {**brand["intro"], "enabled": False}
    return brand


def resolve_font_family(brand: Optional[dict[str, Any]] = None) -> str:
    """Resolve the configured brand font to an installed family with Vietnamese glyphs."""
    active = brand or load_brand() or {}
    stack = str(active.get("font") or "'Segoe UI', 'Be Vietnam Pro', 'Noto Sans', sans-serif")
    candidates = [name.strip().strip("'\\\"") for name in stack.split(",") if name.strip()]
    matcher = shutil.which("fc-match")
    if matcher:
        for candidate in candidates:
            if candidate.casefold() in {"sans-serif", "serif", "monospace"}:
                continue
            try:
                result = subprocess.run(
                    [matcher, "-f", "%{family}", candidate],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=5, check=False,
                )
            except (OSError, subprocess.TimeoutExpired):
                continue
            family = result.stdout.strip().split(",")[0]
            if result.returncode == 0 and family:
                return family
        return "DejaVu Sans"
    if os.name == "nt":
        windows_fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        for candidate, filename in (
            ("Segoe UI", "segoeui.ttf"),
            ("Be Vietnam Pro", "BeVietnamPro-Regular.ttf"),
            ("Noto Sans", "NotoSans-Regular.ttf"),
        ):
            if (windows_fonts / filename).is_file():
                return candidate
        return "Arial"
    return next((name for name in candidates if name.casefold() not in {"sans-serif", "serif", "monospace"}), "DejaVu Sans")


def _run(cmd: list[str], cwd: Optional[Path] = None) -> str:
    cmd = [shutil.which(cmd[0]) or cmd[0], *cmd[1:]]
    try:
        proc = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=4 * 60 * 60,
        )
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError(f"{Path(cmd[0]).name} exceeded the 4-hour media rendering timeout.") from exc
    if proc.returncode != 0:
        raise RuntimeError(f"{Path(cmd[0]).name} failed: {(proc.stderr or proc.stdout)[-1500:]}")
    return proc.stdout


def _probe(path: Path) -> dict[str, Any]:
    info = json.loads(_run([
        "ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)
    ]))
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    return {
        "width": int(video["width"]),
        "height": int(video["height"]),
        "fps": video["r_frame_rate"],
        "duration": float(info["format"]["duration"]),
        "has_audio": any(s["codec_type"] == "audio" for s in info["streams"]),
    }


def render_card(kind: str, brand: dict[str, Any], width: int, height: int, seconds: float = 1.0) -> Path:
    """One brand card: the brand's own file when it has one, else drawn by Remotion."""
    section = brand.get(kind) or {}
    # A vertical frame prefers the club's own 9:16 clip; any other clip is fitted over a blurred fill.
    vertical = height > width
    names = (
        (section.get("video_vertical"), section.get("video"), section.get("fallback_video"))
        if vertical else (section.get("video"), section.get("fallback_video"))
    )
    for own in names:
        if own and (path := Path(brand["profile_path"]).parent / own).is_file():
            return path
    if kind == "watermark" and brand["logo_path"] and not brand["logo_path"].lower().endswith(".svg"):
        source = Path(brand["logo_path"])
        key = hashlib.sha256(source.read_bytes() + str(width).encode()).hexdigest()[:16]
        output = CACHE_DIR / f"logo-{key}.png"
        if not output.exists():
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            partial = output.with_name("partial-" + output.name)
            _run(["ffmpeg", "-y", "-v", "error", "-i", str(source), "-vf", f"scale={width}:-2:flags=lanczos", str(partial)])
            partial.replace(output)
        return output
    logo = None
    if brand["logo_path"]:
        raw = Path(brand["logo_path"]).read_bytes()
        mime = mimetypes.guess_type(brand["logo_path"])[0] or "image/png"
        logo = f"data:{mime};base64,{base64.b64encode(raw).decode()}"
    props = json.dumps({
        "kind": kind, "width": width, "height": height, "seconds": seconds, "logo": logo,
        "name": brand["name"], "department": brand.get("department", ""),
        "line": brand.get("outro", {}).get("text", "") if kind == "outro" else brand.get("tagline", ""),
        "colors": brand["colors"], "font": brand["font"],
    }, ensure_ascii=False, sort_keys=True)
    key = hashlib.sha256(CARD_ENTRY.read_bytes() + props.encode("utf-8")).hexdigest()[:16]
    still = kind == "watermark"
    output = CACHE_DIR / f"{kind}-{key}.{'png' if still else 'mp4'}"
    if output.exists():
        return output
    public_dir = CACHE_DIR / "public"
    public_dir.mkdir(parents=True, exist_ok=True)
    props_path = CACHE_DIR / f"{kind}-{key}.json"
    props_path.write_text(props, encoding="utf-8")
    partial = output.with_name("partial-" + output.name)
    _run([
        "npx", "remotion", "still" if still else "render", str(CARD_ENTRY), "BrandCard", str(partial),
        f"--props={props_path}", f"--public-dir={public_dir}",
        *(["--image-format=png"] if still else ["--crf=14"]), *remotion_gl_flags(),
    ], cwd=COMPOSER_DIR)
    partial.replace(output)
    return output


def remotion_gl_flags() -> list[str]:
    """On Windows, let Chrome draw the frames on the graphics card (ANGLE/Direct3D) instead of the CPU.
    MEDIALAB_GL picks another renderer; MEDIALAB_GL=off keeps Remotion's default."""
    choice = os.environ.get("MEDIALAB_GL", "angle" if sys.platform == "win32" else "off").strip()
    return [] if choice in ("", "off") else [f"--gl={choice}"]


def shift_srt(text: str, seconds: float) -> str:
    """Delay every SRT timestamp by `seconds`."""
    def move(match: re.Match[str]) -> str:
        h, m, s, ms = (int(g) for g in match.groups())
        total = round(((h * 60 + m) * 60 + s + seconds) * 1000) + ms
        return f"{total // 3600000:02d}:{total // 60000 % 60:02d}:{total // 1000 % 60:02d},{total % 1000:03d}"
    return re.sub(r"(\d{2}):(\d{2}):(\d{2}),(\d{3})", move, text)


def _watermark_position(position: str, margin: int) -> tuple[str, str]:
    """Resolve a watermark anchor such as top-center; legacy profiles default to top-right."""
    vertical, separator, horizontal = position.partition("-")
    if not separator or vertical not in ("top", "bottom") or horizontal not in ("left", "center", "right"):
        raise ValueError(f"Invalid watermark position: {position}")
    x = {
        "left": str(margin),
        "center": "(W-w)/2",
        "right": f"W-w-{margin}",
    }[horizontal]
    y = str(margin) if vertical == "top" else f"H-h-{margin}"
    return x, y


def apply_branding(video: Path, edit_decisions: Optional[dict[str, Any]] = None) -> Optional[dict[str, Any]]:
    """Wrap `video` in place with the brand intro, outro and watermark.

    Also writes `<video>.srt`, shifted by the intro, when the edit has an SRT.
    Returns what was applied, or None when branding is off.
    """
    brand = load_brand(edit_decisions)
    if brand is None:
        return None
    body = _probe(video)
    width, height = body["width"], body["height"]
    inputs, graph, joined = [], [], []
    lengths: list[float] = []

    def add_input(*args: str) -> int:
        inputs.extend(args)
        return inputs.count("-i") - 1

    def add_part(index: int, audio: str, video_label: Optional[str] = None, seconds: float = 0.0) -> None:
        n = len(joined)
        lengths.append(seconds)
        graph.append(
            f"{video_label or f'[{index}:v]'}scale={width}:{height}"
            f":force_original_aspect_ratio=decrease:out_range=tv:out_color_matrix=bt709,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=white,fps={body['fps']},"
            f"setsar=1,format=yuv420p,settb=AVTB[v{n}]"
        )
        graph.append(f"{audio}aresample=48000,aformat=channel_layouts=stereo[a{n}]")
        joined.append(f"[v{n}][a{n}]")

    def add_card(kind: str) -> float:
        section = brand.get(kind) or {}
        if not section.get("enabled"):
            return 0.0
        seconds = float(section["seconds"])
        card = render_card(kind, brand, width, height, seconds)
        index = add_input("-i", str(card))
        own = card.suffix.lower() == ".mp4" and Path(brand["profile_path"]).parent in card.parents
        label = None
        if own:
            # The club's own clip keeps its length and its sound. When its shape differs
            # from the video (a 16:9 outro in a 9:16 video), a blurred copy fills the bars.
            info = _probe(card)
            seconds = info["duration"]
            if (info["width"], info["height"]) != (width, height):
                graph.append(
                    f"[{index}:v]split[{kind}a][{kind}b];"
                    f"[{kind}a]scale={width}:{height}:force_original_aspect_ratio=increase,"
                    f"crop={width}:{height},boxblur=40:2,eq=brightness=-0.08[{kind}bg];"
                    f"[{kind}b]scale={width}:{height}:force_original_aspect_ratio=decrease[{kind}fg];"
                    f"[{kind}bg][{kind}fg]overlay=(W-w)/2:(H-h)/2[{kind}v]"
                )
                label = f"[{kind}v]"
            if info["has_audio"]:
                add_part(index, f"[{index}:a]apad,atrim=0:{seconds},", label, seconds)
                return seconds
        add_part(index, f"aevalsrc={CHIME}:d={seconds}:s=48000,", label, seconds)
        return seconds

    intro = add_card("intro")
    body_index = add_input("-i", str(video))
    mark = brand.get("watermark") or {}
    label = None
    vertical = height > width
    if mark.get("enabled"):
        # 9:16 videos get a larger logo placed a little lower (phone apps draw over the very top).
        ratio = mark.get("vertical_width_ratio", mark["width_ratio"]) if vertical else mark["width_ratio"]
        mark_width = round(width * ratio / 2) * 2
        mark_index = add_input("-i", str(render_card("watermark", brand, mark_width, mark_width)))
        margin = round(width * (mark.get("vertical_margin_ratio", mark["margin_ratio"]) if vertical else mark["margin_ratio"]))
        position = str(mark.get("position", "top-right"))
        x, y = _watermark_position(position, margin)
        graph.append(f"[{mark_index}:v]format=rgba,colorchannelmixer=aa={mark['opacity']}[wm]")
        graph.append(f"[{body_index}:v][wm]overlay={x}:{y}[marked]")
        label = "[marked]"
    duration = body["duration"]
    add_part(
        body_index,
        f"[{body_index}:a]apad,atrim=0:{duration}," if body["has_audio"]
        else f"anullsrc=r=48000:cl=stereo:d={duration},",
        label,
        duration,
    )
    outro = add_card("outro")
    # Soft cross-fades between intro, lesson and outro instead of hard cuts.
    fade = float(brand.get("transition_seconds", 0.5))
    fade = max(0.0, min(fade, min(lengths) / 3)) if len(lengths) > 1 else 0.0
    if fade <= 0:
        graph.append(f"{''.join(joined)}concat=n={len(joined)}:v=1:a=1[v][a]")
    else:
        video_label, audio_label, total = "[v0]", "[a0]", lengths[0]
        for n in range(1, len(joined)):
            last = n == len(joined) - 1
            out_v, out_a = ("[v]", "[a]") if last else (f"[x{n}]", f"[y{n}]")
            graph.append(f"{video_label}[v{n}]xfade=transition=fade:duration={fade}:offset={total - fade:.3f}{out_v}")
            graph.append(f"{audio_label}[a{n}]acrossfade=d={fade}{out_a}")
            video_label, audio_label, total = out_v, out_a, total + lengths[n] - fade

    branded = video.with_name(video.stem + ".branded.mp4")
    _run([
        "ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(graph),
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-preset", "fast",
        # Windows' own player only opens plain 4:2:0 High-profile H.264 with a normal time scale.
        "-pix_fmt", "yuv420p", "-profile:v", "high", "-level:v", "4.1", "-r", str(body["fps"]),
        "-video_track_timescale", "30000",
        "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(branded),
    ])
    branded.replace(video)

    source = ((edit_decisions or {}).get("subtitles") or {}).get("source")
    sidecar = None
    if source and Path(source).suffix.lower() == ".srt" and Path(source).is_file():
        sidecar = video.with_suffix(".srt")
        start = intro - fade if intro else 0.0
        sidecar.write_text(shift_srt(Path(source).read_text(encoding="utf-8"), start), encoding="utf-8")
    return {
        "profile": brand["profile_path"],
        "identity": "logo" if brand["logo_path"] else "temporary text identity (logo file missing)",
        "intro_seconds": intro,
        "outro_seconds": outro,
        "watermark": bool(mark.get("enabled")),
        "watermark_position": str(mark.get("position", "top-right")),
        "subtitle_sidecar": str(sidecar) if sidecar else None,
    }
