"""Propose cuts: dead air, waiting and technical trouble. Never content."""

from __future__ import annotations

import re
import subprocess
import unicodedata
from typing import Any

import numpy as np

from lecture.analyze import loudness, quiet_level, sentences, speech_wav
from lecture.editing_contracts import edit_proposal
from lecture.join import spare
from lecture.project import Project

MIN_SILENCE = 2.5   # shorter pauses are part of teaching
KEEP_EDGE = 0.6     # preserve speech boundary and breath on each side of a removed silence
WORD_BOUNDARY_GUARD = 0.4  # additional margin around transcript timestamps
WINDOW = 0.05
GENTLE_SILENCE = 4  # when the person asked to keep the natural rhythm
WRITING_PIXELS = 300

# Matched without accents, because transcription often gets Vietnamese tones wrong.
TECHNICAL = re.compile(
    r"nghe (ro|duoc|thay|em|thay co)[^.]{0,25}(khong|chua|ko)|(thay|nhin thay) (duoc )?(man hinh|slide)[^.]{0,20}(khong|chua|ko)"
    r"|mat (tieng|mang|ket noi)|bi (lag|giat|vang|re|tat mic)|(bat|tat|mo) (mic|micro|cam)\b|unmute|on mic"
    r"|(share|chia se) (lai )?(man hinh|slide)|rot mang|vang ra ngoai"
)
# "chờ các bạn" (wait) and "cho các bạn" (for you) look the same without accents, so
# the verb is checked on the accented text.
WAITING = re.compile(
    r"\b(đợi|chờ)( thêm)? (các bạn|mọi người|mấy bạn|mình|một chút|một xíu|xíu|chút|vài phút|một lát|\w+ phút)", re.IGNORECASE
)
CTA = re.compile(r"\b(follow|subscribe|like and share|dang ky kenh|theo doi kenh|nhan follow)\b", re.IGNORECASE)
BREAK = re.compile(
    r"\bgiai lao|lao \w+ phut|nghi (\w+ )?phut|diem danh"
)
BEGIN = re.compile(r"(chung ta|minh|ta|lop|buoi hoc|buoi hom nay)[^.]{0,25}(bat dau|vao bai)|hom nay (chung ta|minh|ta) (se )?(hoc|tim hieu|noi)")
EXPLANATION = re.compile(r"cong thuc|bieu do|do thi|phuong trinh|dinh nghia|khai niem|chung minh|giai thich|vi du|suy ra|he so|gia tri|theo cong thuc")
SECTION = re.compile(r"chuong|phan (tiep theo|nay|truoc)|muc (tiep theo|nay)|bai (tiep theo|nay)|tiep theo (la|chung ta)|tom lai|ket luan|chuyen sang")


