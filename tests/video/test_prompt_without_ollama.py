import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_prompt_to_lesson_keeps_going_when_ollama_is_missing(tmp_path):
    """Asking for Ollama on a machine without it must still produce a lesson (offline scaffold)."""
    result = subprocess.run(
        [sys.executable, "-m", "tools.video.bht_prompt_to_video",
         "--prompt", "Giải thích thuật toán thay trang FIFO với chuỗi 7 0 1 2 0 3, 3 khung trang.",
         "--use-ollama", "--ollama-url", "http://127.0.0.1:9",
         "--voice-mode", "silent", "--output", str(tmp_path / "out.mp4"),
         "--artifacts-dir", str(tmp_path / "art")],
        cwd=ROOT, capture_output=True, text=True, timeout=300,
    )
    assert "Ollama không dùng được" in result.stderr
    lesson = json.loads((tmp_path / "art" / "lesson.json").read_text(encoding="utf-8"))
    assert lesson["sections"]


def test_loose_llm_json_is_tidied_instead_of_failing():
    from tools.video.bht_intake import _tidy_llm_lesson

    lesson = _tidy_llm_lesson({
        "title": "Deadlock", "facts": ["Deadlock cần đủ bốn điều kiện", {"claim": ""}],
        "sections": ["rác", {"label": "Mở bài", "narration": "Deadlock là gì?", "visual_cues": ["title", "hình vui"]}],
    })
    assert lesson["facts"] == [{"claim": "Deadlock cần đủ bốn điều kiện", "id": "fact-1", "source_ids": []}]
    [section] = lesson["sections"]
    assert [c["type"] for c in section["visual_cues"]] == ["title", "title"]
    assert section["id"] == "s2" and section["fact_refs"] == []


def test_schema_breaks_from_a_model_are_dropped_not_fatal():
    import json
    from pathlib import Path

    from tools.video.bht_intake import SCHEMA, _fit_schema, _tidy_llm_lesson

    root = Path(__file__).resolve().parents[2]
    lesson = json.loads((root / "examples" / "lessons" / "network-delay-routers.lesson.json").read_text("utf-8"))
    lesson["glossary"] = {"deadlock": "các tiến trình chờ nhau mãi"}
    lesson["mood"] = "vui"
    lesson["sections"][0]["visual_cues"][0]["colour"] = "đỏ"
    lesson["sections"].append({"id": "x", "label": "Hỏng", "narration": 5, "visual_cues": []})
    fixed = _fit_schema(_tidy_llm_lesson(lesson), json.loads(SCHEMA.read_text("utf-8")))
    assert fixed["glossary"][0]["term"] == "deadlock" and "mood" not in fixed
    assert all(s["id"] != "x" for s in fixed["sections"])


def test_captions_do_not_split_a_two_syllable_word():
    from tools.video.bht_lesson import caption_pages

    sentence = ("Một nguyên nhân có thể liên quan đến Thrashing – hiện tượng hệ điều hành "
                "liên tục chuyển các trang nhớ giữa RAM và bộ nhớ phụ.")
    pages = [" ".join(page) for page in caption_pages(sentence, 11)]
    assert not any(page.startswith("tượng") for page in pages)
    assert " ".join(pages) == sentence


def test_references_to_missing_facts_are_dropped():
    from tools.video.bht_intake import _drop_dangling_refs

    lesson = {"facts": [{"id": "fact-1"}], "sources": [{"id": "src-1"}], "sections": [
        {"id": "hook", "fact_refs": ["fact_1", "fact-1"], "source_refs": ["src-9"],
         "visual_cues": [{"type": "title", "description": "x", "fact_refs": ["fact_2"]}]}]}
    section = _drop_dangling_refs(lesson)["sections"][0]
    assert section["fact_refs"] == ["fact-1"] and section["source_refs"] == []
    assert section["visual_cues"][0]["fact_refs"] == []


def test_thin_sections_get_a_longer_script(monkeypatch):
    from tools.video import bht_intake

    long_text = " ".join(["Deadlock xảy ra khi hai tiến trình chờ nhau mãi."] * 8)
    monkeypatch.setattr(bht_intake, "_ollama_text", lambda *a, **k: long_text)
    lesson = {"title": "Deadlock", "sections": [
        {"id": "hook", "label": "Hook", "narration": "Máy đứng vì sao?", "visual_cues": []},
        {"id": "full", "label": "Đủ", "narration": " ".join(["chữ"] * 60), "visual_cues": []}]}
    out = bht_intake._thicken_narration(lesson, "deadlock là gì", "http://127.0.0.1:11434", "qwen3:4b")
    assert out["sections"][0]["narration"] == long_text
    assert out["sections"][1]["narration"] == " ".join(["chữ"] * 60)


def test_a_bare_question_gets_the_five_bht_parts(monkeypatch):
    from tools.video import bht_intake

    reply = ("TIÊU ĐỀ: Deadlock là gì?\nLỜI:\n" + " ".join(["Hai tiến trình giữ tài nguyên và chờ nhau mãi."] * 6)
             + "\nÝ:\n- Giữ tài nguyên\n- Chờ tài nguyên khác\n- Không ai nhường")
    monkeypatch.setattr(bht_intake, "_ollama_text", lambda *a, **k: reply)
    intake = bht_intake.collect_intake("deadlock là gì", [])
    lesson = bht_intake.draft_lesson_guided(intake)
    assert [s["id"] for s in lesson["sections"]] == ["hook", "khai-niem", "vi-du", "luu-y", "chot"]
    assert lesson["title"] == "Deadlock là gì?"
    assert lesson["sections"][1]["visual_cues"][0]["items"] == ["Giữ tài nguyên", "Chờ tài nguyên khác", "Không ai nhường"]
    assert "items" not in lesson["sections"][0]["visual_cues"][0]
    assert lesson["target_duration_seconds"] > 60
