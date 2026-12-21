"""Funny hook told beat by beat, the trap line, the quick quiz, and a scene that moves on every sentence."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.video.bht_lesson import build_render_inputs
from tools.video.bht_script import parse_script

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "examples" / "hook-hai-nhip-nhanh.txt"

SCRIPT = """# Deadlock
Môn: Hệ điều hành

## Hook
Hook: ÊÊÊ! KHOAN LƯỚT!
- Xe 1: Lùi đi chứ
- Xe 2: Ông lùi trước đi
Dấu: KẸT!
Ê khoan lướt! Xe một bảo xe hai lùi. Xe hai cũng bảo xe một lùi. Thế là kẹt.

## Bốn điều kiện
Deadlock cần đủ bốn điều kiện. Một là loại trừ tương hỗ. Hai là giữ và chờ.
- Loại trừ tương hỗ
- Giữ và chờ
Bẫy: Chỉ cần một điều kiện là kẹt => Phải đủ cả bốn

## Chốt
Phá một điều kiện là hết kẹt. Đố nhanh nè, phá điều kiện nào dễ nhất?
- Phá một điều kiện là tránh được
Đố nhanh: Phá điều kiện nào là dễ nhất?
"""


def _cuts(text: str) -> list[dict]:
    lesson, _ = parse_script(text)
    lesson["voice_mode"] = "silent"
    payload = build_render_inputs(lesson, ROOT, ROOT / "out.mp4", render_runtime="remotion")
    return payload["edit_decisions"]["cuts"]


def test_hook_with_lines_and_stamp_becomes_the_meme_scene():
    lesson, _ = parse_script(SCRIPT)
    cue = lesson["sections"][0]["visual_cues"][0]
    assert cue["hook"] == "ÊÊÊ! KHOAN LƯỚT!" and cue["stamp"] == "KẸT!"
    assert cue["items"] == ["Xe 1: Lùi đi chứ", "Xe 2: Ông lùi trước đi"]
    cut = _cuts(SCRIPT)[0]
    assert cut["bhtKind"] == "meme" and cut["stamp"] == "KẸT!"
    assert len(cut["beats"]) == 4 and cut["beats"][0] == 0


def test_trap_line_goes_on_the_card():
    lesson, _ = parse_script(SCRIPT)
    assert lesson["sections"][1]["visual_cues"][0]["trap"] == {"wrong": "Chỉ cần một điều kiện là kẹt", "right": "Phải đủ cả bốn"}
    cut = _cuts(SCRIPT)[1]
    assert cut["trap"]["right"] == "Phải đủ cả bốn"


def test_trap_without_answer_is_allowed_and_two_traps_are_not():
    lesson, _ = parse_script(SCRIPT.replace(" => Phải đủ cả bốn", ""))
    assert lesson["sections"][1]["visual_cues"][0]["trap"] == {"wrong": "Chỉ cần một điều kiện là kẹt"}
    with pytest.raises(ValueError, match="hai dòng Bẫy"):
        parse_script(SCRIPT.replace("Bẫy:", "Bẫy: nhầm\nBẫy:"))


def test_quiz_takes_only_the_last_sentence():
    cuts = _cuts(SCRIPT)
    recap, quiz = cuts[-2], cuts[-1]
    assert recap["bhtKind"] == "recap" and quiz["bhtKind"] == "quiz"
    assert quiz["text"] == "Phá điều kiện nào là dễ nhất?"
    assert len(quiz["beats"]) == 1 and len(recap["beats"]) == 1


def test_progress_counts_parts_after_the_hook():
    cuts = _cuts(SCRIPT)
    assert "progress" not in cuts[0]
    assert [c["progress"] for c in cuts[1:]] == [[1, 2], [2, 2], [2, 2]]


def test_stamp_needs_a_hook_in_the_first_part():
    with pytest.raises(ValueError, match="Hook"):
        parse_script(SCRIPT.replace("Hook: ÊÊÊ! KHOAN LƯỚT!\n", ""))
    with pytest.raises(ValueError, match="phần đầu"):
        parse_script(SCRIPT + "Dấu: LẠC!\n")


def test_hook_without_lines_keeps_the_big_question_card():
    text = SCRIPT.replace("- Xe 1: Lùi đi chứ\n- Xe 2: Ông lùi trước đi\nDấu: KẸT!\n", "")
    assert _cuts(text)[0]["bhtKind"] == "hero"


def test_sample_script_and_app_button():
    text = SAMPLE.read_text(encoding="utf-8")
    cuts = _cuts(text)
    kinds = [c.get("bhtKind") or c["type"] for c in cuts]
    assert kinds[0] == "meme" and kinds[-1] == "quiz"
    assert any(c.get("trap") for c in cuts)
    hub = (ROOT / "medialab" / "hub.html").read_text(encoding="utf-8")
    assert "Mẫu hook hài, nhịp nhanh" in hub and json.dumps(text, ensure_ascii=False) in hub


def test_lesson_video_skips_the_logo_intro_but_keeps_the_outro():
    from lib.branding import load_brand

    lesson, _ = parse_script(SCRIPT)
    lesson["voice_mode"] = "silent"
    decisions = build_render_inputs(lesson, ROOT, ROOT / "out.mp4", render_runtime="remotion")["edit_decisions"]
    assert decisions["metadata"]["brand_intro"] is False
    brand = load_brand(decisions)
    assert not brand["intro"]["enabled"] and brand["outro"]["enabled"]
