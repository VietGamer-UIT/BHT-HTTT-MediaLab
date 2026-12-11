from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from lecture.job_manifest import new_manifest, safe_artifact_path, save_manifest, validate_manifest
from lecture.media_inspection import classify_input, inspect_input
from lecture.media_pipeline import _transcribe_child, run_media_job, write_subtitles


def test_classify_supported_inputs():
    assert classify_input(Path("camera.MP4")) == "video"
    assert classify_input(Path("mic.m4a")) == "audio"
    assert classify_input(Path("logo.webp")) == "image"
    assert classify_input(Path("slides.pptx")) == "document"
    assert classify_input(Path("unknown.bin")) == "unsupported"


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


@pytest.mark.parametrize("start,end", [(float("nan"), 1.0), (0.0, float("inf")), (-1.0, 1.0), (2.0, 1.0)])
def test_subtitle_rejects_invalid_or_non_finite_timing(tmp_path, start, end):
    with pytest.raises(ValueError):
        write_subtitles([{"start": start, "end": end, "text": "invalid"}], tmp_path / "x.srt", fmt="srt")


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


def test_job_dir_must_be_a_directory(tmp_path):
    job_file = tmp_path / "not-a-directory"
    job_file.write_text("keep", encoding="utf-8")
    with pytest.raises(FileExistsError):
        run_media_job([job_file], job_file)


def test_ffprobe_timeout_is_reported_without_raising(tmp_path, monkeypatch):
    import lecture.media_inspection as inspection

    media = tmp_path / "timeout.mp4"
    media.write_bytes(b"not empty")

    def timeout_probe(path, timeout):
        raise subprocess.TimeoutExpired("ffprobe", timeout)

    monkeypatch.setattr(inspection, "_ffprobe", timeout_probe)
    result = inspection.inspect_input(media, timeout=0.01)
    assert result["status"] == "error"
    assert any("timed out" in error for error in result["errors"])


def test_transcription_worker_passes_language_script_and_diarization(tmp_path, monkeypatch):
    import lecture.media_pipeline as pipeline

    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["payload"] = json.loads(kwargs["input"])
        return subprocess.CompletedProcess(command, 0, stdout=json.dumps({
            "success": True,
            "data": {"segments": [{"start": 0.0, "end": 1.0, "text": "Xin chào"}]},
            "error": None,
        }), stderr="")

    monkeypatch.setattr(pipeline.subprocess, "run", fake_run)
    result = _transcribe_child(
        tmp_path / "audio.wav", tmp_path / "worker", 5.0,
        "vi", "Xin chào BHT", True,
    )
    assert captured["payload"]["language"] == "vi"
    assert captured["payload"]["script_text"] == "Xin chào BHT"
    assert captured["payload"]["diarize"] is True
    assert result["segments"][0]["text"] == "Xin chào"


def test_transcription_worker_timeout_propagates(tmp_path, monkeypatch):
    import lecture.media_pipeline as pipeline

    def timeout_run(*args, **kwargs):
        raise subprocess.TimeoutExpired("python", kwargs["timeout"])

    monkeypatch.setattr(pipeline.subprocess, "run", timeout_run)
    with pytest.raises(subprocess.TimeoutExpired):
        _transcribe_child(tmp_path / "audio.wav", tmp_path / "worker", 0.01, "vi")



def test_relative_input_is_resolved_before_transcription(tmp_path, monkeypatch):
    import lecture.media_pipeline as pipeline

    monkeypatch.chdir(tmp_path)
    audio = tmp_path / "relative.wav"
    audio.write_bytes(b"audio placeholder")
    seen = {}

    def fake_inspect(path, timeout):
        seen["inspected_path"] = path
        return {
            "path": str(path), "kind": "audio", "status": "ok",
            "metadata": {"audio_streams": 1}, "warnings": [], "errors": [],
        }

    def fake_transcribe(source, output_dir, timeout, language, script_text="", diarize=False):
        seen["worker_source"] = source
        return {"segments": [{"start": 0.0, "end": 1.0, "text": "Xin chào"}]}

    monkeypatch.setattr(pipeline, "inspect_input", fake_inspect)
    monkeypatch.setattr(pipeline, "_transcribe_child", fake_transcribe)
    monkeypatch.setattr(pipeline, "_has_faster_whisper", lambda: True)
    manifest = run_media_job(["relative.wav"], tmp_path / "job", transcribe=True)

    assert seen["inspected_path"] == audio.resolve()
    assert seen["worker_source"] == audio.resolve()
    assert manifest["transcription"]["status"] == "completed"
    assert (tmp_path / "job" / "transcripts" / "000-relative.srt").is_file()



