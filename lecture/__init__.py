"""Automatic editing of lecture recordings."""

import os
from pathlib import Path

# setup.ps1 puts FFmpeg inside the repository when the machine has none.
_tools = Path(__file__).resolve().parent.parent / ".tools" / "ffmpeg" / "bin"
if _tools.is_dir():
    os.environ["PATH"] = f"{_tools}{os.pathsep}{os.environ.get('PATH', '')}"
