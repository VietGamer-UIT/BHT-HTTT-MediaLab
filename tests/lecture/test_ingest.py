"""Regression tests for local media and DOCX ingestion."""

from __future__ import annotations

import shutil
import subprocess
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import pytest

from lecture.ingest import (
    apply_batch_classification,
    classify_media,
    extract_docx_text,
    inventory_signature,
    is_generated_output_path,
)
from lecture.project import Project
from lecture.join import chosen


def make_docx(path: Path) -> None:
    document = f"""<?xml version="1.0" encoding="UTF-8"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p><w:r><w:t>{escape("Tập 1 – Editor và AI")}</w:t></w:r></w:p>
    <w:p><w:r><w:t>{escape("Giữ nguyên thuật ngữ source footage và jump cut.")}</w:t></w:r></w:p>
    <w:tbl><w:tr>
      <w:tc><w:p><w:r><w:t>Hook</w:t></w:r></w:p></w:tc>
      <w:tc><w:p><w:r><w:t>AI không cướp job editor.</w:t></w:r></w:p></w:tc>
    </w:tr></w:tbl>
    <w:sectPr/>
  </w:body>
</w:document>"""
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", document)


def test_docx_extraction_reads_paragraphs_and_table_cells(tmp_path):
    path = tmp_path / "Kich-ban.docx"
    make_docx(path)

    text = extract_docx_text(path)

    assert "Tập 1 – Editor và AI" in text
    assert "source footage và jump cut" in text
    assert "Hook | AI không cướp job editor." in text


def test_docx_extraction_rejects_invalid_or_image_only_documents(tmp_path):
    invalid = tmp_path / "broken.docx"
    invalid.write_bytes(b"not a zip")
    image_only = tmp_path / "image-only.docx"
    with zipfile.ZipFile(image_only, "w") as archive:
        archive.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:sectPr/></w:body></w:document>')

    with pytest.raises(ValueError, match="hỏng"):
        extract_docx_text(invalid)
    with pytest.raises(ValueError, match="Không tìm thấy văn bản"):
        extract_docx_text(image_only)


def test_generated_output_folders_are_excluded_but_raw_clips_are_not():
    assert is_generated_output_path("renders/package/clips/short.mp4")
    assert is_generated_output_path("exports/final/video.mp4")
    assert not is_generated_output_path("camera/day-1/clip-01.mp4")


def test_filename_classification_is_explainable_and_reversible():
    raw = classify_media("camera_01.mp4", kind="video", width=1080, height=1920)
    output = classify_media("k1.mp4", kind="video", width=1080, height=1920)

    assert raw["role"] == "source_candidate"
    assert raw["include_by_default"] is True
    assert raw["orientation"] == "portrait"
    assert output["role"] == "possible_export"
    assert output["include_by_default"] is False
    assert "bật lại" in output["classification_reason"]


def test_long_orientation_outlier_is_flagged_not_deleted():
    items = [
        {"kind": "video", "orientation": "portrait", "seconds": 60, "role": "source_candidate",
         "include_by_default": True},
        {"kind": "video", "orientation": "portrait", "seconds": 65, "role": "source_candidate",
         "include_by_default": True},
        {"kind": "video", "orientation": "portrait", "seconds": 70, "role": "source_candidate",
         "include_by_default": True},
        {"kind": "video", "orientation": "landscape", "seconds": 500, "role": "source_candidate",
         "include_by_default": True},
    ]

    apply_batch_classification(items)

    assert items[-1]["role"] == "possible_compilation"
    assert items[-1]["include_by_default"] is False
    assert len(items) == 4  # candidate remains available for a deliberate manual selection


def test_inventory_signature_changes_when_script_file_changes(tmp_path):
    script = tmp_path / "script.docx"
    make_docx(script)
    first = {"name": "script.docx", "bytes": script.stat().st_size, "mtime_ns": script.stat().st_mtime_ns}
    signature_a = inventory_signature([first])

    script.write_bytes(script.read_bytes() + b" ")
    second = {"name": "script.docx", "bytes": script.stat().st_size, "mtime_ns": script.stat().st_mtime_ns}
    signature_b = inventory_signature([second])

    assert signature_a != signature_b


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")
def test_project_ingests_docx_and_defaults_suspected_exports_off(tmp_path, monkeypatch):
    raw = tmp_path / "BHT source"
    raw.mkdir()
    (raw / "renders" / "package").mkdir(parents=True)
    make_docx(raw / "Kich-ban.docx")

    def video(path: Path, color: str, size: str, duration: int) -> None:
        subprocess.run([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
            f"color=c={color}:s={size}:r=15:d={duration}",
            "-f", "lavfi", "-i", f"sine=440:d={duration}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path),
        ], check=True)

    video(raw / "camera_01.mp4", "red", "360x640", 3)
    video(raw / "camera_02.mp4", "blue", "360x640", 3)
    video(raw / "camera_03.mp4", "green", "360x640", 3)
    video(raw / "final.mp4", "black", "640x360", 12)
    video(raw / "renders" / "package" / "already-exported.mp4", "white", "640x360", 2)

    monkeypatch.setattr("lecture.project.PROJECTS_DIR", tmp_path / "projects")
    project = Project.create(raw)

    source = project.load("source")
    script = project.load("script")
    by_name = {item["name"]: item for item in source["items"]}

    assert "Kich-ban.docx" in [doc["name"] for doc in source["documents"]]
    assert "source footage" in script["text"]
    assert "final.mp4" in by_name
    assert by_name["final.mp4"]["include_by_default"] is False
    assert "already-exported.mp4" not in by_name
    assert "renders/package/already-exported.mp4" in " ".join(source["skipped"])

    selected = [item["name"] for item in chosen(project)]
    assert selected == ["camera_01.mp4", "camera_02.mp4", "camera_03.mp4"]
