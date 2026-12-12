"""python -m lecture: edit a long recording from the command line."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import sys
import threading
from pathlib import Path

from lib.env_loader import load_env


def doctor(*, download_models: bool = False, as_json: bool = False) -> int:
    """Check local prerequisites without downloading large models by default."""
    from lecture.analyze import WHISPER_SIZE
    from lecture.render import encoder
    from lib.branding import load_brand, render_card
    from lib.models import (
        DENOISER,
        YUNET_URL,
        cuda_usable,
        denoiser,
        face_model,
        models_dir,
        whisper_model,
    )

    from lecture.resources import collect_resource_snapshot

    failed = 0
    warnings = 0
    check_results: list[dict[str, str]] = []
    selected_encoder: str | None = None
    size = os.environ.get("LECTURE_WHISPER_SIZE") or WHISPER_SIZE

    def check_encoder() -> str:
        nonlocal selected_encoder
        options = encoder()
        try:
            selected_encoder = options[options.index("-c:v") + 1]
        except (ValueError, IndexError):
            selected_encoder = "unknown"
        return f"mã hóa bằng {selected_encoder}"
    whisper_path = models_dir() / "Whisper" / f"faster-whisper-{size}" / "model.bin"
    face_path = models_dir() / "OpenCV" / YUNET_URL.rsplit("/", 1)[1]
    checks = [
        ("FFmpeg", check_encoder, True),
        (
            "Model phiên âm",
            lambda: (
                f"{whisper_model(size, download=True)} ({'GPU' if cuda_usable() else 'CPU'})"
                if download_models
                else (str(whisper_path) if whisper_path.is_file() else None)
            ),
            download_models,
        ),
        (
            "Model nhận diện mặt",
            lambda: face_model(download=True) if download_models else (str(face_path) if face_path.is_file() else None),
            False,
        ),
        (
            "Bộ lọc ồn",
            lambda: (
                denoiser() or "bộ lọc của FFmpeg"
                if download_models
                else (
                    str(models_dir() / "DeepFilterNet" / DENOISER.rsplit("/", 1)[1])
                    if (models_dir() / "DeepFilterNet" / DENOISER.rsplit("/", 1)[1]).is_file()
                    else "bộ lọc của FFmpeg (chưa cài DeepFilterNet)"
                )
            ),
            False,
        ),
        (
            "Brand",
            lambda: str(render_card("watermark", brand, 160, 160)) if (brand := load_brand()) else "tắt",
            True,
        ),
        ("Ổ đĩa", lambda: f"còn {shutil.disk_usage('.').free / 1e9:.0f} GB, model ở {models_dir()}", True),
    ]
    for name, check, required in checks:
        try:
            value = check()
            if value is None:
                warnings += 1
                check_results.append({"name": name, "status": "warning"})
                if not as_json:
                    print(f"[CẢNH BÁO] {name}: chưa cài; chức năng liên quan sẽ yêu cầu model/dependency này.", flush=True)
            else:
                check_results.append({"name": name, "status": "ok"})
                if not as_json:
                    print(f"[OK]  {name}: {value}", flush=True)
        except Exception as exc:
            if required:
                failed = 1
                check_results.append({"name": name, "status": "error", "error_type": type(exc).__name__})
                if not as_json:
                    print(f"[LỖI] {name}: {exc}", flush=True)
            else:
                warnings += 1
                check_results.append({"name": name, "status": "warning", "error_type": type(exc).__name__})
                if not as_json:
                    print(f"[CẢNH BÁO] {name}: {exc}", flush=True)

    snapshot = collect_resource_snapshot(
        Path.cwd(), selected_h264_encoder=selected_encoder
    )
    snapshot["checks"] = check_results
    snapshot["summary"] = {
        "failed_required_checks": failed,
        "optional_warnings": warnings,
        "ready_for_basic_preflight": failed == 0,
    }

    if as_json:
        print(json.dumps(snapshot, ensure_ascii=False, indent=2), flush=True)
    else:
        system = snapshot["system"]
        print(
            f"[THÔNG TIN] Máy: {system['os']} {system['os_release']} · "
            f"{system['logical_cpu_count'] or 'không rõ'} CPU logic · "
            f"{system['machine'] or 'không rõ'}",
            flush=True,
        )
        memory = snapshot["memory"]
        if memory["status"] == "available":
            total_gib = memory["total_bytes"] / (1024 ** 3)
            available_gib = memory["available_bytes"] / (1024 ** 3)
            print(f"[THÔNG TIN] RAM: {total_gib:.1f} GiB tổng, {available_gib:.1f} GiB khả dụng", flush=True)
        elif memory["status"] == "partial":
            total_gib = memory["total_bytes"] / (1024 ** 3)
            print(f"[THÔNG TIN] RAM: {total_gib:.1f} GiB tổng, không đọc được phần khả dụng", flush=True)
        else:
            print("[CẢNH BÁO] RAM: hệ điều hành không cung cấp được số liệu", flush=True)
        gpu = snapshot["gpu"]
        if gpu["status"] == "detected":
            for index, device in enumerate(gpu["devices"], 1):
                total_gib = device["memory_total_bytes"] / (1024 ** 3)
                free_gib = device["memory_free_bytes"] / (1024 ** 3)
                print(f"[THÔNG TIN] NVIDIA GPU {index}: {device['name']} · {total_gib:.1f} GiB VRAM, {free_gib:.1f} GiB trống", flush=True)
        else:
            print("[THÔNG TIN] GPU NVIDIA: chưa xác định được qua nvidia-smi; điều này không có nghĩa máy không có GPU.", flush=True)
        storage = snapshot["storage"]
        if storage["status"] == "available":
            print(f"[THÔNG TIN] Ổ đĩa hiện tại: còn {storage['free_bytes'] / 1e9:.1f} GB", flush=True)
        if warnings:
            print(f"[INFO] Có {warnings} cảnh báo tùy chọn. Chạy 'python -m lecture doctor --download-models' chỉ khi muốn tải model một cách chủ động.", flush=True)
    return failed


def free_port(preferred: int) -> int:
    for port in range(preferred, preferred + 20):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("Không còn cổng trống.")


def apply_workflow(project, workflow: str | None = None, content_type: str | None = None) -> None:
    """Apply a local workflow preset before the ingest review gate."""
    presets = {
        "talking-head": ("talking_head", "talking_head"),
        "lecture": ("lecture", "slides"),
        "clip-factory": ("clip_factory", "talking_head"),
        "hybrid-event": ("hybrid_event", "hybrid"),
    }
    options = project.load("options", {})
    if workflow:
        selected = presets[workflow]
        options["workflow"] = selected[0]
        if content_type is None:
            options["type"] = selected[1]
    if content_type:
        options["type"] = content_type
    project.save("options", options)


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
    edit.add_argument("--workflow", choices=("talking-head", "lecture", "clip-factory", "hybrid-event"))
    edit.add_argument("--content-type", choices=("board", "paper", "slides", "other", "talking_head", "hybrid"))
    run = sub.add_parser("run", help="Chạy tới bước cần duyệt rồi dừng, không mở trang")
    run.add_argument("file", type=Path)
    run.add_argument("--name")
    run.add_argument("--workflow", choices=("talking-head", "lecture", "clip-factory", "hybrid-event"))
    run.add_argument("--content-type", choices=("board", "paper", "slides", "other", "talking_head", "hybrid"))
    for name, text in (("approve", "Duyệt một bước"), ("reopen", "Mở lại một bước để sửa")):
        p = sub.add_parser(name, help=text)
        p.add_argument("project")
        p.add_argument("stage")
    doctor_parser = sub.add_parser("doctor", help="Kiểm tra công cụ; không tải model nếu chưa được yêu cầu")
    doctor_parser.add_argument("--download-models", action="store_true", help="Tải model Whisper/face còn thiếu (có thể tải nhiều GB)")
    doctor_parser.add_argument("--json", action="store_true", help="In báo cáo preflight dạng JSON, không in đường dẫn local")
    hidden = sub.add_parser("_transcribe")
    hidden.add_argument("project")
    hidden.add_argument("language")
    args = parser.parse_args()

    if args.command == "doctor":
        return doctor(download_models=args.download_models, as_json=args.json)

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

            project = Project.create(args.file, args.name)
            apply_workflow(project, args.workflow, args.content_type)
            serve(project, free_port(args.port), not args.no_browser)
        elif args.command == "run":
            project = Project.create(args.file, args.name)
            apply_workflow(project, args.workflow, args.content_type)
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
