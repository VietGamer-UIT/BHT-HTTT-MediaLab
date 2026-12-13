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
