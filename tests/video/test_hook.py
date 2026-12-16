"""The opening hook: one short question in big type, the video's name small under it."""

from __future__ import annotations

from pathlib import Path

import pytest

from tools.video.bht_lesson import _cue_cut
from tools.video.bht_script import parse_script

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = """# Tích phân kép là thể tích
Môn: Một công thức mỗi ngày
## Hook
Hook: Tích phân kép thật ra chỉ là đổ nước vào khuôn?
Nghe thì sợ, nhưng nó giống đổ nước vào khuôn.
## Công thức
Thể tích dưới mặt cong.
"""


def test_hook_line_goes_on_the_opening_card_and_is_not_spoken():
    lesson, _ = parse_script(SCRIPT)
    first = lesson["sections"][0]
    assert first["visual_cues"][0]["hook"] == "Tích phân kép thật ra chỉ là đổ nước vào khuôn?"
    assert "Hook" not in first["narration"]
    cut = _cue_cut(first["visual_cues"][0], first, 0, 4, {}, {}, {}, {})
    assert cut["bhtKind"] == "hero" and cut["hook"] is True
    assert cut["title"] == "Tích phân kép thật ra chỉ là đổ nước vào khuôn?"
    assert cut["subtitle"] == "Tích phân kép là thể tích"


def test_hook_alone_is_also_spoken():
    lesson, _ = parse_script(SCRIPT.replace("Nghe thì sợ, nhưng nó giống đổ nước vào khuôn.\n", ""))
    assert lesson["sections"][0]["narration"] == "Tích phân kép thật ra chỉ là đổ nước vào khuôn?"


def test_hook_outside_the_first_part_is_refused():
    with pytest.raises(ValueError, match="phần đầu"):
        parse_script(SCRIPT + "Hook: lạc chỗ rồi\n")


def test_script_without_hook_keeps_the_title_card():
    lesson, _ = parse_script(SCRIPT.replace("Hook: Tích phân kép thật ra chỉ là đổ nước vào khuôn?\n", ""))
    assert "hook" not in lesson["sections"][0]["visual_cues"][0]


def test_daily_formula_sample_reads_and_draws():
    text = (ROOT / "examples" / "mot-cong-thuc-moi-ngay.txt").read_text(encoding="utf-8")
    lesson, _ = parse_script(text)
    cues = [s["visual_cues"][0] for s in lesson["sections"]]
    assert cues[0]["hook"]
    assert [bool(c.get("plot")) for c in cues] == [False, True, True, False]
    hub = (ROOT / "medialab" / "hub.html").read_text(encoding="utf-8")
    assert "gtpl2" in hub and "Tích phân kép thật ra chỉ là đổ nước vào khuôn?" in hub


def test_model_hook_and_graph_lines(monkeypatch):
    from tools.video import bht_intake

    speech = " ".join(["Đạo hàm là độ dốc của tiếp tuyến tại một điểm."] * 6)

    def reply(_url, _model, prompt):
        if "HOOK:" in prompt:
            return "TIÊU ĐỀ: Đạo hàm là gì?\nHOOK: Vì sao xe chạy nhanh lại là đạo hàm?\nLỜI:\n" + speech
        if "ĐỒ THỊ:" in prompt:
            return "LỜI:\n" + speech + "\nÝ:\n- Độ dốc\n- Tiếp tuyến\nĐỒ THỊ: y = x^2; y = 2x - 1, x từ -1 đến 3"
        return "LỜI:\n" + speech + "\nÝ:\n- Một\n- Hai"

    monkeypatch.setattr(bht_intake, "_ollama_raw", reply)
    lesson = bht_intake.draft_lesson_guided(bht_intake.collect_intake("đạo hàm là gì", []))
    cues = {s["id"]: s["visual_cues"][0] for s in lesson["sections"]}
    assert cues["hook"]["hook"] == "Vì sao xe chạy nhanh lại là đạo hàm?"
    assert cues["khai-niem"]["plot"] == "y = x^2; y = 2x - 1, x từ -1 đến 3"
    assert all("HOOK" not in s["narration"] and "ĐỒ THỊ" not in s["narration"] for s in lesson["sections"])


def test_a_wrong_graph_from_the_model_is_dropped(monkeypatch):
    from tools.video import bht_intake

    speech = " ".join(["Đạo hàm là độ dốc của tiếp tuyến tại một điểm."] * 6)
    monkeypatch.setattr(bht_intake, "_ollama_raw",
                        lambda *a: "LỜI:\n" + speech + "\nÝ:\n- Một\n- Hai\nĐỒ THỊ: vẽ cái parabol đẹp đẹp")
    lesson = bht_intake.draft_lesson_guided(bht_intake.collect_intake("đạo hàm là gì", []))
    assert all("plot" not in s["visual_cues"][0] for s in lesson["sections"])