def plain(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[,;:]", " ", text)).strip()


def quiet_runs(level: np.ndarray, minimum: float = MIN_SILENCE) -> list[tuple[float, float]]:
    """Stretches at the recording's own noise floor, ignoring very short clicks."""
    if not len(level):
        return []
    quiet = level < quiet_level(level)
    edges = np.flatnonzero(np.diff(np.concatenate([[False], quiet, [False]]).astype(int)))
    runs: list[list[int]] = []
    for a, b in edges.reshape(-1, 2):
        if runs and a - runs[-1][1] <= 3:
            runs[-1][1] = int(b)
        else:
            runs.append([int(a), int(b)])
    return [(a * WINDOW, b * WINDOW) for a, b in runs if (b - a) * WINDOW >= minimum]


def propose(
    level: np.ndarray, words: list[dict[str, Any]], changed: list[float], step: float, gentle: bool = False,
    preserve_motion: bool = False,
) -> list[dict[str, Any]]:
    """`gentle` never enables a cut that contains words."""
    cuts: list[dict[str, Any]] = []
    edge = 0.6 if gentle else KEEP_EDGE
    duration = len(level) * WINDOW

    def add(
        start: float,
        end: float,
        kind: str,
        reason: str,
        enabled: bool,
        text: str = "",
        *,
        proposal_action: str | None = None,
        confidence: float = 0.6,
        evidence: dict[str, Any] | None = None,
        timeline_action: str = "cut",
    ) -> None:
        if end - start >= 1 / 3:
            proposal_kind = proposal_action or (
                "review" if kind in {"retake", "cta"} or not enabled else "cut_candidate"
            )
            record = edit_proposal(
                max(0.0, start), end, proposal_kind, reason,
                confidence=confidence,
                evidence={
                    "rule": kind,
                    "transcript_excerpt": text[:240],
                    **(evidence or {}),
                },
                review_status="pending",
            )
            cuts.append({
                "start": record["start"], "end": record["end"], "kind": kind, "reason": reason,
                "enabled": enabled, "text": text, "action": timeline_action,
                "proposal_action": record["action"], "confidence": record["confidence"],
                "evidence": record["evidence"], "review_status": record["review_status"],
            })

    minimum_silence = GENTLE_SILENCE if gentle else MIN_SILENCE
    for silence_start, silence_end in quiet_runs(level, minimum_silence):
        # Split a detected quiet run around transcript words instead of discarding
        # the whole run when Whisper timing grazes one of its boundaries.
        protected: list[tuple[float, float]] = []
        for word in words:
            try:
                word_start, word_end = float(word.get("s", 0)), float(word.get("e", 0))
            except (TypeError, ValueError):
                continue
            if (
                not np.isfinite(word_start) or not np.isfinite(word_end)
                or word_end <= word_start
                or word_start >= silence_end or word_end <= silence_start
            ):
                continue
            protected.append((max(silence_start, word_start), min(silence_end, word_end)))

        protected.sort()
        speech_free_runs: list[tuple[float, float]] = []
        cursor = silence_start
        for word_start, word_end in protected:
            if word_start > cursor:
                speech_free_runs.append((cursor, word_start))
            cursor = max(cursor, word_end)
            if cursor >= silence_end:
                break
        if cursor < silence_end:
            speech_free_runs.append((cursor, silence_end))

        for a, b in speech_free_runs:
            if b - a < minimum_silence:
                continue
            # Keep an additional margin at both speech boundaries.
            start = max(silence_start + edge, a + WORD_BOUNDARY_GUARD) if a > silence_start else (a + edge if a > 0 else 0.0)
            end = min(silence_end - edge, b - WORD_BOUNDARY_GUARD) if b < silence_end else (b - edge if b < duration - WINDOW else duration)
            active = [v for v in changed[int(a / step) + 1: int(b / step)] if v > 0.015]
            active_ratio = len(active) / max(1.0, (b - a) / step)
            if preserve_motion and b - a >= 60:
                add(
                    start, end, "silence",
                    "Khoảng lặng slide dài: có thể là thời gian đọc, animation chờ hoặc mất kết nối; cần review. Mặc định giữ nguyên.",
                    True, proposal_action="review", confidence=0.5,
                    evidence={"audio_silence_seconds": round(b - a, 2), "visual_activity_ratio": round(active_ratio, 3),
                              "review_hint": "possible_disconnect_or_reading_pause",
                              "preservation_rule": "no_automatic_cut_in_slide_workflow"},
                    timeline_action="keep",
                )
            elif preserve_motion and active_ratio >= 0.08:
                add(
                    start, end, "silence", "Slide/animation vẫn thay đổi trong lúc im lặng: giữ nguyên chuyển động",
                    True, proposal_action="preserve_animation", confidence=0.95,
                    evidence={"audio_silence_seconds": round(b - a, 2), "visual_activity_ratio": round(active_ratio, 3)},
                    timeline_action="keep",
                )
            elif preserve_motion:
                add(
                    start, end, "silence", "Slide tĩnh vẫn cần thời gian đọc và giải thích: giữ nguyên, không cắt chỉ vì im lặng",
                    True, proposal_action="preserve_explanation", confidence=0.9,
                    evidence={"audio_silence_seconds": round(b - a, 2), "visual_activity_ratio": round(active_ratio, 3),
                              "preservation_rule": "static_slide_reading_time"},
                    timeline_action="keep",
                )
            elif b - a > 8 and len(active) >= max(2, 0.15 * (b - a) / step):
                add(
                    start, end, "silence", "Im lặng nhưng hình đang thay đổi: tua nhanh", True,
                    proposal_action="shorten", confidence=0.78,
                    evidence={"audio_silence_seconds": round(b - a, 2), "visual_activity_ratio": round(active_ratio, 3)},
                    timeline_action="fast",
                )
            elif b - a >= 120 and active_ratio < 0.015:
                add(
                    start, end, "waiting", "Footage tĩnh không lời nói kéo dài: kiểm tra xem có nội dung thừa không",
                    False, proposal_action="review", confidence=0.42,
                    evidence={"audio_silence_seconds": round(b - a, 2), "visual_activity_ratio": round(active_ratio, 3),
                              "review_hint": "potentially_irrelevant_footage"},
                )
            elif b - a >= 60:
                add(
                    start, end, "waiting", "Im lặng dài: chờ hoặc giải lao", True,
                    proposal_action="cut_candidate", confidence=0.72,
                    evidence={"audio_silence_seconds": round(b - a, 2), "visual_activity_ratio": round(active_ratio, 3)},
                )
            else:
                add(
                    start, end, "silence", "Khoảng lặng", True,
                    proposal_action="cut_candidate", confidence=0.62,
                    evidence={"audio_silence_seconds": round(b - a, 2), "visual_activity_ratio": round(active_ratio, 3)},
                )

    lines = sentences(words)
    for line in lines:
        text = plain(line["text"])
        duration = line["end"] - line["start"]
        explanation = EXPLANATION.search(text) and duration >= 2.0
        section = SECTION.search(text)
        if explanation or section:
            # A clear transition marker takes precedence over generic "ví dụ" wording.
            # This avoids misclassifying "chuyển sang phần ví dụ" as only an explanation.
            kind = "section" if section else "explanation"
            reason = (
                "Mốc chuyển phần/chủ đề: giữ ngữ cảnh chuyển tiếp"
                if section else "Câu giải thích công thức/biểu đồ/khái niệm: giữ nguyên thời gian học thuật"
            )
            add(
                line["start"] - 0.1, line["end"] + 0.1, kind, reason, True, line["text"],
                proposal_action="preserve_explanation", confidence=0.88,
                evidence={"matched_rule": "section_transition" if section else "academic_explanation",
                          "sentence_duration": round(duration, 2)},
                timeline_action="keep",
            )
        short = duration <= 8 and len(text.split()) <= 16
        for found, kind, reason in (
            (TECHNICAL.search(text), "technical", "Câu về lỗi kỹ thuật"),
            (WAITING.search(line["text"]) or BREAK.search(text), "waiting", "Câu về chờ, giải lao"),
        ):
            if found:
                note = reason if short else reason + ", nhưng câu dài: nghe lại trước khi cắt"
                add(
                    line["start"] - 0.05, line["end"] + 0.1, kind, note, short and not gentle, line["text"],
                    proposal_action="cut_candidate" if short and not gentle else "review",
                    confidence=0.78 if short and not gentle else 0.45,
                    evidence={"matched_rule": "technical" if kind == "technical" else "waiting_or_break"},
                )
                break

    # A few words alone between two long silences are usually "nghe rõ không", even
    # when the transcript garbled them. Only a suggestion: it could be an answer.
    quiet = [c for c in cuts if c["kind"] in ("silence", "waiting") and not c["text"] and c["enabled"]]
    for before, after in zip(quiet, quiet[1:]):
        gap = after["start"] - before["end"]
        if 1 < gap <= 8 and min(before["end"] - before["start"], after["end"] - after["start"]) >= 7:
            said = " ".join(line["text"] for line in lines if before["end"] - 0.5 < line["start"] < after["start"])
            if not any(c["text"] and c["start"] < after["start"] and c["end"] > before["end"] for c in cuts):
                add(
                    before["end"], after["start"], "waiting", "Vài câu lẻ giữa hai khoảng lặng dài", False, said,
                    proposal_action="review", confidence=0.4,
                    evidence={"left_silence_seconds": round(before["end"] - before["start"], 2),
                              "right_silence_seconds": round(after["end"] - after["start"], 2)},
                )

    opening = next((line for line in lines if line["start"] < 1200 and BEGIN.search(plain(line["text"]))), None)
    if opening and opening["start"] > 30:
        add(
            0, opening["start"] - 0.2, "waiting", "Phần trước câu vào bài: bật nếu chỉ là chờ", False,
            proposal_action="review", confidence=0.4,
            evidence={"opening_sentence": opening["text"][:240]},
        )

    # Repeated full sentences are only suggestions: educators may intentionally repeat a point.
    # Leave them disabled until a reviewer confirms they are retakes or duplicated sign-offs.
    seen: dict[str, dict[str, Any]] = {}
    for line in lines:
        normal = plain(line["text"])
        tokens = normal.split()
        if len(tokens) < 5 or len(line["text"]) > 220:
            continue
        previous = seen.get(normal)
        if previous and line["start"] - previous["end"] > 1.0:
            add(
                line["start"] - 0.15, line["end"] + 0.15, "retake",
                f"Câu này lặp lại gần giống tại {previous['start']:.1f}s: nghe lại trước khi cắt",
                False, line["text"], proposal_action="review", confidence=0.42,
                evidence={"previous_start": previous["start"], "match": "normalized_exact_sentence"},
            )
        else:
            seen[normal] = line

    # A repeated social CTA inside a multi-clip compilation is reviewable, never auto-cut.
    cta_lines = [line for line in lines if CTA.search(plain(line["text"]))]
    if len(cta_lines) > 1:
        for line in cta_lines[:-1]:
            add(
                line["start"] - 0.15, line["end"] + 0.15, "cta",
                "CTA/follow xuất hiện trước phần kết; kiểm tra xem có bị lặp giữa các clip không",
                False, line["text"], proposal_action="review", confidence=0.4,
                evidence={"matched_rule": "repeated_cta"},
            )

    cuts.sort(key=lambda c: c["start"])
    for i, cut in enumerate(cuts):
        cut["id"] = f"c{i + 1}"
    return cuts


def ink(project: Project, start: float, end: float) -> int:
    """Pixels that differ between two moments, on a 960-wide frame without its edges.

    Pen strokes are too thin for the whole-screen scan. The edges are left out
    because meeting apps light up the speaker's name and toolbar there.
    """
    frames = []
    for moment in (start, end):
        try:
            raw = subprocess.run(
                ["ffmpeg", "-v", "error", "-ss", f"{moment:.2f}", "-i", str(project.source), "-frames:v", "1", "-vf",
                 "crop=iw*0.86:ih*0.84:0:ih*0.1,scale=960:540,format=gray", "-f", "rawvideo", "-"],
                capture_output=True, stdin=subprocess.DEVNULL, timeout=60,
            ).stdout
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError("Slide writing inspection timed out after 60s.") from exc
        frames.append(np.frombuffer(raw, np.uint8).astype(int))
    return int((abs(frames[0] - frames[1]) > 60).sum()) if len(frames[0]) == len(frames[1]) else 0


def keep_writing(project: Project, cuts: list[dict[str, Any]]) -> None:
    """Speed up silent board-writing, but never compress a screen/slide animation."""
    if project.load("options", {}).get("type") == "slides":
        return
    for cut in cuts:
        if cut.get("action") == "keep":
            continue
        if cut["kind"] == "silence" and cut["enabled"] and cut["end"] - cut["start"] >= GENTLE_SILENCE - 1.2:
            pixels = ink(project, cut["start"], cut["end"] - 0.2)
            if pixels >= WRITING_PIXELS:
                cut.update(
                    action="fast",
                    reason="Im lặng nhưng đang viết: tua nhanh",
                    proposal_action="shorten",
                    confidence=0.82,
                    evidence={**cut.get("evidence", {}), "writing_pixels": pixels},
                    review_status="pending",
                )


def propose_cuts(project: Project) -> None:
    screen = project.load("screen")
    options = project.load("options", {})
    cuts = propose(
        loudness(speech_wav(project)), project.load("transcript")["words"], screen["changed"], screen["step"],
        gentle=options.get("pace") != "tight",
        preserve_motion=options.get("type") == "slides",
    )
    keep_writing(project, cuts)
    cuts = spare(cuts, project.load("source").get("still", []))
    project.save("cuts", {"cuts": cuts})
