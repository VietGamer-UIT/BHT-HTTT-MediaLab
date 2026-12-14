"""Đọc ảnh đề bài có công thức bằng mô hình đọc ảnh của Ollama, như máy của một bạn trong Ban.

Ảnh mẫu `tests/fixtures/cong-thuc/giai-tich-the-tich.png` là một đề Giải tích có hệ bất phương trình.
Tesseract đọc sai phần công thức, nên MediaLab dùng qwen3-vl khi máy có Ollama.
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.video.bht_intake import VISION_MODEL, _ocr_local, _read_picture  # noqa: E402

PICTURE = ROOT / "tests" / "fixtures" / "cong-thuc" / "giai-tich-the-tich.png"
EXPECT = {
    "tên bài": "bài7",
    "thể tích": "thểtích",
    "dòng 1": "x²+z²≤4",
    "dòng 2": "y≤3+x²+z²",
    "dòng 3": "y≥√x²+z²-1",
}


def normalise(text: str) -> str:
    text = text.casefold()
    for old, new in (("\\left", ""), ("\\right", ""), ("^{2}", "²"), ("^2", "²"), ("\\leqslant", "≤"), ("\\leq", "≤"), ("\\le", "≤"),
                     ("\\geqslant", "≥"), ("\\geq", "≥"), ("\\ge", "≥"), ("\\sqrt", "√"), ("\\omega", "ω"),
                     ("−", "-"), ("–", "-"), ("<=", "≤"), (">=", "≥")):
        text = text.replace(old, new)
    return re.sub(r"[\s$\\{}()\[\]]", "", text)


def main() -> int:
    ocr_text, _ = _ocr_local(PICTURE)
    print("Tesseract đọc được:\n" + (ocr_text or "(không có)") + "\n")
    started = time.monotonic()
    text, engine = _read_picture(PICTURE, VISION_MODEL)
    print(f"{engine} đọc trong {time.monotonic() - started:.0f} giây:\n{text}\n")
    if not engine.startswith("ollama-vision"):
        print("FAIL: không dùng được mô hình đọc ảnh, MediaLab đã lùi về Tesseract.")
        return 1
    flat = normalise(text or "")
    missing = [name for name, want in EXPECT.items() if want not in flat]
    for name in EXPECT:
        print(("ĐỌC ĐÚNG " if name not in missing else "ĐỌC SAI  ") + name)
    print(f"{len(EXPECT) - len(missing)}/{len(EXPECT)} phần đọc đúng.")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
