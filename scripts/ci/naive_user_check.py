"""Act like a first-year student: open MediaLab, type one short question, press the button, wait for the video.

Drives the real page with a browser, then prints the script the model wrote and a few still frames
(base64 JPEG between markers) so the result can be judged from the CI log alone.
"""
from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "ci-output"
HOME = Path(os.environ["MEDIALAB_HOME"])
QUESTION = os.environ.get("NAIVE_QUESTION", "deadlock là gì")
# "script": the student already has a script, presses "Chèn kịch bản mẫu" and skips the AI step.
MODE = os.environ.get("NAIVE_MODE", "question")


def main() -> int:
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        page = pw.chromium.launch().new_page(viewport={"width": 1280, "height": 900})
        page.goto("http://127.0.0.1:8760/")
        page.screenshot(path=str(OUT / "1-mo-app.png"))
        page.click("a[data-v='giai-bai']")
        if MODE == "script":
            page.click("#gtpl")
            page.uncheck("#gollama")
        else:
            page.fill("#prob", QUESTION)
        page.screenshot(path=str(OUT / "2-go-cau-hoi.png"))
        page.click("#ggo")
        page.wait_for_timeout(3000)
        page.screenshot(path=str(OUT / "3-bam-tao.png"))
    deadline = time.time() + 100 * 60
    job = None
    while time.time() < deadline:
        projects = json.loads(_get("/api/projects"))
        project = json.loads(_get(f"/api/projects/{projects[0]['id']}"))
        job = project["jobs"][-1]
        print(time.strftime("%H:%M:%S"), job["status"], flush=True)
        if job["status"] not in ("queued", "running"):
            break
        time.sleep(30)
    print(_get(f"/api/jobs/{job['id']}/log")[-6000:])
    if not job or job["status"] != "done":
        return 1
    pdir = HOME / "projects" / project["id"]
    for lesson_path in sorted(pdir.rglob("*.json")):
        data = json.loads(lesson_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("sections"), list):
            print("===== LESSON", lesson_path.name, data.get("title"))
            for s in data["sections"]:
                cues = ",".join(c.get("type", "") for c in s.get("visual_cues", []))
                print(f"--- {s.get('label')} [{cues}]\n{s.get('narration')}")
            break
    video = pdir / "video.mp4"
    shutil.copy(video, OUT / "video.mp4")
    ffmpeg = shutil.which("ffmpeg") or str(ROOT / ".tools" / "ffmpeg" / "bin" / "ffmpeg.exe")
    ffprobe = ffmpeg.replace("ffmpeg.exe", "ffprobe.exe") if ffmpeg.endswith(".exe") else "ffprobe"
    length = float(subprocess.check_output([ffprobe, "-v", "error", "-show_entries", "format=duration",
                                            "-of", "csv=p=0", str(video)], text=True).strip())
    print(f"===== VIDEO {length:.1f} s, {video.stat().st_size // 1024} KB")
    for i in range(8):
        at = length * (i + 0.5) / 8
        frame = OUT / f"frame-{i}.jpg"
        subprocess.run([ffmpeg, "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1",
                        "-vf", "scale=360:-2", "-q:v", "6", str(frame)], check=True)
        print(f"===== FRAME {i} {at:.1f}s BEGIN\n{base64.b64encode(frame.read_bytes()).decode()}\n===== FRAME {i} END")
    return 0


def _get(path: str) -> str:
    import urllib.request
    with urllib.request.urlopen("http://127.0.0.1:8760" + path, timeout=30) as response:
        return response.read().decode("utf-8")


if __name__ == "__main__":
    sys.exit(main())
