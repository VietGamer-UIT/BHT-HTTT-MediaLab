"""Offline-only forced alignment for Vietnamese BHT narration.

WhisperX and its Vietnamese alignment weights must already exist locally.
Hugging Face offline flags are set before importing model libraries.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any


def align_vietnamese_audio(audio_path: Path, text: str) -> dict[str, Any]:
    path = Path(audio_path).resolve()
    if not path.is_file():
        raise FileNotFoundError("Không tìm thấy narration audio: " + str(path))
    narration = re.sub(r"\s+", " ", str(text)).strip()
    if not narration:
        return {"status": "unavailable", "reason": "empty_script", "words": []}
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_DATASETS_OFFLINE"] = "1"
    try:
        import whisperx
    except ImportError:
        return {"status": "unavailable", "reason": "WhisperX chưa cài; không tự cài/tải model.", "words": []}
    try:
        audio = whisperx.load_audio(str(path))
        duration = len(audio) / 16000.0
        if duration <= 0:
            raise ValueError("Audio duration không hợp lệ.")
        try:
            align_model, metadata = whisperx.load_align_model(
                language_code="vi", device="cpu", model_cache_only=True
            )
        except TypeError:
            # Older WhisperX releases lack model_cache_only; offline env flags
            # above still prevent any Hugging Face download.
            align_model, metadata = whisperx.load_align_model(language_code="vi", device="cpu")
        aligned = whisperx.align(
            [{"start": 0.0, "end": duration, "text": narration}],
            align_model, metadata, audio, device="cpu", return_char_alignments=False,
        )
        raw_words = aligned.get("word_segments") or []
        words = []
        last_end = 0.0
        for item in raw_words:
            word = str(item.get("word") or "").strip()
            start = float(item.get("start", -1))
            end = float(item.get("end", -1))
            if not word or start < 0 or end <= start or start < last_end - 0.02 or end > duration + 0.1:
                continue
            words.append({
                "word": word, "startMs": round(start * 1000), "endMs": round(end * 1000),
                "pageBreakAfter": bool(re.search(r"[.!?;:]$", word)),
            })
            last_end = end
        expected = len(re.findall(r"\S+", narration))
        coverage = len(words) / max(1, expected)
        if not words or coverage < 0.6:
            return {"status": "unavailable", "reason": "Độ phủ word alignment thấp; kiểm tra audio/script.",
                    "words": [], "aligned_word_count": len(words), "expected_word_count": expected}
        return {"status": "aligned", "provider": "whisperx-local-offline", "language": "vi",
                "words": words, "aligned_word_count": len(words), "expected_word_count": expected,
                "audio_duration_seconds": round(duration, 3)}
    except Exception as exc:
        return {"status": "unavailable", "reason": type(exc).__name__ + ": " + str(exc),
                "words": []}


def write_aligned_srt(words: list[dict[str, Any]], output: Path, *, words_per_cue: int = 8) -> None:
    if not words:
        raise ValueError("Không có word timestamps để tạo SRT.")
    if words_per_cue < 1 or words_per_cue > 20:
        raise ValueError("words_per_cue phải nằm trong khoảng 1..20.")

    def stamp(value: int) -> str:
        total = max(0, int(value))
        hours, rem = divmod(total, 3_600_000)
        minutes, rem = divmod(rem, 60_000)
        seconds, millis = divmod(rem, 1000)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"

    groups: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for word in words:
        start, end = int(word["startMs"]), int(word["endMs"])
        if start < 0 or end <= start:
            raise ValueError("Word timestamps không hợp lệ.")
        current.append(word)
        if len(current) >= words_per_cue or word.get("pageBreakAfter"):
            groups.append(current)
            current = []
    if current:
        groups.append(current)
    blocks = []
    for index, group in enumerate(groups, 1):
        text = " ".join(str(word["word"]).strip() for word in group).strip()
        start = min(int(word["startMs"]) for word in group)
        end = max(int(word["endMs"]) for word in group)
        if text and end > start:
            blocks.append(f"{index}\n{stamp(start)} --> {stamp(end)}\n{text}")
    if not blocks:
        raise ValueError("Không tạo được cue SRT hợp lệ.")
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
