"""Automatic editing of lecture recordings."""

import os
from pathlib import Path

# setup.ps1 puts FFmpeg and Node.js inside the repository when the machine has none.
for _tools in (Path(__file__).resolve().parent.parent / ".tools" / name for name in ("ffmpeg/bin", "node")):
    if _tools.is_dir():
        os.environ["PATH"] = f"{_tools}{os.pathsep}{os.environ.get('PATH', '')}"
