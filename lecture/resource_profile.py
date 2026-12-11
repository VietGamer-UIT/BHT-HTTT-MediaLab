"""Resource-aware execution profiles for the local lecture editor.

Profiles select a model/device/concurrency envelope; they never download a model
or probe a GPU. Explicit environment overrides take precedence.
"""
from __future__ import annotations

import os
from dataclasses import asdict, dataclass
from typing import Mapping


@dataclass(frozen=True)
class LectureResourceProfile:
    name: str
    whisper_size: str
    device: str
    cpu_threads: int
    chunk_seconds: int
    max_concurrency: int = 1


_PROFILES = {
    "low": {"whisper_size": "small", "device": "cpu", "cpu_threads": 2, "chunk_seconds": 180},
    "balanced": {"whisper_size": "medium", "device": "auto", "cpu_threads": 4, "chunk_seconds": 300},
    "quality": {"whisper_size": "large-v3-turbo", "device": "auto", "cpu_threads": 8, "chunk_seconds": 600},
}
_ALLOWED_MODELS = {"tiny", "base", "small", "medium", "large-v2", "large-v3", "large-v3-turbo"}


def resolve_profile(
    profile: str | None = None,
    environ: Mapping[str, str] | None = None,
) -> LectureResourceProfile:
    """Resolve a validated profile without importing CUDA or loading model weights."""
    env = os.environ if environ is None else environ
    name = (profile or env.get("LECTURE_PROFILE") or "quality").strip().casefold()
    if name not in _PROFILES:
        raise ValueError(f"LECTURE_PROFILE không hợp lệ: {name!r}. Chọn low, balanced hoặc quality.")

    selected = dict(_PROFILES[name])
    model = env.get("LECTURE_WHISPER_SIZE", selected["whisper_size"]).strip().casefold()
    if model not in _ALLOWED_MODELS:
        raise ValueError(f"LECTURE_WHISPER_SIZE không được hỗ trợ: {model!r}.")
    device = env.get("LECTURE_DEVICE", selected["device"]).strip().casefold()
    if device not in {"auto", "cpu"}:
        raise ValueError("LECTURE_DEVICE chỉ nhận auto hoặc cpu.")

    def positive_int(key: str, default: int, minimum: int, maximum: int) -> int:
        raw = env.get(key)
        try:
            value = default if raw in (None, "") else int(raw)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{key} phải là số nguyên.") from exc
        if not minimum <= value <= maximum:
            raise ValueError(f"{key} phải nằm trong khoảng {minimum}–{maximum}.")
        return value

    threads = positive_int("LECTURE_CPU_THREADS", int(selected["cpu_threads"]), 1, 64)
    chunk_seconds = positive_int("LECTURE_CHUNK_SECONDS", int(selected["chunk_seconds"]), 60, 900)
    return LectureResourceProfile(
        name=name,
        whisper_size=model,
        device=device,
        cpu_threads=threads,
        chunk_seconds=chunk_seconds,
        max_concurrency=1,
    )


def profile_manifest(profile: LectureResourceProfile) -> dict[str, object]:
    """JSON-safe settings; deliberately excludes absolute paths and secrets."""
    return asdict(profile)
