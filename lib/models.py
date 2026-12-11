"""Where local model files live, so no project file carries a machine path.

Set OPENMONTAGE_MODELS_DIR in .env to keep models on another drive. Files are
downloaded once from their official free source and never enter the repository.
"""

from __future__ import annotations

import ctypes
import hashlib
import os
import sys
import urllib.request
from pathlib import Path
from typing import Optional

from lib.env_loader import load_env

YUNET_URL = (
    "https://github.com/opencv/opencv_zoo/raw/main/models/"
    "face_detection_yunet/face_detection_yunet_2023mar.onnx"
)


def models_dir() -> Path:
    load_env()
    return Path(os.environ.get("OPENMONTAGE_MODELS_DIR") or Path.home() / ".openmontage" / "models")


WHISPER_REPOS = {"large-v3-turbo": "deepdml/faster-whisper-large-v3-turbo-ct2"}


def whisper_model(size: str = "small", *, download: bool = False) -> str:
    """Resolve a local faster-whisper model; network download requires explicit opt-in."""
    path = models_dir() / "Whisper" / f"faster-whisper-{size}"
    if not (path / "model.bin").is_file():
        if not download:
            raise FileNotFoundError(
                f"Chưa có Whisper model '{size}' tại {path}. "
                "Chạy 'python -m lecture doctor --download-models' để tải chủ động."
            )
        from huggingface_hub import snapshot_download

        snapshot_download(WHISPER_REPOS.get(size, f"Systran/faster-whisper-{size}"), local_dir=str(path))
    return str(path)


def face_model(*, download: bool = False) -> str:
    """Resolve the local face model; network download requires explicit opt-in."""
    path = models_dir() / "OpenCV" / YUNET_URL.rsplit("/", 1)[1]
    if not path.is_file():
        if not download:
            raise FileNotFoundError(
                f"Chưa có face model tại {path}. "
                "Chạy 'python -m lecture doctor --download-models' để tải chủ động."
            )
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".part")
        urllib.request.urlretrieve(YUNET_URL, partial)
        partial.replace(path)
    return str(path)


DENOISER = "https://github.com/Rikorose/DeepFilterNet/releases/download/v0.5.6/deep-filter-0.5.6-x86_64-pc-windows-msvc.exe"
DENOISER_SHA256 = "75e11fa16445f560cb6b021521ddb89e89270d13b83089705d98776f58fd7915"


def denoiser() -> Optional[str]:
    """DeepFilterNet command line tool (MIT/Apache-2.0). None where it has no build we use.

    LECTURE_DENOISER=ffmpeg skips the download and uses FFmpeg's simpler filter.
    """
    if sys.platform != "win32" or os.environ.get("LECTURE_DENOISER") == "ffmpeg":
        return None
    path = models_dir() / "DeepFilterNet" / DENOISER.rsplit("/", 1)[1]
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".part")
        urllib.request.urlretrieve(DENOISER, partial)
        if hashlib.sha256(partial.read_bytes()).hexdigest() != DENOISER_SHA256:
            partial.unlink()
            raise RuntimeError("Bộ lọc ồn tải về không đúng bản gốc. Chạy lại, hoặc đặt LECTURE_DENOISER=ffmpeg trong .env.")
        partial.replace(path)
    return str(path)


def piper_voice(name: str) -> Optional[str]:
    """Path of an installed Piper voice, or None."""
    for path in (models_dir() / "Piper").rglob(f"{name}.onnx"):
        return str(path)
    return None


def cuda_usable() -> bool:
    """True when the CUDA runtime faster-whisper needs can actually be loaded.

    A GPU without these libraries makes CTranslate2 fail, or hang, mid-job.
    """
    try:
        import ctranslate2

        if not ctranslate2.get_cuda_device_count():
            return False
        if sys.platform != "win32":
            ctypes.CDLL("libcublas.so.12")
            return True
        # The nvidia-cublas-cu12 package puts the DLLs where Windows never looks.
        for folder in {Path(p) / "nvidia" / "cublas" / "bin" for p in sys.path}:
            if folder.is_dir() and str(folder) not in os.environ["PATH"]:
                os.add_dll_directory(str(folder))
                os.environ["PATH"] = f"{folder}{os.pathsep}{os.environ['PATH']}"
        ctypes.WinDLL("cublas64_12.dll")
        return True
    except Exception:
        return False
