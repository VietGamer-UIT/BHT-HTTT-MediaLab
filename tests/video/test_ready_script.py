import json
from pathlib import Path

import pytest

from tools.video.bht_script import looks_like_script, ready_lesson

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = (ROOT / "examples" / "kich-ban-mau.txt").read_text(encoding="utf-8")


def test_the_sample_script_becomes_a_lesson_without_ai(tmp_path):
    lesson = ready_lesson(SAMPLE, [], tmp_path, output_profile="vertical_9_16", voice_mode="local_tts")
    assert lesson["title"] == "Deadlock là gì?" and lesson["kicker"] == "Hệ điều hành"
    assert [s["visual_cues"][0]["type"] for s in lesson["sections"]] == ["title", "flow", "flow", "recap"]
    assert lesson["sections"][2]["visual_cues"][0]["items"][3] == "Circular wait"


def test_a_question_is_not_a_script(tmp_path):
    assert not looks_like_script("deadlock là gì")
    assert ready_lesson("deadlock là gì", [], tmp_path, output_profile="vertical_9_16", voice_mode="local_tts") is None


def test_script_file_with_a_picture(tmp_path):
    pic = tmp_path / "in" / "So-do.png"
    pic.parent.mkdir()
    pic.write_bytes(b"\x89PNG\r\n\x1a\n")
    script = tmp_path / "in" / "bai.txt"
    script.write_text("# Bài thử\n\n## Hình\nĐây là sơ đồ.\nHình: so-do.png\n", encoding="utf-8")
    out = tmp_path / "out"
    lesson = ready_lesson("", [str(script), str(pic)], out, output_profile="landscape_16_9", voice_mode="silent")
    assert lesson["sections"][0]["visual_cues"][0] == {"type": "diagram", "description": "Hình", "source_id": "So-do.png"}
    assert (out / "So-do.png").is_file() and lesson["output_profile"] == "landscape_16_9"


def test_missing_picture_is_a_clear_error(tmp_path):
    with pytest.raises(ValueError, match="chưa đính kèm"):
        ready_lesson("# Bài thử\n## Hình\nXem nè.\nHình: a.png", [], tmp_path,
                     output_profile="vertical_9_16", voice_mode="local_tts")


def test_lesson_json_is_used_as_is(tmp_path):
    src = ROOT / "examples" / "lessons" / "network-delay-routers.lesson.json"
    data = json.loads(src.read_text(encoding="utf-8"))
    if data.get("assets"):
        pytest.skip("example lesson needs pictures")
    lesson = ready_lesson("", [str(src)], tmp_path, output_profile="vertical_9_16", voice_mode="local_tts")
    assert lesson["title"] == data["title"]
