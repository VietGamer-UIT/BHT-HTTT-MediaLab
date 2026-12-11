from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from lecture.job_manifest import new_manifest, safe_artifact_path, save_manifest, validate_manifest
from lecture.media_inspection import classify_input, inspect_input
from lecture.media_pipeline import run_media_job, write_subtitles


@pytest.mark.parametrize(("name", "kind"), [
    ("camera.mp4", "video"), ("camera.mov", "video"),
    ("camera.mkv", "video"), ("camera.webm", "video"),
    ("mic.wav", "audio"), ("mic.mp3", "audio"), ("mic.m4a", "audio"),
    ("logo.png", "image"), ("logo.jpg", "image"),
    ("logo.jpeg", "image"), ("logo.webp", "image"),
    ("slides.pptx", "document"), ("notes.pdf", "document"),
    ("script.docx", "document"), ("notes.txt", "document"),
    ("notes.md", "document"), ("captions.srt", "document"),
    ("captions.vtt", "document"), ("unknown.bin", "unsupported"),
])
def test_classify_supported_inputs(name, kind):
    assert classify_input(Path(name)) == kind


@pytest.mark.parametrize("name,data", [("empty.mp4", b""), ("broken.mp4", b"not media")])
def test_empty_and_corrupt_media_are_reported(tmp_path, name, data):
    path = tmp_path / name
    path.write_bytes(data)
    result = inspect_input(path)
    assert result["status"] == "error"
    assert result["errors"]


def test_missing_input_does_not_raise(tmp_path):
    result = inspect_input(tmp_path / "missing.wav")
    assert result["status"] == "error"


def test_subtitle_utf8_keeps_vietnamese(tmp_path):
    segments = [{"start": 0.0, "end": 1.2, "text": "Xin chào Việt Nam – xử lý tiếng Việt."}]
    srt, vtt = tmp_path / "vi.srt", tmp_path / "vi.vtt"
    write_subtitles(segments, srt, fmt="srt")
    write_subtitles(segments, vtt, fmt="vtt")
    assert "Việt Nam" in srt.read_text(encoding="utf-8-sig")
    assert "tiếng Việt" in vtt.read_text(encoding="utf-8")


def test_subtitle_rejects_invalid_timing(tmp_path):
    with pytest.raises(ValueError):
        write_subtitles([{"start": 2, "end": 1, "text": "bad"}], tmp_path / "x.srt", fmt="srt")


def test_manifest_validation_and_atomic_save(tmp_path):
    data = new_manifest(["input.mp4"])
    validate_manifest(data)
    path = save_manifest(tmp_path / "job", data)
    assert json.loads(path.read_text(encoding="utf-8"))["job_id"] == data["job_id"]


@pytest.mark.parametrize("candidate", ["../outside.txt", "/tmp/outside.txt", "nested/../../escape", "C:/outside.txt"])
def test_artifact_path_traversal_is_rejected(tmp_path, candidate):
    with pytest.raises(ValueError):
        safe_artifact_path(tmp_path / "job", candidate)


def test_manifest_rejects_traversal_artifact(tmp_path):
    data = new_manifest([])
    data["artifacts"] = [{"path": "../secret", "type": "subtitle"}]
    with pytest.raises(ValueError):
        validate_manifest(data)


@pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="FFmpeg tools unavailable")
def test_ffmpeg_metadata_and_missing_audio(tmp_path):
    video = tmp_path / "video.mp4"
    subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
        "color=c=blue:s=320x240:r=25:d=1", "-an", "-c:v", "mpeg4", str(video)
    ], check=True)
    result = inspect_input(video)
    assert result["status"] == "ok"
    assert result["metadata"]["width"] == 320
    assert result["metadata"]["height"] == 240
    assert result["metadata"]["video_streams"] == 1
    assert result["metadata"]["audio_streams"] == 0
    assert any("No audio" in warning for warning in result["warnings"])


def test_multi_input_failure_isolated_and_manifest_saved(tmp_path):
    good = tmp_path / "notes.txt"
    good.write_text("Xin chào", encoding="utf-8")
    bad = tmp_path / "bad.mp4"
    bad.write_bytes(b"bad")
    manifest = run_media_job([good, bad], tmp_path / "job")
    assert manifest["status"] == "partial"
    assert len(manifest["inspection"]["results"]) == 2
    assert (tmp_path / "job" / "manifest.json").is_file()
    assert (tmp_path / "job" / "documents" / "000-notes.txt").read_text(encoding="utf-8") == "Xin chào"
    assert any(item["type"] == "document_text" for item in manifest["artifacts"])


def test_job_refuses_to_overwrite_existing_directory(tmp_path):
    job = tmp_path / "existing"
    job.mkdir()
    marker = job / "keep.txt"
    marker.write_text("preserve", encoding="utf-8")
    with pytest.raises(FileExistsError):
        run_media_job([marker], job)
    assert marker.read_text(encoding="utf-8") == "preserve"


def test_ffprobe_timeout_is_reported_without_raising(tmp_path, monkeypatch):
    import subprocess
    import lecture.media_inspection as inspection

    media = tmp_path / "timeout.mp4"
    media.write_bytes(b"not empty")
    def timeout_probe(path, timeout):
        raise subprocess.TimeoutExpired("ffprobe", timeout)
    monkeypatch.setattr(inspection, "_ffprobe", timeout_probe)
    result = inspection.inspect_input(media, timeout=0.01)
    assert result["status"] == "error"
    assert any("timed out" in error for error in result["errors"])
