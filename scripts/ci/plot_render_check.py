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
from lib.branding import load_brand  # noqa: E402
from tools.video.bht_script import ready_lesson  # noqa: E402

SCRIPT = ROOT / "tests" / "fixtures" / "do-thi" / "do-thi.txt"
KINDS = "2d,2d,2d,3d"


def intro_offset(edit_decisions: dict, vertical: bool) -> float:
    """Where the lesson starts in the final video: after the brand intro, less the cross-fade."""
    brand = load_brand(edit_decisions)
    intro = (brand or {}).get("intro") or {}
    if not intro.get("enabled"):
        return 0.0
    seconds = float(intro.get("seconds") or 0.0)
    clip = intro.get("video_vertical" if vertical else "video") or intro.get("video")
    path = Path(brand["profile_path"]).parent / clip if clip else None
    if path and path.is_file():
        seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                        str(path)], check=True, capture_output=True, text=True).stdout.strip())
    return seconds - float(brand.get("transition_seconds", 0.5))


def ink_share(frame: Path, width: int, height: int) -> float:
    """Share of pixels in the middle band (where the board sits) bright and coloured enough to be a stroke or fill.

    The board itself is dark navy and the text is white, so neither counts.
    """
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(frame), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         check=True, capture_output=True).stdout
    top, bottom = int(height * 0.22), int(height * 0.6)
    hits = total = 0
    for y in range(top, bottom, 2):
        row = y * width * 3
        for x in range(0, width, 2):
            r, g, b = raw[row + x * 3: row + x * 3 + 3]
            total += 1
            if max(r, g, b) - min(r, g, b) > 80 and max(r, g, b) > 110:
                hits += 1
    return hits / max(1, total)


def show(frame: Path) -> None:
    small = frame.with_suffix(".jpg")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(frame), "-vf", "scale=360:-2", "-q:v", "7",
                    str(small)], check=True)
    print(f"FRAME {frame.name} {base64.b64encode(small.read_bytes()).decode()}")


def main() -> int:
    script = Path(sys.argv[1]) if len(sys.argv) > 1 else SCRIPT
    want = sorted((sys.argv[2] if len(sys.argv) > 2 else KINDS).split(","))
    name = script.stem
    OUT = ROOT / "ci-output" / name
    OUT.mkdir(parents=True, exist_ok=True)
    lesson = ready_lesson("", [str(script)], OUT, output_profile="vertical_9_16", voice_mode="silent")
    lesson["script_review"] = {"status": "approved"}
    lesson_path = OUT / "lesson.json"
    lesson_path.write_text(json.dumps(lesson, ensure_ascii=False), encoding="utf-8")
    video = OUT / f"{name}.mp4"
    prepared = prepare_pipeline(lesson_path, video, OUT, render_runtime="remotion")
    cuts = [c for c in prepared["payload"]["edit_decisions"]["cuts"] if c.get("figure")]
    kinds = [c["figure"]["plot"]["kind"] for c in cuts]
    print("Cảnh có đồ thị:", ", ".join(f"{c['id']} ({k})" for c, k in zip(cuts, kinds)))
    if sorted(kinds) != want:
        print("THIẾU cảnh đồ thị trong dữ liệu dựng")
        return 1
    render_prepared(prepared)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", str(video)],
                           check=True, capture_output=True, text=True).stdout.strip().split(",")
    width, height = int(probe[0]), int(probe[1])
    offset = intro_offset(prepared["payload"]["edit_decisions"], height > width)
    print(f"Bài bắt đầu ở giây {offset:.2f} của video (sau intro).")
    failed = 0
    opening = prepared["payload"]["edit_decisions"]["cuts"][0]
    if opening.get("hook"):
        print(f"Cảnh mở đầu là hook: {opening['title']} / {opening.get('subtitle')}")
        frame = ROOT / "ci-output" / f"{name}-0.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{offset + 0.75 * opening['out_seconds']:.2f}",
                        "-i", str(video), "-frames:v", "1", str(frame)], check=True)
        show(frame)
    for index, cut in enumerate(cuts, start=1):
        at = offset + cut["in_seconds"] + 0.8 * (cut["out_seconds"] - cut["in_seconds"])
        frame = ROOT / "ci-output" / f"{name}-{index}.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1",
                        str(frame)], check=True)
        share = ink_share(frame, width, height)
        ok = share > 0.015
        failed += not ok
        print(f"{'CÓ HÌNH' if ok else 'TRỐNG  '} {cut['id']} ({cut['figure']['plot']['kind']}): "
              f"{share * 100:.2f}% điểm ảnh mang màu nét vẽ")
        show(frame)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
