"""BHT Explainer hand-off package builder. Local-only; never uploads or publishes."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


REQUIRED_MACHINE_QA_CHECKS = frozenset({
    "file_exists_nonzero",
    "ffprobe_video_stream",
    "resolution",
    "rendered_duration",
    "full_decode",
    "audio_stream",
    "subtitle_structure",
    "subtitle_video_bounds",
})


ARTIFACT_FILES = (
    "lesson.json",
    "sources.json",
    "calculations.json",
    "scene-plan.json",
    "captions.json",
    "subtitles.vi.srt",
    "qa-report.json",
    "manifest.json",
    "final_review.json",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(path.name + " phải là JSON object.")
    return value


def _thumbnail(video: Path, target: Path, duration: float) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("Cần FFmpeg để tự tạo thumbnail; hoặc truyền --thumbnail.")
    timestamp = max(0.0, min(duration * 0.35, max(0.0, duration - 0.1)))
    target.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [ffmpeg, "-y", "-ss", f"{timestamp:.3f}", "-i", str(video), "-frames:v", "1",
         "-vf", "scale=1280:-2", str(target)],
        capture_output=True, timeout=120,
    )
    if result.returncode or not target.is_file() or target.stat().st_size == 0:
        raise RuntimeError("Không tạo được thumbnail từ MP4: " + result.stderr[-1000:].decode("utf-8", "replace"))


def create_export_bundle(
    artifacts_dir: Path,
    video_path: Path,
    *,
    export_dir: Path | None = None,
    thumbnail_path: Path | None = None,
) -> dict[str, Any]:
    root = Path(artifacts_dir).resolve()
    video = Path(video_path).resolve()
    if not video.is_file() or video.stat().st_size <= 0:
        raise FileNotFoundError("MP4 đầu ra không tồn tại hoặc rỗng: " + str(video))
    qa = _read_json(root / "qa-report.json")
    if qa.get("output_sha256") != _sha256(video):
        raise ValueError("MP4 hiện tại không khớp SHA-256 của machine QA; cần render/QA lại.")
    checks = qa.get("checks", [])
    if not isinstance(checks, list):
        raise ValueError("Machine QA checks phải là danh sách.")
    check_names = {item.get("name") for item in checks if isinstance(item, dict)}
    missing_checks = sorted(REQUIRED_MACHINE_QA_CHECKS - check_names)
    failures = [item.get("name", "unknown") for item in checks
                if isinstance(item, dict) and item.get("status") == "failed"]
    if missing_checks:
        raise ValueError("Machine QA thiếu các check bắt buộc: " + ", ".join(missing_checks))
    if qa.get("status") not in {"passed", "needs_human_review"} or failures:
        raise ValueError("Không đóng gói MP4 có machine QA failed: " + ", ".join(failures))
    manifest = _read_json(root / "manifest.json")
    recorded_output = manifest.get("rendering", {}).get("output_path")
    if not recorded_output:
        raise ValueError("Manifest thiếu rendering.output_path đã được QA.")
    recorded_path = Path(recorded_output)
    if not recorded_path.is_absolute():
        recorded_path = root / recorded_path
    if recorded_path.resolve() != video:
        raise ValueError("MP4 yêu cầu export không trùng output_path trong manifest đã QA.")

    lesson = _read_json(root / "lesson.json")
    duration = float(qa.get("media", {}).get("duration_seconds", 0) or 0)
    target = Path(export_dir).resolve() if export_dir else root / "export"
    target.mkdir(parents=True, exist_ok=True)

    copied: list[Path] = []
    video_target = target / "video.mp4"
    if video != video_target:
        shutil.copy2(video, video_target)
    copied.append(video_target)
    for name in ARTIFACT_FILES:
        source = root / name
        destination = target / name
        if name == "final_review.json" and not source.is_file():
            destination.write_text(json.dumps({
                "schema_version": "1.0",
                "status": "pending",
                "note": "Chưa có final review của người xem; package chưa được phép phát hành.",
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            copied.append(destination)
            continue
        if not source.is_file():
            raise FileNotFoundError("Thiếu artifact bắt buộc: " + str(source))
        if source.resolve() != destination.resolve():
            shutil.copy2(source, destination)
        copied.append(destination)

    thumbnail = Path(thumbnail_path).expanduser().resolve() if thumbnail_path else None
    thumbnail_target = target / "thumbnail.png"
    if thumbnail:
        if not thumbnail.is_file():
            raise FileNotFoundError("Không tìm thấy thumbnail: " + str(thumbnail))
        shutil.copy2(thumbnail, thumbnail_target)
    else:
        _thumbnail(video, thumbnail_target, duration)
    copied.append(thumbnail_target)

    final_review = _read_json(target / "final_review.json")
    final_approved = (
        final_review.get("status") == "approved"
        and final_review.get("video_sha256") == _sha256(video)
        and final_review.get("lesson_sha256") == _sha256(target / "lesson.json")
    )
    unresolved = [
        item.get("name") for item in checks
        if item.get("status") in {"needs_review", "failed"}
    ]
    ready = final_approved and not unresolved
    metadata = {
        "title": lesson.get("title"),
        "language": lesson.get("language", "vi"),
        "audience": lesson.get("audience"),
        "learning_objectives": lesson.get("learning_objectives", []),
        "output_profile": lesson.get("output_profile"),
        "duration_seconds": duration,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "publication": "manual_only",
        "upload_performed": False,
    }
    (target / "metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    copied.append(target / "metadata.json")
    readme = (
        "# BHT Explainer hand-off package\n\n"
        "This package was created locally. It was not uploaded or published.\n\n"
        "- Review lesson.json, sources.json and calculations.json.\n"
        "- Review subtitles.vi.srt against the actual narration.\n"
        "- Watch the complete video and verify the final_review.json status.\n"
        "- A package is publication-ready only when final review is approved and machine QA has no unresolved checks.\n"
        "- Original source files are not copied into this bundle.\n"
    )
    (target / "README.md").write_text(readme, encoding="utf-8")
    copied.append(target / "README.md")

    records = []
    for path in sorted(set(copied), key=lambda item: item.name):
        records.append({"path": path.name, "bytes": path.stat().st_size, "sha256": _sha256(path)})
    bundle = {
        "schema_version": "1.0",
        "status": "ready_for_manual_handoff" if ready else "awaiting_human_review",
        "ready_for_publication": ready,
        "human_final_review": (
            "approved_current_artifacts"
            if final_approved
            else ("stale" if final_review.get("status") == "approved" else final_review.get("status", "pending"))
        ),
        "machine_qa_status": qa.get("status"),
        "unresolved_machine_checks": unresolved,
        "files": records,
        "privacy": {"source_documents_copied": False, "cloud_upload": False},
    }
    (target / "export-manifest.json").write_text(
        json.dumps(bundle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return {"export_dir": str(target), "bundle": bundle}


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a local BHT Explainer review/export bundle.")
    parser.add_argument("--artifacts-dir", type=Path, required=True)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--export-dir", type=Path)
    parser.add_argument("--thumbnail", type=Path)
    args = parser.parse_args()
    result = create_export_bundle(
        args.artifacts_dir, args.video, export_dir=args.export_dir, thumbnail_path=args.thumbnail
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
