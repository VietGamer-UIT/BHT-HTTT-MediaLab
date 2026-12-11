"""Synthetic local-media regressions for Phase 5 orientation and slide safety.

The fixture files are generated during the test run. No classroom footage or
personal recordings are stored in the repository.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from lecture import join, stages
from lecture.project import Project


pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg is not installed")


def _synthetic_clip(path: Path, *, size: str, seconds: float) -> None:
    filters = (
        "drawbox=x=0:y=0:w=30:h=ih:color=green:t=fill,"
        "drawbox=x=iw-30:y=0:w=30:h=ih:color=blue:t=fill"
    )
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"color=c=red:s={size}:r=25:d={seconds}",
            "-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={seconds}",
            "-vf", filters, "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", str(path),
        ],
        check=True, capture_output=True, text=True,
    )


def test_mixed_synthetic_slide_recording_is_padded_without_cropping_source_edges(tmp_path, monkeypatch):
    incoming = tmp_path / "synthetic-lecture"
    incoming.mkdir()
    _synthetic_clip(incoming / "01-portrait.mp4", size="360x640", seconds=2.5)
    _synthetic_clip(incoming / "02-landscape.mp4", size="640x360", seconds=1.5)
    _synthetic_clip(incoming / "03-square.mp4", size="400x400", seconds=1.0)

    monkeypatch.setattr("lecture.project.PROJECTS_DIR", tmp_path / "projects")
    project = Project.create(incoming)
    source = project.load("source")
    assert len(source["items"]) == 3
    items = source["items"]
    order = [{"id": item["id"], "enabled": True} for item in items]
    project.save("options", stages.clean(project, "options", {
        "workflow": "lecture", "type": "slides", "output_ratio": "auto",
        "consent": True, "same_session_confirmed": True, "order": order,
    }))

    join.join(project, lambda _: None)
    joined = project.load("source")
    profile = joined["output_profile"]
    assert profile["selected_profile"] == "vertical"
    assert (joined["width"], joined["height"]) == (1080, 1920)
    assert profile["duration_by_orientation"]["portrait"] > profile["duration_by_orientation"]["landscape"]
    assert profile["padding_required"] is True
    assert profile["layout_policy"] == "fit_pad_no_crop"
    assert {row["orientation"] for row in profile["source_layouts"]} == {"portrait", "landscape", "square"}

    # The landscape segment starts after the 2.5 s portrait segment. Edge bars
    # prove it was fitted into the vertical canvas instead of center-cropped.
    raw = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", "3.0",
            "-i", str(project.source), "-frames:v", "1", "-f", "rawvideo",
            "-pix_fmt", "rgb24", "-",
        ],
        check=True, capture_output=True,
    ).stdout
    frame = np.frombuffer(raw, dtype=np.uint8).reshape(1920, 1080, 3)
    assert frame[100, 540].max() < 30  # letterbox area
    left, right = frame[960, 10], frame[960, 1069]
    assert left[1] > left[0] + 40 and left[1] > left[2] + 40
    assert right[2] > right[0] + 40 and right[2] > right[1] + 40
