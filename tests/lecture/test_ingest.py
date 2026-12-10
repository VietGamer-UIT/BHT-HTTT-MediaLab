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
    extract_script_text,
    is_document_path,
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
    (raw / "ghi-chu.txt").write_text("Thuật ngữ source footage và B-roll.", encoding="utf-8")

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

    assert {doc["name"] for doc in source["documents"]} == {"Kich-ban.docx", "ghi-chu.txt"}
    assert "source footage" in script["text"]
    assert "Thuật ngữ source footage và B-roll." in script["text"]
    assert "final.mp4" in by_name
    assert by_name["final.mp4"]["include_by_default"] is False
    assert "already-exported.mp4" not in by_name
    assert "renders/package/already-exported.mp4" in " ".join(source["skipped"])

    selected = [item["name"] for item in chosen(project)]
    assert selected == ["camera_01.mp4", "camera_02.mp4", "camera_03.mp4"]



def test_plain_text_markdown_html_and_rtf_documents(tmp_path):
    text = tmp_path / "script.txt"
    markdown = tmp_path / "lesson.md"
    html_file = tmp_path / "notes.html"
    rtf = tmp_path / "outline.rtf"
    text.write_text("Tập 1 – Editor và AI\\nSource footage, B-roll, jump cut.", encoding="utf-8")
    markdown.write_text("# Lesson\\n\\nKeep the term **motion graphics**.", encoding="utf-8")
    html_file.write_text("<h1>Slide notes</h1><p>Keep <b>timeline</b>.</p><script>alert(1)</script>", encoding="utf-8")
    rtf.write_text(r"{\rtf1\ansi Tập 2\par Giữ nguyên source footage.}", encoding="utf-8")

    assert "Source footage" in extract_script_text(text)
    assert "motion graphics" in extract_script_text(markdown)
    assert "timeline" in extract_script_text(html_file)
    assert "alert(1)" not in extract_script_text(html_file)
    assert "Tập 2" in extract_script_text(rtf)


def test_powerpoint_and_opendocument_text_extraction(tmp_path):
    pptx = tmp_path / "slides.pptx"
    odt = tmp_path / "script.odt"
    with zipfile.ZipFile(pptx, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "ppt/slides/slide1.xml",
            '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:t>Slide one</a:t></p:sld>'
        )
        archive.writestr(
            "ppt/slides/slide2.xml",
            '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:t>Slide two</a:t></p:sld>'
        )
    with zipfile.ZipFile(odt, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "content.xml",
            '<office:document-content '
            'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
            'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
            '<office:body><office:text><text:h>Lesson</text:h>'
            '<text:p>OpenDocument source script.</text:p></office:text></office:body></office:document-content>'
        )

    assert "Slide one" in extract_script_text(pptx)
    assert "Slide two" in extract_script_text(pptx)
    assert "OpenDocument source script." in extract_script_text(odt)


def test_pdf_without_text_layer_is_reported_not_misread(tmp_path):
    from pypdf import PdfWriter

    path = tmp_path / "scanned.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    with path.open("wb") as handle:
        writer.write(handle)

    with pytest.raises(ValueError, match="không tìm thấy văn bản"):
        extract_script_text(path)


def test_unsupported_legacy_office_file_is_explicitly_reported(tmp_path):
    path = tmp_path / "old-script.doc"
    path.write_bytes(b"legacy binary placeholder")

    with pytest.raises(ValueError, match="chưa hỗ trợ"):
        extract_script_text(path)
    assert is_document_path(path)


def test_media_inventory_ingests_multiple_script_formats_and_keeps_them_out_of_concat(tmp_path):
    source = tmp_path / "media-batch"
    source.mkdir()
    (source / "notes.txt").write_text("Video lesson about source footage.", encoding="utf-8")
    (source / "lesson.md").write_text("# Lesson\\nKeep B-roll.", encoding="utf-8")

    assert is_document_path(source / "notes.txt")
    assert is_document_path(source / "lesson.md")
    assert not is_document_path(source / "source.mp4")


@pytest.mark.skipif(not __import__("importlib").util.find_spec("pypdf"), reason="pypdf is not installed")
def test_pdf_with_text_layer_is_extracted(tmp_path):
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    path = tmp_path / "lesson.pdf"
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })
    font_ref = writer._add_object(font)
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font_ref})
    })
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 72 720 Td (source footage and B-roll) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    with path.open("wb") as handle:
        writer.write(handle)

    text = extract_script_text(path)

    assert "source footage and B-roll" in text
