"""Record MediaLab's own tutorial video: drive the real app in a browser, then render with MediaLab.

Run with the hub already open on port 8760:

    .venv\\Scripts\\python.exe scripts\\demo\\make_tutorial.py

It takes fresh screenshots of each screen (so the video follows the current UI), copies them next to
`huong-dan-medialab.lesson.json` and renders that lesson in 16:9 with the BHT brand.
Output: `tutorial-output\\huong-dan-medialab.mp4`.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tutorial-output"
HUB = "http://127.0.0.1:8760"
QUESTION = "Thrashing là gì, vì sao máy chậm?"


def _get(path: str) -> dict | list:
    with urllib.request.urlopen(HUB + path, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def take_screenshots() -> None:
    with sync_playwright() as pw:
        page = pw.chromium.launch().new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=1.2)
        page.goto(HUB + "/")
        page.wait_for_timeout(2500)
        page.screenshot(path=str(OUT / "1-trang-chu.png"))
        page.click("a[data-v='giai-bai']")
        page.fill("#prob", QUESTION)
        page.uncheck("#gollama")
        page.wait_for_timeout(800)
        page.screenshot(path=str(OUT / "2-go-cau-hoi.png"))
        page.click("#ggo")
        page.wait_for_timeout(6000)
        page.screenshot(path=str(OUT / "3-dang-chay.png"))
        deadline = time.time() + 30 * 60
        while time.time() < deadline:
            project = _get(f"/api/projects/{_get('/api/projects')[0]['id']}")
            status = project["jobs"][-1]["status"]
            print(time.strftime("%H:%M:%S"), status, flush=True)
            if status not in ("queued", "running"):
                break
            time.sleep(15)
        if status != "done":
            print(json.dumps(project, ensure_ascii=False)[:3000])
            raise SystemExit("Dự án mẫu chưa làm xong video.")
        # The open project view refreshes itself; if it has not caught up, open the project from the list.
        try:
            page.wait_for_selector("#rv", timeout=30_000)
        except Exception:  # noqa: BLE001 - fall back to the list on any wait failure
            page.goto(HUB + "/#giai-bai")
            page.wait_for_timeout(2000)
            page.click("#glist a[data-id]")
            page.wait_for_selector("#rv", timeout=60_000)
        page.wait_for_timeout(1500)
        page.screenshot(path=str(OUT / "4-xong.png"))
        page.goto(HUB + "/#bien-tap")
        page.wait_for_timeout(2500)
        page.screenshot(path=str(OUT / "5-bien-tap.png"))


def main() -> int:
    OUT.mkdir(exist_ok=True)
    take_screenshots()
    lesson = OUT / "huong-dan-medialab.lesson.json"
    shutil.copy(Path(__file__).with_name("huong-dan-medialab.lesson.json"), lesson)
    video = OUT / "huong-dan-medialab.mp4"
    subprocess.run([
        sys.executable, "-m", "tools.video.bht_lesson", str(lesson), "--profile", "landscape_16_9",
        "--output", str(video), "--render-runtime", "remotion", "--render",
    ], cwd=ROOT, check=True, env={**os.environ, "PYTHONUTF8": "1"})
    print(f"Video hướng dẫn: {video}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
