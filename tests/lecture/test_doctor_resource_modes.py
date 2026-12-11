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
