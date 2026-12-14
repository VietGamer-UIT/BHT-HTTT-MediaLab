"""Automatic editing of lecture recordings."""

import os
from pathlib import Path

# setup.ps1 puts FFmpeg and Node.js inside the repository when the machine has none.
_root = Path(__file__).resolve().parent.parent / ".tools"
for _tools in (_root / name for name in ("ffmpeg/bin", "node", "tesseract")):
    if _tools.is_dir():
        os.environ["PATH"] = f"{_tools}{os.pathsep}{os.environ.get('PATH', '')}"
# Tesseract from setup.ps1 keeps its language files (Vietnamese included) next to it.
if (_root / "tesseract" / "tessdata").is_dir() and not os.environ.get("TESSDATA_PREFIX"):
    os.environ["TESSDATA_PREFIX"] = str(_root / "tesseract" / "tessdata")
