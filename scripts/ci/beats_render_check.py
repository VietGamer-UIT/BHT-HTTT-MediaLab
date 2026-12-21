"""Dựng kịch bản mẫu kiểu hook hài, nhịp nhanh, rồi kiểm từng nhịp có hiện ra thật trong video.

Chụp khung ở: câu hét mở đầu, từng dòng thoại của hook, lúc đóng dấu, lúc hiện Bẫy, câu Đố nhanh.
Khung có dấu và có Bẫy phải có đủ điểm ảnh màu đỏ. Mọi khung in dạng base64 vào log để xem lại.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "ci"))

from plot_render_check import intro_offset, show  # noqa: E402
from tools.video.bht_explainer_pipeline import prepare_pipeline, render_prepared  # noqa: E402
from tools.video.bht_script import ready_lesson  # noqa: E402

SCRIPT = ROOT / "examples" / "hook-hai-nhip-nhanh.txt"


def red_share(frame: Path, width: int, height: int) -> float:
    """Share of pixels in the content band close to the trap and stamp red (#FF6B81)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(frame), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         check=True, capture_output=True).stdout
    top, bottom = int(height * 0.12), int(height * 0.62)
    hits = total = 0
    for y in range(top, bottom, 2):
        row = y * width * 3
        for x in range(0, width, 2):
            r, g, b = raw[row + x * 3: row + x * 3 + 3]
            total += 1
            if r > 180 and g < 140 and b < 170 and r - g > 80:
                hits += 1
    return hits / max(1, total)


def main() -> int:
    script = Path(sys.argv[1]) if len(sys.argv) > 1 else SCRIPT
    name = script.stem
    out = ROOT / "ci-output" / name
    out.mkdir(parents=True, exist_ok=True)
    lesson = ready_lesson("", [str(script)], out, output_profile="vertical_9_16", voice_mode="silent")
    lesson["script_review"] = {"status": "approved"}
    lesson_path = out / "lesson.json"
    lesson_path.write_text(json.dumps(lesson, ensure_ascii=False), encoding="utf-8")
    video = out / f"{name}.mp4"
    prepared = prepare_pipeline(lesson_path, video, out, render_runtime="remotion")
    cuts = prepared["payload"]["edit_decisions"]["cuts"]
    kinds = [c.get("bhtKind") or c["type"] for c in cuts]
    print("Các cảnh:", ", ".join(kinds))
    meme = next((c for c in cuts if c.get("bhtKind") == "meme"), None)
    trap = next((c for c in cuts if c.get("trap")), None)
    quiz = next((c for c in cuts if c.get("bhtKind") == "quiz"), None)
    if not (meme and trap and quiz) or not all(c.get("beats") for c in cuts):
        print("THIẾU cảnh hook, Bẫy, Đố nhanh hoặc nhịp câu trong dữ liệu dựng")
        return 1
    if not all(c.get("progress") for c in cuts[1:]):
        print("THIẾU thanh tiến độ ở các phần sau hook")
        return 1
    render_prepared(prepared)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", str(video)],
                           check=True, capture_output=True, text=True).stdout.strip().split(",")
    width, height = int(probe[0]), int(probe[1])
    offset = intro_offset(prepared["payload"]["edit_decisions"], height > width)
    print(f"Bài bắt đầu ở giây {offset:.2f} của video.")
    assert offset == 0.0, "Video giải bài phải mở thẳng vào câu hỏi, không chạy logo ở đầu."

    beats = meme["beats"]
    lines = len(meme.get("items") or [])
    stamp_at = beats[lines + 1] if lines + 1 < len(beats) else 0.8 * meme["out_seconds"]
    trap_len = trap["out_seconds"] - trap["in_seconds"]
    items = len(trap.get("flowSteps") or trap.get("items") or [])
    trap_at = (trap["beats"][items + 1] if items + 1 < len(trap["beats"]) else max(0.62 * trap_len, trap["beats"][-1] + 1.5))
    shots = [("ho-mo-dau", meme["in_seconds"] + max(0.6, beats[1] - 0.3) if len(beats) > 1 else 0.6, None)]
    shots += [(f"hook-dong-{i + 1}", meme["in_seconds"] + beats[i + 1] + 0.9, None)
              for i in range(lines) if i + 1 < len(beats)]
    shots += [("dong-dau", meme["in_seconds"] + stamp_at + 1.0, "red"),
              ("bay", trap["in_seconds"] + min(trap_len - 0.4, trap_at + 2.2), "red"),
              ("do-nhanh", quiz["in_seconds"] + 0.75 * (quiz["out_seconds"] - quiz["in_seconds"]), None)]
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                  str(video)], check=True, capture_output=True, text=True).stdout.strip())
    # The very first frames are the lesson itself, and the club's logo plays at the end.
    shots = [("giay-dau", 0.3, None)] + shots + [("logo-cuoi", total - 1.5, None)]
    failed = 0
    for label, at, need in shots:
        frame = ROOT / "ci-output" / f"{name}-{label}.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{offset + at:.2f}", "-i", str(video), "-frames:v", "1",
                        str(frame)], check=True)
        note = ""
        if need == "red":
            share = red_share(frame, width, height)
            ok = share > 0.004
            failed += not ok
            note = f" {'CÓ ĐỎ' if ok else 'KHÔNG THẤY ĐỎ'} {share * 100:.2f}%"
        print(f"{label} ở giây {at:.2f}{note}")
        show(frame)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
