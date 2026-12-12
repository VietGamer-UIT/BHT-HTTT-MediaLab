"""Synthetic BHT render/export acceptance pilot.

Only clears the dedicated bht-phase2-pilot-output folder inside the checkout.
Synthetic CI approvals never apply to an actual lesson or user media.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _command(command: list[str], timeout: int = 15) -> tuple[int, str]:
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=timeout,
            encoding="utf-8", errors="replace",
        )
        return result.returncode, (result.stdout + result.stderr)[-4000:]
    except Exception as exc:
        return 1, type(exc).__name__ + ": " + str(exc)


def _write(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    from tools.video.bht_explainer_pipeline import prepare_pipeline, render_prepared
    from tools.video.bht_export import create_export_bundle

    configured = Path(os.environ.get("BHT_PILOT_OUTPUT", "bht-phase2-pilot-output"))
    output_root = configured.resolve()
    if output_root == ROOT or ROOT not in output_root.parents or output_root.name != "bht-phase2-pilot-output":
        raise ValueError("BHT_PILOT_OUTPUT must be the dedicated bht-phase2-pilot-output folder inside the repo.")
    if output_root.exists():
        shutil.rmtree(output_root)
    output_root.mkdir(parents=True)
    report = {
        "schema_version": "1.0",
        "status": "running",
        "synthetic_fixture_only": True,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "logical_cpu_count": os.cpu_count(),
        "render_runtime": "remotion",
        "render_mode": "CPU/local Remotion",
        "gpu": {"availability": "not_checked", "nvenc_smoke": "not_checked"},
        "limitations": [
            "This pilot validates a synthetic fixture, not an actual BHT lecture.",
            "Human watch-through and academic review are not automated.",
        ],
    }
    try:
        fixture = ROOT / "examples" / "lessons" / "network-delay-routers.lesson.json"
        lesson = json.loads(fixture.read_text(encoding="utf-8"))
        # target_duration_seconds is content-only; QA separately accounts for
        # branding intro/outro and the one-second Remotion final-fade tail.
        lesson["target_duration_seconds"] = 15
        lesson["output_profile"] = "square_1_1"
        lesson["voice_mode"] = "silent"
        lesson["sections"][0]["estimated_duration_seconds"] = 15
        lesson["script_review"] = {
            "status": "approved", "reviewed_by": "CI synthetic pilot",
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "notes": "Synthetic fixture only; not a user lesson approval.",
        }
        lesson["calculation_review"] = {
            "status": "approved", "reviewed_by": "CI synthetic pilot",
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "notes": "Synthetic calculator acceptance fixture only.",
        }
        lesson_path = output_root / "lesson-input.json"
        _write(lesson_path, lesson)
        video = output_root / "network-delay-pilot.mp4"
        artifacts = output_root / "artifacts"
        ffmpeg_code, ffmpeg_info = _command(["ffmpeg", "-version"])
        if ffmpeg_code:
            raise RuntimeError("FFmpeg is required: " + ffmpeg_info)
        start = time.monotonic()
        prepared = prepare_pipeline(lesson_path, video, artifacts, render_runtime="remotion")
        rendered = render_prepared(prepared)
        elapsed = round(time.monotonic() - start, 2)
        qa = rendered["qa_report"]
        failed_checks = [
            item.get("name", "unknown") for item in qa.get("checks", [])
            if item.get("status") == "failed"
        ]
        unresolved_checks = [
            item.get("name", "unknown") for item in qa.get("checks", [])
            if item.get("status") != "passed"
        ]
        if qa.get("status") == "failed" or failed_checks or unresolved_checks:
            raise RuntimeError(
                "Synthetic render pilot requires every machine check to pass. "
                + json.dumps({
                    "qa_status": qa.get("status"),
                    "failed_checks": failed_checks,
                    "unresolved_checks": unresolved_checks,
                }, ensure_ascii=False)
            )
        export = create_export_bundle(artifacts, video)
        nvidia_code, nvidia_info = _command(
            ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"]
        )
        enc_code, encoders = _command(["ffmpeg", "-hide_banner", "-encoders"])
        gpu_status, gpu_encode = "unavailable", "skipped"
        if nvidia_code == 0 and enc_code == 0 and "h264_nvenc" in encoders:
            gpu_status = "detected"
            test_code, test_info = _command([
                "ffmpeg", "-hide_banner", "-f", "lavfi", "-i",
                "testsrc2=size=640x360:rate=30", "-t", "1", "-an",
                "-c:v", "h264_nvenc", "-f", "null", "-",
            ], timeout=60)
            gpu_encode = "passed" if test_code == 0 else "failed"
            if test_code:
                raise RuntimeError("NVIDIA/NVENC smoke test failed: " + test_info[-1000:])
        elif nvidia_code == 0:
            gpu_status = "detected_but_nvenc_unavailable"
        report.update({
            "status": "passed",
            "render_seconds": elapsed,
            "video_path": str(video),
            "video_bytes": video.stat().st_size,
            "machine_qa_status": qa.get("status"),
            "machine_checks_clear": not unresolved_checks,
            "unresolved_machine_checks": unresolved_checks,
            "machine_qa_checks": qa.get("checks"),
            "export_status": export["bundle"]["status"],
            "export_ready_for_publication": export["bundle"]["ready_for_publication"],
            "gpu": {
                "nvidia_smi_exit_code": nvidia_code,
                "nvidia_smi": nvidia_info,
                "availability": gpu_status,
                "nvenc_smoke": gpu_encode,
            },
        })
        (output_root / "pilot-report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        report["status"] = "failed"
        report["error"] = type(exc).__name__ + ": " + str(exc)
        _write(output_root / "pilot-report.json", report)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