def test_transcription_dependency_is_checked_before_worker(tmp_path, monkeypatch):
    import lecture.media_pipeline as pipeline

    audio = tmp_path / "audio.wav"
    audio.write_bytes(b"audio placeholder")
    called = {"worker": False}

    def fake_inspect(path, timeout):
        return {
            "path": str(path), "kind": "audio", "status": "ok",
            "metadata": {"audio_streams": 1}, "warnings": [], "errors": [],
        }

    def fake_transcribe(*args, **kwargs):
        called["worker"] = True
        raise AssertionError("worker must not run without faster-whisper")

    monkeypatch.setattr(pipeline, "inspect_input", fake_inspect)
    monkeypatch.setattr(pipeline, "_transcribe_child", fake_transcribe)
    monkeypatch.setattr(pipeline, "_has_faster_whisper", lambda: False)

    manifest = run_media_job([audio], tmp_path / "job", transcribe=True)
    assert not called["worker"]
    assert manifest["transcription"]["status"] == "failed"
    assert manifest["status"] == "partial"
    assert any("faster-whisper is not installed" in item["message"] for item in manifest["errors"])


def test_document_only_batch_skips_transcription_without_asr_dependency(tmp_path, monkeypatch):
    import lecture.media_pipeline as pipeline

    document = tmp_path / "notes.txt"
    document.write_text("Nội dung tiếng Việt", encoding="utf-8")
    monkeypatch.setattr(pipeline, "_has_faster_whisper", lambda: False)

    manifest = run_media_job([document], tmp_path / "job", transcribe=True)
    assert manifest["status"] == "completed"
    assert manifest["transcription"]["status"] == "skipped"
    assert not manifest["errors"]



def test_missing_ffprobe_is_reported_per_input(tmp_path, monkeypatch):
    import lecture.media_inspection as inspection

    media = tmp_path / "camera.mp4"
    media.write_bytes(b"not empty")
    monkeypatch.setattr(inspection.shutil, "which", lambda name: None)
    result = inspection.inspect_input(media)
    assert result["status"] == "error"
    assert any("ffprobe is not installed" in error for error in result["errors"])


def test_pdf_without_pypdf_is_a_warning_not_a_crash(tmp_path, monkeypatch):
    import builtins
    import lecture.media_inspection as inspection

    pdf = tmp_path / "scan.pdf"
    pdf.write_bytes(b"%PDF-1.4 placeholder")
    original_import = builtins.__import__

    def import_without_pypdf(name, *args, **kwargs):
        if name == "pypdf":
            raise ImportError("pypdf intentionally unavailable in this test")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", import_without_pypdf)
    result = inspection.inspect_input(pdf)
    assert result["status"] == "ok"
    assert result["metadata"]["has_text_layer"] is None
    assert any("pypdf is unavailable" in warning for warning in result["warnings"])


def test_scanned_pdf_reports_missing_text_layer_without_ocr(tmp_path):
    pytest.importorskip("pypdf")
    from pypdf import PdfWriter
    import lecture.media_inspection as inspection

    pdf = tmp_path / "scan.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=300, height=400)
    with pdf.open("wb") as handle:
        writer.write(handle)

    result = inspection.inspect_input(pdf)
    assert result["status"] == "ok"
    assert result["metadata"]["has_text_layer"] is False
    assert any("OCR is not enabled" in warning for warning in result["warnings"])


@pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="FFmpeg tools unavailable")
def test_video_container_without_video_stream_is_reported(tmp_path):
    audio_only = tmp_path / "audio-only.mp4"
    subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
        "sine=frequency=440:duration=1", "-vn", "-c:a", "aac", str(audio_only)
    ], check=True)
    result = inspect_input(audio_only)
    assert result["status"] == "ok"
    assert result["metadata"]["video_streams"] == 0
    assert result["metadata"]["audio_streams"] == 1
    assert any("No video stream" in warning for warning in result["warnings"])



def test_artifact_path_rejects_symlink_escape(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    job = tmp_path / "job"
    job.mkdir()
    link = job / "linked"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable on this platform")
    with pytest.raises(ValueError):
        safe_artifact_path(job, "linked/escape.txt")



def test_manifest_path_validation_is_independent_of_current_directory(tmp_path, monkeypatch):
    outside = tmp_path / "outside"
    outside.mkdir()
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    try:
        (workspace / "documents").symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable on this platform")

    manifest = new_manifest([])
    manifest["artifacts"] = [{"path": "documents/transcript.txt", "type": "document_text"}]
    monkeypatch.chdir(workspace)
    validate_manifest(manifest)



def test_save_manifest_rejects_symlink_artifact_escape(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    job = tmp_path / "job"
    job.mkdir()
    try:
        (job / "linked").symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable on this platform")

    manifest = new_manifest([])
    manifest["artifacts"] = [{"path": "linked/escape.txt", "type": "subtitle"}]
    with pytest.raises(ValueError):
        save_manifest(job, manifest)
    assert not (job / "manifest.json").exists()
