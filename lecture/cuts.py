"""Propose cuts: dead air, waiting and technical trouble. Never content."""

from __future__ import annotations

import re
import subprocess
import unicodedata
from typing import Any

import numpy as np

from lecture.analyze import loudness, quiet_level, sentences, speech_wav
from lecture.join import spare
from lecture.project import Project

MIN_SILENCE = 2.5   # shorter pauses are part of teaching
KEEP_EDGE = 0.4     # breath left on each side of a removed silence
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
    starts = np.array([w["s"] for w in words])
    duration = len(level) * WINDOW

    def add(
        start: float,
        end: float,
        kind: str,
        reason: str,
        enabled: bool,
        text: str = "",
        *,
        confidence: float = 0.5,
        source_evidence: dict[str, Any] | None = None,
        proposal_action: str | None = None,
    ) -> None:
        if end - start >= 1 / 3:
            confidence = min(1.0, max(0.0, float(confidence)))
            cuts.append({
                "start": round(max(0, start), 2),
                "end": round(end, 2),
                "kind": kind,
                "reason": reason,
                "enabled": enabled,
                "text": text,
                "action": "cut",
                "proposal_action": proposal_action or ("cut_candidate" if enabled else "review"),
                "confidence": round(confidence, 3),
                "source_evidence": source_evidence or {
                    "source": "deterministic_edit_heuristic",
                    "window": [round(max(0, start), 2), round(end, 2)],
                    "kind": kind,
                },
                "review_status": "pending",
            })

    for a, b in quiet_runs(level, GENTLE_SILENCE if gentle else MIN_SILENCE):
        # A word recognised inside the stretch means quiet speech: leave it alone.
        # Word times next to a long pause can be off by most of a second.
        if np.any((starts > a + 1) & (starts < b - 1)):
            continue
        start = a + edge if a > 0 else 0.0
        end = b - edge if b < duration - WINDOW else duration
        samples = changed[int(a / step) + 1: int(b / step)]
        active = [v for v in samples if v > 0.015]
        active_ratio = len(active) / max(1.0, (b - a) / step)
        evidence = {
            "source": "audio_and_screen_activity",
            "audio_state": "silence",
            "window": [round(a, 2), round(b, 2)],
            "screen_activity_ratio": round(active_ratio, 4),
            "screen_activity_samples": len(active),
            "screen_sample_count": len(samples),
            "motion_threshold": 0.015,
            "motion_preserved_by_pipeline": bool(preserve_motion and active_ratio >= 0.08),
        }
        if preserve_motion and b - a > 3 and active_ratio >= 0.08:
            add(
                start, end, "silence",
                "Slide/animation vẫn thay đổi trong lúc im lặng: giữ nguyên chuyển động",
                True, confidence=0.97, source_evidence=evidence,
                proposal_action="preserve_animation",
            )
            cuts[-1]["action"] = "keep"
        elif b - a > 8 and len(active) >= max(2, 0.15 * (b - a) / step):
            add(
                start, end, "silence",
                "Im lặng nhưng hình đang thay đổi: tua nhanh",
                True, confidence=0.84, source_evidence=evidence,
                proposal_action="shorten",
            )
            cuts[-1]["action"] = "fast"
        elif b - a >= 60:
            add(
                start, end, "waiting", "Im lặng dài: chờ hoặc giải lao", True,
                confidence=0.90, source_evidence=evidence, proposal_action="cut_candidate",
            )
        else:
            add(
                start, end, "silence", "Khoảng lặng", True,
                confidence=0.82, source_evidence=evidence, proposal_action="cut_candidate",
            )

    lines = sentences(words)
    for line in lines:
        text = plain(line["text"])
        short = line["end"] - line["start"] <= 8 and len(text.split()) <= 16
        for found, kind, reason in (
            (TECHNICAL.search(text), "technical", "Câu về lỗi kỹ thuật"),
            (WAITING.search(line["text"]) or BREAK.search(text), "waiting", "Câu về chờ, giải lao"),
        ):
            if found:
                note = reason if short else reason + ", nhưng câu dài: nghe lại trước khi cắt"
                add(
                    line["start"] - 0.05, line["end"] + 0.1, kind, note,
                    short and not gentle, line["text"],
                    confidence=0.78 if short else 0.46,
                    source_evidence={
                        "source": "asr_transcript",
                        "window": [round(line["start"], 2), round(line["end"], 2)],
                        "transcript_words": len(line.get("words", [])),
                        "matched_rule": "technical" if kind == "technical" else "waiting_or_break",
                    },
                    proposal_action="cut_candidate" if short and not gentle else "review",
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
                confidence=0.42,
                source_evidence={"source": "asr_between_silence_windows", "window": [before["end"], after["start"]],
                                 "adjacent_silence_windows": [[before["start"], before["end"]], [after["start"], after["end"]]]},
                proposal_action="review",
            )

    opening = next((line for line in lines if line["start"] < 1200 and BEGIN.search(plain(line["text"]))), None)
    if opening and opening["start"] > 30:
        add(0, opening["start"] - 0.2, "waiting", "Phần trước câu vào bài: bật nếu chỉ là chờ", False,
            confidence=0.54,
            source_evidence={"source": "asr_opening_detection", "first_intro_sentence_start": round(opening["start"], 2),
                             "window": [0.0, round(opening["start"] - 0.2, 2)]},
            proposal_action="review")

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
                False, line["text"], confidence=0.38,
                source_evidence={
                    "source": "asr_exact_sentence_repeat",
                    "previous_sentence_start": round(previous["start"], 2),
                    "current_sentence": [round(line["start"], 2), round(line["end"], 2)],
                },
                proposal_action="review",
            )
        else:
            seen[normal] = line

    # A repeated social CTA inside a multi-clip compilation is reviewable, never auto-cut.
    cta_lines = [line for line in lines if CTA.search(plain(line["text"]))]
    if len(cta_lines) > 1:
        for line in cta_lines[:-1]:
            add(line["start"] - 0.15, line["end"] + 0.15, "cta",
                "CTA/follow xuất hiện trước phần kết; kiểm tra xem có bị lặp giữa các clip không",
                False, line["text"], confidence=0.36,
                source_evidence={"source": "asr_cta_pattern", "window": [round(line["start"], 2), round(line["end"], 2)],
                                 "cta_occurrences": len(cta_lines)},
                proposal_action="review")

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
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", f"{moment:.2f}", "-i", str(project.source), "-frames:v", "1", "-vf",
             "crop=iw*0.86:ih*0.84:0:ih*0.1,scale=960:540,format=gray", "-f", "rawvideo", "-"],
            capture_output=True, stdin=subprocess.DEVNULL,
        ).stdout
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
            motion_pixels = ink(project, cut["start"], cut["end"] - 0.2)
            if motion_pixels >= WRITING_PIXELS:
                cut.update(action="fast", reason="Im lặng nhưng đang viết: tua nhanh",
                           proposal_action="shorten", confidence=0.91,
                           source_evidence={**cut.get("source_evidence", {}),
                                            "visual_motion_pixels": motion_pixels,
                                            "visual_motion_threshold": WRITING_PIXELS,
                                            "writing_motion_preserved": True})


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
