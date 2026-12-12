from __future__ import annotations

from pathlib import Path

import pytest

from lecture.__main__ import doctor


def _patch_doctor_dependencies(monkeypatch, tmp_path: Path) -> dict[str, list[str]]:
    import lib.branding
    import lib.models
    import lecture.render

    calls = {"whisper": [], "face": [], "denoiser": []}
    monkeypatch.setattr(lecture.render, "encoder", lambda: ["-c:v", "libx264"])
    monkeypatch.setattr(lib.branding, "load_brand", lambda: None)
    monkeypatch.setattr(lib.models, "models_dir", lambda: tmp_path)
    monkeypatch.setattr(lib.models, "whisper_model", lambda size, *, download=False: calls["whisper"].append(size) or str(tmp_path / "whisper"))
    monkeypatch.setattr(lib.models, "face_model", lambda *, download=False: calls["face"].append("download") or str(tmp_path / "face.onnx"))
    monkeypatch.setattr(lib.models, "denoiser", lambda: calls["denoiser"].append("download") or str(tmp_path / "denoiser.exe"))
    monkeypatch.setattr(lib.models, "cuda_usable", lambda: False)
    return calls


def test_doctor_does_not_download_models_by_default(monkeypatch, tmp_path, capsys):
    calls = _patch_doctor_dependencies(monkeypatch, tmp_path)

    assert doctor() == 0

    output = capsys.readouterr().out
    assert "[CẢNH BÁO] Model phiên âm" in output
    assert "[CẢNH BÁO] Model nhận diện mặt" in output
    assert calls == {"whisper": [], "face": [], "denoiser": []}


def test_doctor_downloads_models_only_with_explicit_opt_in(monkeypatch, tmp_path, capsys):
    calls = _patch_doctor_dependencies(monkeypatch, tmp_path)

    assert doctor(download_models=True) == 0

    capsys.readouterr()
    assert calls["whisper"]
    assert calls["face"] == ["download"]
    assert calls["denoiser"] == ["download"]


def test_missing_whisper_model_does_not_download(monkeypatch, tmp_path):
    import lib.models

    monkeypatch.setattr(lib.models, "models_dir", lambda: tmp_path)
    with pytest.raises(FileNotFoundError, match="doctor --download-models"):
        lib.models.whisper_model("small")


def test_missing_face_model_does_not_download(monkeypatch, tmp_path):
    import lib.models

    monkeypatch.setattr(lib.models, "models_dir", lambda: tmp_path)
    with pytest.raises(FileNotFoundError, match="doctor --download-models"):
        lib.models.face_model()


def test_doctor_json_reports_machine_preflight_without_local_paths(monkeypatch, tmp_path, capsys):
    import json
    import lecture.resources

    calls = _patch_doctor_dependencies(monkeypatch, tmp_path)
    monkeypatch.setattr(
        lecture.resources,
        "collect_resource_snapshot",
        lambda working_directory, *, selected_h264_encoder=None: {
            "schema_version": 1,
            "system": {
                "os": "Windows",
                "os_release": "11",
                "machine": "AMD64",
                "python_version": "3.11.0",
                "logical_cpu_count": 8,
            },
            "memory": {
                "status": "available",
                "total_bytes": 16 * 1024**3,
                "available_bytes": 8 * 1024**3,
            },
            "gpu": {"status": "not_detected", "devices": []},
            "storage": {"status": "available", "free_bytes": 20_000_000_000},
            "tools": {
                "ffmpeg_available": True,
                "ffprobe_available": True,
                "selected_h264_encoder": selected_h264_encoder,
            },
            "notes": [],
        },
    )

    assert doctor(as_json=True) == 0

    output = capsys.readouterr().out
    report = json.loads(output)
    assert report["system"]["logical_cpu_count"] == 8
    assert report["memory"]["total_bytes"] == 16 * 1024**3
    assert report["gpu"]["status"] == "not_detected"
    assert report["summary"]["ready_for_basic_preflight"] is True
    assert calls == {"whisper": [], "face": [], "denoiser": []}
    assert str(tmp_path) not in output


def test_memory_info_uses_posix_sysconf_without_extra_dependencies(monkeypatch):
    import lecture.resources

    monkeypatch.setattr(lecture.resources, "_windows_memory_info", lambda: None)
    monkeypatch.setattr(lecture.resources, "_linux_mem_available", lambda: None)
    values = {
        "SC_PAGE_SIZE": 4096,
        "SC_PHYS_PAGES": 100,
        "SC_AVPHYS_PAGES": 25,
    }
    monkeypatch.setattr(lecture.resources.os, "sysconf", lambda name: values[name])

    assert lecture.resources.memory_info() == {
        "status": "available",
        "total_bytes": 409_600,
        "available_bytes": 102_400,
    }


def test_memory_info_prefers_linux_mem_available(monkeypatch):
    import lecture.resources

    monkeypatch.setattr(lecture.resources, "_windows_memory_info", lambda: None)
    monkeypatch.setattr(lecture.resources, "_linux_mem_available", lambda: 300_000)
    values = {"SC_PAGE_SIZE": 4096, "SC_PHYS_PAGES": 100, "SC_AVPHYS_PAGES": 25}
    monkeypatch.setattr(lecture.resources.os, "sysconf", lambda name: values[name])

    assert lecture.resources.memory_info()["available_bytes"] == 300_000


def test_memory_info_keeps_total_when_available_is_unknown(monkeypatch):
    import lecture.resources

    monkeypatch.setattr(lecture.resources, "_windows_memory_info", lambda: None)
    monkeypatch.setattr(lecture.resources, "_linux_mem_available", lambda: None)
    values = {"SC_PAGE_SIZE": 4096, "SC_PHYS_PAGES": 100}  # macOS has no SC_AVPHYS_PAGES

    def sysconf(name):
        if name not in values:
            raise ValueError(name)
        return values[name]

    monkeypatch.setattr(lecture.resources.os, "sysconf", sysconf)

    assert lecture.resources.memory_info() == {
        "status": "partial",
        "total_bytes": 409_600,
        "available_bytes": None,
    }


def test_gpu_info_parses_nvidia_smi_without_installing_anything(monkeypatch):
    from types import SimpleNamespace
    import lecture.resources

    monkeypatch.setattr(lecture.resources.shutil, "which", lambda _: "nvidia-smi")
    monkeypatch.setattr(
        lecture.resources.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0,
            stdout="NVIDIA GeForce RTX 4060, 8192, 4096\n",
            stderr="",
        ),
    )

    result = lecture.resources.gpu_info()

    assert result["status"] == "detected"
    assert result["devices"] == [{
        "name": "NVIDIA GeForce RTX 4060",
        "memory_total_bytes": 8192 * 1024 * 1024,
        "memory_free_bytes": 4096 * 1024 * 1024,
    }]


def test_gpu_info_does_not_claim_no_gpu_when_nvidia_smi_is_missing(monkeypatch):
    import lecture.resources

    monkeypatch.setattr(lecture.resources.shutil, "which", lambda _: None)

    assert lecture.resources.gpu_info() == {
        "status": "not_detected",
        "devices": [],
    }
