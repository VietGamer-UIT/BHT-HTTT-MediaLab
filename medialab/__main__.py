"""Start the MediaLab hub: python -m medialab [--port 8760] [--no-browser]"""
from __future__ import annotations

import argparse
import threading
import webbrowser

import uvicorn

from medialab.app import create_app


def main() -> int:
    ap = argparse.ArgumentParser(prog="medialab")
    ap.add_argument("--port", type=int, default=8760)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    url = f"http://127.0.0.1:{args.port}/"
    if not args.no_browser:
        threading.Timer(1.5, webbrowser.open, (url,)).start()
    print("MediaLab đang chạy tại", url, "- đóng cửa sổ này để tắt.")
    uvicorn.run(create_app(), host="127.0.0.1", port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
