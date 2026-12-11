from lecture.resource_profile import resolve_profile


def test_low_profile_is_cpu_first_and_uses_smaller_chunks():
    profile = resolve_profile("low", environ={})

    assert profile.name == "low"
    assert profile.whisper_size == "small"
    assert profile.device == "cpu"
    assert profile.cpu_threads == 2
    assert profile.chunk_seconds == 180
    assert profile.max_concurrency == 1


def test_quality_profile_preserves_current_vietnamese_asr_default():
    profile = resolve_profile("quality", environ={})

    assert profile.whisper_size == "large-v3-turbo"
    assert profile.device == "auto"


def test_explicit_environment_overrides_take_precedence():
    profile = resolve_profile(
        "low",
        environ={
            "LECTURE_WHISPER_SIZE": "medium",
            "LECTURE_DEVICE": "auto",
            "LECTURE_CPU_THREADS": "6",
            "LECTURE_CHUNK_SECONDS": "240",
        },
    )

    assert profile.whisper_size == "medium"
    assert profile.device == "auto"
    assert profile.cpu_threads == 6
    assert profile.chunk_seconds == 240


def test_invalid_resource_configuration_fails_closed():
    import pytest

    with pytest.raises(ValueError, match="LECTURE_DEVICE"):
        resolve_profile("quality", environ={"LECTURE_DEVICE": "cuda"})
    with pytest.raises(ValueError, match="LECTURE_CPU_THREADS"):
        resolve_profile("low", environ={"LECTURE_CPU_THREADS": "0"})
    with pytest.raises(ValueError, match="LECTURE_WHISPER_SIZE"):
        resolve_profile("low", environ={"LECTURE_WHISPER_SIZE": "untrusted-model"})

from types import SimpleNamespace

from tools.analysis.transcriber import Transcriber


def test_transcriber_uses_explicit_local_model_and_cpu_profile(tmp_path, monkeypatch):
    import sys
    import types

    audio = tmp_path / "audio.wav"
    audio.write_bytes(b"local-test-audio")
    model_dir = tmp_path / "models" / "faster-whisper-small"
    model_dir.mkdir(parents=True)

    seen = {}

    class FakeWhisperModel:
        def __init__(self, model_ref, *, device, compute_type, cpu_threads):
            seen.update({
                "model_ref": model_ref,
                "device": device,
                "compute_type": compute_type,
                "cpu_threads": cpu_threads,
            })

        def transcribe(self, path, **kwargs):
            return iter([]), SimpleNamespace(language="vi", duration=1.0)

    monkeypatch.setitem(sys.modules, "faster_whisper", types.SimpleNamespace(WhisperModel=FakeWhisperModel))

    result = Transcriber().execute({
        "input_path": str(audio),
        "model_size": "small",
        "model_path": str(model_dir),
        "language": "vi",
        "device": "cpu",
        "cpu_threads": 2,
    })

    assert result.success is True
    assert seen == {
        "model_ref": str(model_dir),
        "device": "cpu",
        "compute_type": "int8",
        "cpu_threads": 2,
    }
    assert result.data["device_mode"] == "cpu"
    assert result.data["model_path"] == str(model_dir)
