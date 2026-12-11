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
