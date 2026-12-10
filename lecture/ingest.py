"""Local-first ingestion helpers for BHT lecture and social-video projects.

This module deliberately uses deterministic filesystem/metadata signals. It does
not claim to understand a video's meaning; uncertain files remain visible for
human review and can always be re-enabled at the ingest gate.
"""

from __future__ import annotations

import hashlib
import json
import re
import statistics
import unicodedata
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any
from xml.etree import ElementTree as ET

INGEST_SCHEMA_VERSION = 2
MAX_DOCX_XML_BYTES = 8 * 1024 * 1024
MAX_DOCX_TEXT_CHARS = 1_000_000

WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = f"{{{WORD_NS}}}"
DOCX_BODY = "word/document.xml"

# Never recurse into generated workspaces when a user drops a parent folder.
GENERATED_DIRS = {
    ".git", ".venv", "venv", "__pycache__", "node_modules",
    "render", "renders", "export", "exports", "package", "packages",
    "output", "outputs", "deliverable", "deliverables", "cache", "temp", "tmp",
}
EXPORT_NAME = re.compile(
    r"(?:^|[._\-\s])(?:final|render(?:ed)?|export(?:ed)?|merged|joined|"
    r"concat(?:enated)?|compiled|montage|highlight(?:s)?|shorts?|reels?|clip|k[0-9]+)"
    r"(?=$|[._\-\s])",
    re.IGNORECASE,
)


def is_generated_output_path(relative_name: str) -> bool:
    """Whether a file is inside a directory that conventionally stores exports."""
    parts = PurePosixPath(relative_name.replace("\\", "/")).parts
    return any(part.casefold() in GENERATED_DIRS for part in parts[:-1])


def classify_media(
    relative_name: str,
    *,
    kind: str,
    width: int,
    height: int,
) -> dict[str, Any]:
    """Return a conservative, explainable classification for one media asset."""
    path = PurePosixPath(relative_name.replace("\\", "/"))
    stem = path.stem
    suspect = bool(EXPORT_NAME.search(stem))
    ratio = width / max(height, 1)
    orientation = "portrait" if ratio < 0.92 else "landscape" if ratio > 1.08 else "square"

    if suspect:
        return {
            "role": "possible_export",
            "include_by_default": False,
            "classification_label": "Có thể là clip/bản đã xuất",
            "classification_reason": (
                "Tên file có dấu hiệu final, render, export, clip hoặc short. "
                "Đang tắt mặc định để tránh ghép lại thành phẩm; bạn có thể bật lại."
            ),
            "orientation": orientation,
        }

    return {
        "role": "source_candidate",
        "include_by_default": True,
        "classification_label": "Nguồn cần kiểm tra",
        "classification_reason": (
            "Chưa thấy dấu hiệu đây là bản xuất. Hãy xem thumbnail và thứ tự trước khi duyệt."
        ),
        "orientation": orientation,
    }


def apply_batch_classification(items: list[dict[str, Any]]) -> None:
    """Flag a likely long-form export mixed into a batch of shorter source clips.

    A landscape/portrait outlier is only auto-disabled when the batch has at least
    three videos and that outlier is at least 3x the median duration (and >= 180s).
    The file stays visible and can be explicitly re-enabled by the user.
    """
    videos = [item for item in items if item.get("kind") == "video"]
    if len(videos) < 3:
        return

    orientations = [item.get("orientation") for item in videos]
    dominant = max(set(orientations), key=orientations.count)
    if orientations.count(dominant) / len(orientations) < 0.7:
        return

    median_duration = statistics.median(float(item["seconds"]) for item in videos)
    threshold = max(180.0, median_duration * 3.0)
    for item in videos:
        if item.get("orientation") != dominant and float(item["seconds"]) >= threshold:
            item.update({
                "role": "possible_compilation",
                "include_by_default": False,
                "classification_label": "Có thể là video ghép/xuất",
                "classification_reason": (
                    "Tỷ lệ khung hình khác phần lớn file nguồn và thời lượng dài hơn "
                    "ít nhất 3 lần trung vị của nhóm. Đang tắt mặc định để tránh lồng "
                    "một bản thành phẩm vào footage nguồn; có thể bật lại nếu đây là nguồn thật."
                ),
            })


def _paragraph_text(node: ET.Element) -> str:
    pieces: list[str] = []
    for child in node.iter():
        if child.tag == f"{W}t":
            pieces.append(child.text or "")
        elif child.tag == f"{W}tab":
            pieces.append("\t")
        elif child.tag in (f"{W}br", f"{W}cr"):
            pieces.append("\n")
    return "".join(pieces).strip()


def extract_docx_text(path: Path) -> str:
    """Extract paragraphs and table cells from a .docx without extracting files."""
    path = Path(path)
    if path.suffix.casefold() != ".docx":
        raise ValueError(f"Không phải file DOCX: {path.name}")

    try:
        with zipfile.ZipFile(path) as archive:
            try:
                info = archive.getinfo(DOCX_BODY)
            except KeyError as exc:
                raise ValueError("DOCX không có word/document.xml.") from exc

            if info.file_size > MAX_DOCX_XML_BYTES:
                raise ValueError("Nội dung DOCX quá lớn để đọc an toàn (tối đa 8 MB XML).")
            if info.compress_size and info.file_size / info.compress_size > 250:
                raise ValueError("DOCX có tỷ lệ nén bất thường; đã từ chối đọc.")
            xml = archive.read(info)
    except (zipfile.BadZipFile, OSError) as exc:
        raise ValueError("File DOCX bị hỏng hoặc không phải gói Word hợp lệ.") from exc

    try:
        root = ET.fromstring(xml)
    except ET.ParseError as exc:
        raise ValueError("Không đọc được cấu trúc Word trong DOCX.") from exc

    body = root.find(f".//{W}body")
    if body is None:
        raise ValueError("DOCX không có nội dung tài liệu.")

    blocks: list[str] = []
    for block in list(body):
        if block.tag == f"{W}p":
            paragraph = _paragraph_text(block)
            if paragraph:
                blocks.append(paragraph)
        elif block.tag == f"{W}tbl":
            for row in block.findall(f"./{W}tr"):
                cells: list[str] = []
                for cell in row.findall(f"./{W}tc"):
                    paragraphs = [
                        text for text in (_paragraph_text(p) for p in cell.findall(f".//{W}p"))
                        if text
                    ]
                    cells.append("\n".join(paragraphs))
                if any(cells):
                    blocks.append(" | ".join(cells))

    text = unicodedata.normalize("NFC", "\n".join(blocks)).strip()
    if not text:
        raise ValueError("Không tìm thấy văn bản trong DOCX (có thể tài liệu chỉ chứa hình ảnh).")
    if len(text) > MAX_DOCX_TEXT_CHARS:
        raise ValueError("Văn bản DOCX vượt giới hạn 1.000.000 ký tự.")
    return text


def inventory_signature(entries: list[dict[str, Any]]) -> str:
    """Stable signature for supported media and script documents in the input folder."""
    payload = [
        (str(entry["name"]), int(entry["bytes"]), int(entry.get("mtime_ns", 0)))
        for entry in sorted(entries, key=lambda row: str(row["name"]))
    ]
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode("utf-8")).hexdigest()
