"""Start the MediaLab hub: python -m medialab [--port 8760] [--no-browser]"""
from __future__ import annotations

import argparse
import json
import socket
import sys
import urllib.request
import threading
import webbrowser

import uvicorn

from medialab import VERSION
from medialab.app import create_app


def _running_version(port: int) -> str | None:
    """Version of a MediaLab already listening on `port`, "" for something else, None if free."""
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", port)) != 0:
            return None
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=3) as response:
            return str(json.loads(response.read().decode("utf-8")).get("version", ""))
    except Exception:
        return ""


def main() -> int:
    ap = argparse.ArgumentParser(prog="medialab")
    ap.add_argument("--port", type=int, default=8760)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):  # a redirected Windows console may not be UTF-8
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    url = f"http://127.0.0.1:{args.port}/"
    running = _running_version(args.port)
    if running == VERSION:
        print("MediaLab đã mở sẵn tại", url)
        if not args.no_browser:
            webbrowser.open(url)
        return 0
    if running is not None:
        print("Một cửa sổ MediaLab bản cũ vẫn đang chạy ở cổng", args.port)
        print("Đóng cửa sổ đó rồi bấm đúp MediaLab.cmd lần nữa.")
        return 1
    if not args.no_browser:
        threading.Timer(1.5, webbrowser.open, (url,)).start()
    print("MediaLab đang chạy tại", url, "- đóng cửa sổ này để tắt.")
    uvicorn.run(create_app(), host="127.0.0.1", port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
