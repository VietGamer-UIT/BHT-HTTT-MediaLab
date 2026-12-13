"""Local Vietnamese narration, one sentence at a time, so subtitles and scenes follow the real voice.

Engines (all offline once the model is on disk, no API key):
- ``vieneu``: VieNeu-TTS v3 Turbo (Apache-2.0), 48 kHz, male and female presets, reads English
  terms inside Vietnamese sentences. Default voice: "Hải Đăng" (male, northern, natural).
- ``piper``: Piper with a ``vi_VN-*`` ONNX voice, kept as a lighter option.

Each spoken line is cached by its text, engine and voice, so a re-render after a visual tweak
does not synthesize the narration again.
"""
from __future__ import annotations

import hashlib
import re
import subprocess
import wave
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
BRAND_DIR = ROOT / "assets" / "branding" / "ban-hoc-tap-httt"
SAMPLE_RATE = 48_000
SENTENCE_GAP = 0.28
SECTION_GAP = 0.55

_VIENEU = None


def brand_narration() -> dict[str, Any]:
    path = BRAND_DIR / "brand.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else {}
    return dict((data or {}).get("narration") or {})


def _pronunciation() -> list[tuple[re.Pattern[str], str]]:
    path = BRAND_DIR / "pronunciation.yaml"
    if not path.is_file():
        return []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    rules = []
    for item in data.get("rules", []):
        written, spoken = str(item["written"]), str(item["spoken"])
        boundary = r"\b" if written[:1].isalnum() else ""
        tail = r"\b" if written[-1:].isalnum() else ""
        rules.append((re.compile(boundary + re.escape(written) + tail), spoken))
    return rules


def spoken_form(text: str) -> str:
    """What the voice reads: the written line with symbols and acronyms spelled out."""
    out = text
    for pattern, spoken in _pronunciation():
        out = pattern.sub(spoken, out)
    return re.sub(r"\s+", " ", out).strip()


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?…])\s+|\n+", text.strip())
    return [part.strip() for part in parts if part.strip()]


def _to_pcm(source: Path, target: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(source), "-ac", "1", "-ar", str(SAMPLE_RATE),
         "-sample_fmt", "s16", str(target)],
        check=True, capture_output=True,
    )


def _vieneu():
    global _VIENEU
    if _VIENEU is None:
        try:
            from vieneu import Vieneu
        except ImportError as exc:
            raise RuntimeError(
                "Chưa cài giọng đọc VieNeu-TTS. Chạy lại MediaLab.cmd (hoặc setup.cmd) để cài, "
                "rồi dựng lại video."
            ) from exc
        # ONNX on CPU needs no PyTorch; GPU builds of torch stay optional.
        _VIENEU = Vieneu(backend="onnx", device="cpu")
    return _VIENEU


def _synth_one(text: str, engine: str, voice: str, target: Path, piper_options: dict[str, Any]) -> None:
    raw = target.with_suffix(".raw.wav")
    if engine == "vieneu":
        tts = _vieneu()
        name = tts.resolve_voice_name(voice) if hasattr(tts, "resolve_voice_name") else voice
        if name is None:
            raise ValueError(f"VieNeu-TTS không có giọng {voice!r}. Xem danh sách bằng: python -m tools.video.bht_voice --list")
        tts.save(tts.infer(text, voice=name), str(raw))
    elif engine == "piper":
        if not Path(voice).name.casefold().startswith("vi_vn-"):
            raise ValueError("Piper chỉ nhận giọng tiếng Việt vi_VN-*.")
        from tools.audio.piper_tts import PiperTTS
        result = PiperTTS().execute({"text": text, "model": voice, "output_path": str(raw), **piper_options})
        if not result.success:
            raise RuntimeError(result.error or "Piper không tạo được giọng đọc.")
    else:
        raise ValueError(f"Engine giọng đọc không hỗ trợ: {engine}")
    _to_pcm(raw, target)
    raw.unlink(missing_ok=True)


def _wav_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / float(handle.getframerate())


def synthesize_sections(
    sections: list[list[str]],
    out_dir: Path,
    *,
    engine: str,
    voice: str,
    piper_options: dict[str, Any] | None = None,
) -> tuple[Path, list[list[tuple[float, float]]]]:
    """Speak every line and join them into one WAV.

    Returns the WAV path and, per section, the (start, end) seconds of each line in that file.
    """
    cache = out_dir / "voice-cache"
    cache.mkdir(parents=True, exist_ok=True)
    silence = lambda seconds: b"\x00\x00" * round(seconds * SAMPLE_RATE)  # noqa: E731
    chunks: list[bytes] = []
    timeline: list[list[tuple[float, float]]] = []
    cursor = 0.0
    for section_index, lines in enumerate(sections):
        spans = []
        for line_index, line in enumerate(lines):
            spoken = spoken_form(line)
            key = hashlib.sha256(f"{engine}|{voice}|{spoken}".encode("utf-8")).hexdigest()[:20]
            clip = cache / f"{key}.wav"
            if not clip.is_file():
                partial = cache / f"partial-{key}.wav"
                _synth_one(spoken, engine, voice, partial, piper_options or {})
                partial.replace(clip)
            with wave.open(str(clip), "rb") as handle:
                frames = handle.readframes(handle.getnframes())
            seconds = len(frames) / 2 / SAMPLE_RATE
            spans.append((cursor, cursor + seconds))
            chunks.append(frames)
            cursor += seconds
            gap = SENTENCE_GAP if line_index < len(lines) - 1 else (SECTION_GAP if section_index < len(sections) - 1 else 0.4)
            chunks.append(silence(gap))
            cursor += gap
        timeline.append(spans)
    output = out_dir / "narration-vi.wav"
    with wave.open(str(output), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(b"".join(chunks))
    return output, timeline


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Giọng đọc tiếng Việt chạy local cho MediaLab.")
    parser.add_argument("--list", action="store_true", help="Liệt kê giọng VieNeu-TTS có sẵn")
    parser.add_argument("--warmup", action="store_true", help="Tải model lần đầu bằng một câu ngắn")
    parser.add_argument("--say", help="Đọc thử một câu ra file thu-giong.wav")
    args = parser.parse_args()
    settings = brand_narration()
    if args.list:
        tts = _vieneu()
        for label, name in tts.list_preset_voices():
            info = tts._preset_voices.get(name, {})  # noqa: SLF001 - metadata only
            print(f"{name:16} {info.get('gender', ''):7} {info.get('description', '')}  {label if label != name else ''}")
        return 0
    if args.warmup or args.say:
        text = args.say or "Xin chào, đây là giọng đọc của Ban Học tập."
        target = Path("thu-giong.wav") if args.say else Path.home() / ".openmontage" / "vieneu-warmup.wav"
        target.parent.mkdir(parents=True, exist_ok=True)
        _synth_one(spoken_form(text), settings.get("provider", "vieneu"), settings.get("voice", "Hải Đăng"), target, {})
        print(f"OK: {target} ({_wav_seconds(target):.1f}s)")
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
