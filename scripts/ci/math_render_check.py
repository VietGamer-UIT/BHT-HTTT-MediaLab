"""Dựng video từ một kịch bản Giải tích gõ công thức dạng chữ (x^2, <=, căn(...)), rồi chụp vài khung hình.

Video phải hiện x², ≤, √ như sách. Ảnh chụp nằm trong ci-output/cong-thuc-*.png để người xem bằng mắt.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.video.bht_explainer_pipeline import prepare_pipeline, render_prepared  # noqa: E402
from tools.video.bht_script import ready_lesson  # noqa: E402

SCRIPT = ROOT / "tests" / "fixtures" / "cong-thuc" / "the-tich.txt"
OUT = ROOT / "ci-output" / "cong-thuc"
SHOWN = ("x² + z² ≤ 4", "y = √(x² + z²) - 1", "y ≤ 3 + x² + z²", "V = ∭Ω dV")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lesson = ready_lesson("", [str(SCRIPT)], OUT, output_profile="vertical_9_16", voice_mode="silent")
    lesson["script_review"] = {"status": "approved"}
    lesson_path = OUT / "lesson.json"
    lesson_path.write_text(json.dumps(lesson, ensure_ascii=False), encoding="utf-8")
    video = OUT / "cong-thuc.mp4"
    prepared = prepare_pipeline(lesson_path, video, OUT, render_runtime="remotion")
    text = json.dumps(prepared["payload"], ensure_ascii=False)
    missing = [item for item in SHOWN if item not in text]
    for item in SHOWN:
        print(("HIỆN ĐÚNG " if item not in missing else "THIẾU     ") + item)
    render_prepared(prepared)
    seconds = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
        check=True, capture_output=True, text=True).stdout.strip())
    for index, share in enumerate((0.3, 0.45, 0.6, 0.85), start=1):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{seconds * share:.2f}", "-i", str(video),
                        "-frames:v", "1", str(ROOT / "ci-output" / f"cong-thuc-{index}.png")], check=True)
    print(f"Video {seconds:.0f} giây, đã chụp 4 khung hình.")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
