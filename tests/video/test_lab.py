"""Code cards, byte cells, the result number, quiz answers, the next-episode card and the episode label."""
from __future__ import annotations

from pathlib import Path

import pytest

from tools.video.bht_lesson import build_render_inputs
from tools.video.bht_script import parse_script

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "examples" / "struct-x-quang-ram.txt"

SCRIPT = """# Struct B
Môn: Nhập môn lập trình
Tập: Tập 1/2 · X-quang RAM

## Mở đầu
Hook: Cùng 3 biến, khác số byte?
```cpp A.cpp ✓
struct A {
  double a;
};
```
```cpp B.cpp ✗
struct B {
  int a;
};
```
Nhìn hai struct này. A nhỏ hơn. B to hơn.

## Soi B
```cpp B.cpp
struct B {
> int a;
>   double b;
};
```
Ô nhớ: int a 4 | đệm 4 | double b 8
Số: sizeof(B) = 16 byte ✗
Soi từng dòng. int a đứng đầu. Máy chèn đệm. double b nằm sau. Cộng lại mười sáu.

## Chốt
Tóm lại. Biến đứng đúng chỗ. Đố nhanh nè. Tập sau gặp lại.
- Đứng đúng chỗ
Đố nhanh: Mấy byte? | A. 7B | B. 8B | C. 12B
Tập sau: Thực chiến | Lỗi hay quên
"""


def _lesson(text: str = SCRIPT):
    lesson, _ = parse_script(text)
    return lesson


def _cuts(text: str = SCRIPT) -> list[dict]:
    lesson = _lesson(text)
    lesson["voice_mode"] = "silent"
    return build_render_inputs(lesson, ROOT, ROOT / "out.mp4", render_runtime="remotion")["edit_decisions"]["cuts"]


def test_code_fence_keeps_indentation_marks_focus_and_reads_the_verdict():
    lesson = _lesson()
    opening = lesson["sections"][0]["visual_cues"][0]
    assert opening["type"] == "code" and opening["hook"] == "Cùng 3 biến, khác số byte?"
    a, b = opening["code"]
    assert (a["file"], a["lang"], a["verdict"]) == ("A.cpp", "cpp", "good") and b["verdict"] == "bad"
    assert a["lines"][1] == "  double a;"
    block = lesson["sections"][1]["visual_cues"][0]["code"][0]
    assert block["focus"] == [1, 2] and block["lines"][1] == "  int a;" and block["lines"][2] == "    double b;"
    assert lesson["episode"] == "Tập 1/2 · X-quang RAM"


def test_memory_line_marks_padding_and_result_reads_its_verdict():
    cue = _lesson()["sections"][1]["visual_cues"][0]
    assert cue["memory"]["segments"] == [{"label": "int a", "size": 4}, {"label": "đệm", "size": 4, "pad": True},
                                         {"label": "double b", "size": 8}]
    assert cue["result"] == {"text": "sizeof(B) = 16 byte", "verdict": "bad"}


def test_lab_cut_carries_code_cells_result_and_the_opening_episode():
    cuts = _cuts()
    lab = cuts[0]
    assert lab["bhtKind"] == "lab" and lab["hook"] is True and lab["title"] == "Cùng 3 biến, khác số byte?"
    assert lab["episode"] == "Tập 1/2 · X-quang RAM" and len(lab["code"]) == 2
    soi = cuts[1]
    assert soi["bhtKind"] == "lab" and soi["memory"]["segments"][1]["pad"] and soi["result"]["verdict"] == "bad"
    assert soi["code"][0]["lines"][1] == "  int a;", "code must not go through the math pretty-printer"


def test_last_part_gives_quiz_and_teaser_one_closing_sentence_each():
    cuts = _cuts()
    recap, quiz, teaser = cuts[-3:]
    assert recap["bhtKind"] == "recap" and recap["snap"] is True and recap["mascotThen"] == "snap"
    assert quiz["bhtKind"] == "quiz" and quiz["options"] == ["A. 7B", "B. 8B", "C. 12B"]
    assert teaser["bhtKind"] == "teaser" and teaser["title"] == "Thực chiến" and teaser["items"] == ["Lỗi hay quên"]
    assert len(quiz["beats"]) == 1 and len(teaser["beats"]) == 1 and len(recap["beats"]) == 2


@pytest.mark.parametrize("bad, message", [
    ("## A\nNói.\n```cpp x.cpp\nint a;\n", "chưa đóng"),
    ("## A\nNói.\n```cpp x.cpp\n```\n", "trống"),
    ("## A\nNói.\nÔ nhớ: int a bốn\n", "Ô nhớ"),
    ("## A\nNói.\nÔ nhớ: a 40 | b 40\n", "64"),
    ("## A\nNói.\nĐố nhanh: Hỏi gì? | a | b | c | d | e\n", "4 đáp án"),
    ("## A\nNói.\n```c\n" + "int a;\n" * 11 + "```\n", "10 dòng"),
])
def test_wrong_lines_say_what_to_fix(bad, message):
    with pytest.raises(ValueError, match=message):
        parse_script("# Bài\n" + bad)


def test_trap_turns_the_mascot_to_the_sign():
    text = SCRIPT.replace("Số: sizeof(B) = 16 byte ✗", "Số: sizeof(B) = 16 byte ✗\nBẫy: Cứ cộng size => Nhớ đệm")
    soi = _cuts(text)[1]
    assert soi["trap"]["wrong"] == "Cứ cộng size" and soi["mascotThen"] == "trap"


def test_sample_struct_script_and_the_hub_button():
    cuts = _cuts(SAMPLE.read_text(encoding="utf-8"))
    kinds = [c.get("bhtKind") for c in cuts]
    assert kinds.count("lab") == 5 and kinds[-3:] == ["recap", "quiz", "teaser"]
    hub = (ROOT / "medialab" / "hub.html").read_text(encoding="utf-8")
    assert "Mẫu code và ô nhớ" in hub and "Ô nhớ: int a 4 | đệm 4" in hub


def test_each_card_knows_which_words_are_said_and_when():
    from tools.video.bht_lesson import spoken_key

    assert spoken_key("Đệm,") == "dem" and spoken_key("sizeof(B)") == "sizeofb" and spoken_key("16") == "16"
    soi = _cuts()[1]
    said = [w["w"] for w in soi["words"]]
    assert "int" in said and "double" in said and "dem" in said
    times = [w["t"] for w in soi["words"]]
    assert times == sorted(times) and times[0] >= 0 and times[-1] < soi["out_seconds"] - soi["in_seconds"]
