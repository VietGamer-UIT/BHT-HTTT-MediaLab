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
