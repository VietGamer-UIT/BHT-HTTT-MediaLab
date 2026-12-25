"""Dựng kịch bản mẫu struct (khung code, ô nhớ, số kết quả, đáp án, tập sau) rồi kiểm từng thứ hiện thật.

Chụp khung ở: câu hỏi mở đầu đang bung chữ, hai khung code đã chấm đúng sai, lúc chuyển cảnh, khối đệm,
con số đỏ, thẻ Bẫy, thẻ chốt, đáp án Đố nhanh và thẻ Tập sau. In mọi khung dạng base64 vào log.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "ci"))

from beats_render_check import red_share  # noqa: E402
from plot_render_check import show  # noqa: E402
from tools.video.bht_explainer_pipeline import prepare_pipeline, render_prepared  # noqa: E402
from tools.video.bht_script import ready_lesson  # noqa: E402

SCRIPT = ROOT / "examples" / "struct-x-quang-ram.txt"


def colour_share(frame: Path, width: int, height: int, test) -> float:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(frame), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         check=True, capture_output=True).stdout
    hits = total = 0
    for y in range(int(height * 0.12), int(height * 0.62), 2):
        row = y * width * 3
        for x in range(0, width, 2):
            total += 1
            hits += test(*raw[row + x * 3: row + x * 3 + 3])
    return hits / max(1, total)


def amber(r: int, g: int, b: int) -> bool:
    return r > 200 and 140 < g < 210 and b < 120


def main() -> int:
    name = SCRIPT.stem
    out = ROOT / "ci-output" / name
    out.mkdir(parents=True, exist_ok=True)
    lesson = ready_lesson("", [str(SCRIPT)], out, output_profile="vertical_9_16", voice_mode="silent")
    lesson["script_review"] = {"status": "approved"}
    lesson_path = out / "lesson.json"
    lesson_path.write_text(json.dumps(lesson, ensure_ascii=False), encoding="utf-8")
    video = out / f"{name}.mp4"
    prepared = prepare_pipeline(lesson_path, video, out, render_runtime="remotion")
    cuts = prepared["payload"]["edit_decisions"]["cuts"]
    print("Các cảnh:", ", ".join(c.get("bhtKind") or c["type"] for c in cuts))
    labs = [c for c in cuts if c.get("bhtKind") == "lab"]
    soi = next(c for c in labs if c.get("memory") and c.get("result", {}).get("verdict") == "bad")
    trap = next(c for c in labs if c.get("trap"))
    recap = next(c for c in cuts if c.get("bhtKind") == "recap")
    quiz = next(c for c in cuts if c.get("bhtKind") == "quiz")
    teaser = next(c for c in cuts if c.get("bhtKind") == "teaser")
    if not (labs[0].get("hook") and labs[0].get("episode") and quiz.get("options") and recap.get("snap")):
        print("THIẾU hook, tên tập, đáp án hoặc nhắc chụp màn hình trong dữ liệu dựng")
        return 1
    render_prepared(prepared)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", str(video)], check=True, capture_output=True, text=True).stdout.strip().split(",")
    width, height = int(probe[0]), int(probe[1])

    def mid(cut, share):
        return cut["in_seconds"] + share * (cut["out_seconds"] - cut["in_seconds"])

    beats = soi["beats"]
    shots = [
        ("cau-hoi-bung-chu", 0.35, None),
        ("hai-khung-code", mid(labs[0], 0.95), None),
        ("chuyen-canh", labs[1]["in_seconds"], None),
        # Blocks land on the word that names them ("đệm" ends its sentence), so look just before the next sentence.
        ("khoi-dem", soi["in_seconds"] + beats[3] - 0.3, "amber"),
        # The result lands on "24" in the last sentence; stay clear of the swipe into the next card.
        ("so-ket-qua", soi["out_seconds"] - 0.45, "red"),
        ("bay", trap["out_seconds"] - 0.6, "red"),
        ("chot-chup-man-hinh", recap["out_seconds"] - 0.5, None),
        ("dap-an", quiz["out_seconds"] - 0.4, "amber"),
        ("tap-sau", teaser["out_seconds"] - 0.6, None),
    ]
    tests = {"red": lambda f: red_share(f, width, height) > 0.0012,
             "amber": lambda f: colour_share(f, width, height, amber) > 0.004}
    failed = 0
    for label, at, need in shots:
        frame = ROOT / "ci-output" / f"{name}-{label}.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1", str(frame)], check=True)
        note = ""
        if need:
            ok = tests[need](frame)
            failed += not ok
            note = f" {'CÓ' if ok else 'KHÔNG THẤY'} màu {need}"
        print(f"{label} ở giây {at:.2f}{note}")
        show(frame)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
