"""Dựng video từ kịch bản có dòng Đồ thị, rồi kiểm từng cảnh có hình vẽ thật.

Mỗi cảnh có đồ thị: chụp một khung, đếm điểm ảnh mang màu đường vẽ ở giữa màn hình,
và in khung đó dạng base64 (JPEG nhỏ) vào log để người xem lại được mà không cần tải artifact.
"""
from __future__ import annotations

import base64
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.video.bht_explainer_pipeline import prepare_pipeline, render_prepared  # noqa: E402
from tools.video.bht_script import ready_lesson  # noqa: E402

SCRIPT = ROOT / "tests" / "fixtures" / "do-thi" / "do-thi.txt"
OUT = ROOT / "ci-output" / "do-thi"
INK = ((0x4C, 0xC2, 0xFF), (0xFF, 0xB8, 0x4D), (0x4A, 0xDE, 0x9B))


def ink_share(frame: Path, width: int, height: int) -> float:
    """Share of pixels in the middle band (where the board sits) that carry a curve colour."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(frame), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         check=True, capture_output=True).stdout
    top, bottom = int(height * 0.22), int(height * 0.6)
    hits = total = 0
    for y in range(top, bottom, 2):
        row = y * width * 3
        for x in range(0, width, 2):
            r, g, b = raw[row + x * 3: row + x * 3 + 3]
            total += 1
            if any(abs(r - cr) + abs(g - cg) + abs(b - cb) < 90 for cr, cg, cb in INK):
                hits += 1
    return hits / max(1, total)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lesson = ready_lesson("", [str(SCRIPT)], OUT, output_profile="vertical_9_16", voice_mode="silent")
    lesson["script_review"] = {"status": "approved"}
    lesson_path = OUT / "lesson.json"
    lesson_path.write_text(json.dumps(lesson, ensure_ascii=False), encoding="utf-8")
    video = OUT / "do-thi.mp4"
    prepared = prepare_pipeline(lesson_path, video, OUT, render_runtime="remotion")
    cuts = [c for c in prepared["payload"]["edit_decisions"]["cuts"] if c.get("figure")]
    kinds = [c["figure"]["plot"]["kind"] for c in cuts]
    print("Cảnh có đồ thị:", ", ".join(f"{c['id']} ({k})" for c, k in zip(cuts, kinds)))
    if sorted(kinds) != ["2d", "2d", "2d", "3d"]:
        print("THIẾU cảnh đồ thị trong dữ liệu dựng")
        return 1
    render_prepared(prepared)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", str(video)],
                           check=True, capture_output=True, text=True).stdout.strip().split(",")
    width, height = int(probe[0]), int(probe[1])
    failed = 0
    for index, cut in enumerate(cuts, start=1):
        at = cut["in_seconds"] + 0.8 * (cut["out_seconds"] - cut["in_seconds"])
        frame = ROOT / "ci-output" / f"do-thi-{index}.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1",
                        str(frame)], check=True)
        share = ink_share(frame, width, height)
        ok = share > 0.004
        failed += not ok
        print(f"{'CÓ HÌNH' if ok else 'TRỐNG  '} {cut['id']} ({cut['figure']['plot']['kind']}): "
              f"{share * 100:.2f}% điểm ảnh mang màu nét vẽ")
        small = frame.with_suffix(".jpg")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(frame), "-vf", "scale=360:-2", "-q:v", "7",
                        str(small)], check=True)
        print(f"FRAME {frame.name} {base64.b64encode(small.read_bytes()).decode()}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
