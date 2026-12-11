"""python -m lecture: edit a long recording from the command line."""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import sys
import threading
from pathlib import Path

from lib.env_loader import load_env


def doctor(profile: str | None = None) -> int:
    """Check the selected local resource profile and required tools."""
    from lecture.resource_profile import resolve_profile
    from lecture.render import encoder
    from lib.branding import load_brand, render_card
    from lib.models import cuda_usable, denoiser, models_dir, whisper_model

    selected = resolve_profile(profile)
    failed = 0
    checks = [
        ("Resource profile", lambda: f"{selected.name}: Whisper {selected.whisper_size}, {selected.device}, {selected.cpu_threads} CPU threads"),
        ("FFmpeg", lambda: f"mã hóa bằng {encoder()[1]}"),
        ("Model phiên âm", lambda: f"{whisper_model(selected.whisper_size)} ({'GPU' if selected.device == 'auto' and cuda_usable() else 'CPU'})"),
        ("Bộ lọc ồn", lambda: denoiser() or "bộ lọc của FFmpeg"),
        ("Privacy masking", lambda: "chỉ nạp model khi người dùng bật hide"),
        ("Brand", lambda: str(render_card("watermark", brand, 160, 160)) if (brand := load_brand()) else "tắt"),
        ("Ổ đĩa", lambda: f"còn {shutil.disk_usage('.').free / 1e9:.0f} GB, model ở {models_dir()}"),
    ]
    for name, check in checks:
        try:
            print(f"[OK]  {name}: {check()}", flush=True)
        except Exception as exc:
            failed = 1
            print(f"[LỖI] {name}: {exc}", flush=True)
    return failed


def free_port(preferred: int) -> int:
    for port in range(preferred, preferred + 20):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("Không còn cổng trống.")


def main() -> int:
    load_env()
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="python -m lecture", description="Tự động dọn video bài giảng dài.")
    sub = parser.add_subparsers(dest="command", required=True)
    edit = sub.add_parser("edit", help="Bắt đầu (hoặc chạy tiếp) một video, mở trang duyệt")
    edit.add_argument("file", type=Path)
    edit.add_argument("--name", help="Tên project, mặc định lấy theo tên file")
    edit.add_argument("--no-browser", action="store_true")
    edit.add_argument("--port", type=int, default=8765)
    edit.add_argument("--profile", choices=("low", "balanced", "quality"), help="Chất lượng/hiệu năng: low (CPU, nhẹ), balanced hoặc quality")
    run = sub.add_parser("run", help="Chạy tới bước cần duyệt rồi dừng, không mở trang")
    run.add_argument("file", type=Path)
    run.add_argument("--name")
    run.add_argument("--profile", choices=("low", "balanced", "quality"), help="Chất lượng/hiệu năng: low (CPU, nhẹ), balanced hoặc quality")
    doctor_parser = sub.add_parser("doctor", help="Kiểm tra máy đã đủ công cụ chưa")
    doctor_parser.add_argument("--profile", choices=("low", "balanced", "quality"))
    for name, text in (("approve", "Duyệt một bước"), ("reopen", "Mở lại một bước để sửa")):
        p = sub.add_parser(name, help=text)
        p.add_argument("project")
        p.add_argument("stage")
    hidden = sub.add_parser("_transcribe")
    hidden.add_argument("project")
    hidden.add_argument("language")
    args = parser.parse_args()

    if args.command == "doctor":
        try:
            return doctor(args.profile)
        except ValueError as exc:
            print(f"Lỗi: {exc}", file=sys.stderr)
            return 1

    from lecture.resource_profile import resolve_profile
    if args.command in {"edit", "run"} and args.profile:
        os.environ["LECTURE_PROFILE"] = args.profile
    try:
        selected_profile = resolve_profile()
    except ValueError as exc:
        print(f"Lỗi cấu hình resource profile: {exc}", file=sys.stderr)
        return 1

    from lecture.analyze import transcribe_chunks
    from lecture.project import Project
    from lecture.stages import advance, approve

    if args.command == "_transcribe":
        # The parent holds stdin open: when its window is closed, stop too.
        threading.Thread(target=lambda: (sys.stdin.read(), os._exit(3)), daemon=True).start()
        transcribe_chunks(Project(args.project), args.language)
        return 0
    try:
        if args.command == "edit":
            from lecture.server import serve

            print(f"Profile: {selected_profile.name} · Whisper {selected_profile.whisper_size} · {selected_profile.device}", flush=True)
            serve(Project.create(args.file, args.name), free_port(args.port), not args.no_browser)
        elif args.command == "run":
            project = Project.create(args.file, args.name)
            print(f"Profile: {selected_profile.name} · Whisper {selected_profile.whisper_size} · {selected_profile.device}", flush=True)
            stage = advance(project, lambda line: print(line, flush=True))
            print(f"Chờ duyệt: {stage} (project {project.slug})" if stage else f"Xong: {project.renders / 'package'}")
        elif args.command == "approve":
            approve(Project(args.project), args.stage)
            print(f"Đã duyệt {args.stage}.")
        else:
            Project(args.project).reopen(args.stage)
            print(f"Đã mở lại {args.stage}.")
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
