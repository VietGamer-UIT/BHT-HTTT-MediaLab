"""Local-first document and media ingestion for MediaLab.

Document extraction is deterministic and offline. It reads text-bearing formats
without running embedded scripts/macros or extracting archive members to disk.
Scanned PDFs and image-only documents are reported for human review; OCR is not
silently invoked.
"""

from __future__ import annotations

import hashlib
import json
import re
import statistics
import struct
import unicodedata
import zipfile
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from typing import Any
from xml.etree import ElementTree as ET

INGEST_SCHEMA_VERSION = 3
MAX_ARCHIVE_XML_BYTES = 8 * 1024 * 1024
MAX_DOCUMENT_TEXT_CHARS = 1_000_000
MAX_PDF_PAGES = 250
MAX_PDF_BYTES = 64 * 1024 * 1024

WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = f"{{{WORD_NS}}}"
DOCX_BODY = "word/document.xml"
PPTX_NS = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
ODT_TEXT_NS = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"

TEXT_EXTENSIONS = {
    ".txt", ".text", ".md", ".markdown", ".rst", ".tex",
    ".csv", ".tsv", ".json", ".yaml", ".yml",
    ".srt", ".vtt", ".rtf", ".html", ".htm",
}
ARCHIVE_DOCUMENTS = {".docx", ".docm", ".pptx", ".pptm", ".odt", ".xlsx", ".xlsm"}
LEGACY_OFFICE = {".doc", ".ppt", ".xls"}
PDF_EXTENSIONS = {".pdf"}
DOCUMENT_EXTENSIONS = TEXT_EXTENSIONS | ARCHIVE_DOCUMENTS | PDF_EXTENSIONS | LEGACY_OFFICE
UNSUPPORTED_DOCUMENT_EXTENSIONS = {".pages", ".key", ".indd"}

# Never recurse into generated workspaces when a user drops a parent folder.
GENERATED_DIRS = {
    ".git", ".venv", "venv", "__pycache__", "node_modules",
    "render", "renders", "export", "exports", "package", "packages",
    "output", "outputs", "deliverable", "deliverables", "cache", "temp", "tmp", "medialab-work",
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


def is_document_path(path: Path) -> bool:
    return Path(path).suffix.casefold() in DOCUMENT_EXTENSIONS | UNSUPPORTED_DOCUMENT_EXTENSIONS


def classify_media(
    relative_name: str,
    *,
    kind: str,
    width: int,
    height: int,
) -> dict[str, Any]:
    """Return a conservative, explainable classification for one media asset."""
    path = PurePosixPath(relative_name.replace("\\", "/"))
    suspect = bool(EXPORT_NAME.search(path.stem))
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
        "classification_reason": "Chưa thấy dấu hiệu đây là bản xuất. Hãy xem thumbnail và thứ tự trước khi duyệt.",
        "orientation": orientation,
    }


def apply_batch_classification(items: list[dict[str, Any]]) -> None:
    """Flag a likely long-form export mixed into a batch of shorter source clips."""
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


def _normalise_text(text: str, source: str) -> str:
    text = unicodedata.normalize("NFC", text.replace("\x00", " "))
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()
    if not text:
        raise ValueError(f"{source}: Không tìm thấy văn bản (có thể tài liệu chỉ chứa hình ảnh).")
    if len(text) > MAX_DOCUMENT_TEXT_CHARS:
        raise ValueError(f"{source}: văn bản vượt giới hạn {MAX_DOCUMENT_TEXT_CHARS:,} ký tự.")
    return text


def _read_text(path: Path) -> str:
    data = path.read_bytes()
    if len(data) > MAX_DOCUMENT_TEXT_CHARS * 4:
        raise ValueError("File văn bản quá lớn để đọc an toàn.")
    for encoding in ("utf-8-sig", "utf-16", "cp1258", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("Không nhận diện được bảng mã văn bản. Hãy lưu file bằng UTF-8.")


class _VisibleHTML(HTMLParser):
    """Strip markup and suppress script/style/template contents."""
    BLOCKS = {"p", "div", "br", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "section"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript", "template"}:
            self.hidden += 1
        elif not self.hidden and tag in self.BLOCKS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript", "template"} and self.hidden:
            self.hidden -= 1
        elif not self.hidden and tag in self.BLOCKS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            self.parts.append(data)


def _rtf_text(raw: str) -> str:
    """Small, conservative RTF text reader; ignores pictures and formatting controls."""
    raw = re.sub(r"\\'([0-9a-fA-F]{2})", lambda m: bytes([int(m.group(1), 16)]).decode("cp1252", "replace"), raw)
    raw = re.sub(r"\\u(-?\d+)\??", lambda m: chr(int(m.group(1)) % 65536), raw)
    raw = re.sub(r"\\(par|line|row|cell)\b ?|\\tab\b ?", "\n", raw)
    raw = re.sub(r"\\(?![{}\\])[a-zA-Z]+-?\d* ?", "", raw)
    raw = raw.replace(r"\{", "{").replace(r"\}", "}").replace(r"\\", "\\")
    raw = re.sub(r"\{\\\*?[^{}]*\}", " ", raw)
    return re.sub(r"[{}]", " ", raw)


def _read_archive_member(path: Path, member: str) -> bytes:
    try:
        with zipfile.ZipFile(path) as archive:
            info = archive.getinfo(member)
            if info.file_size > MAX_ARCHIVE_XML_BYTES:
                raise ValueError(f"{path.name}: phần {member} vượt giới hạn 8 MB.")
            if info.compress_size and info.file_size / info.compress_size > 250:
                raise ValueError(f"{path.name}: tỷ lệ nén bất thường, đã từ chối đọc.")
            return archive.read(info)
    except KeyError as exc:
        raise ValueError(f"{path.name}: thiếu thành phần {member}.") from exc
    except (zipfile.BadZipFile, OSError) as exc:
        raise ValueError(f"{path.name}: file Office/ODT bị hỏng.") from exc


def _word_paragraph(node: ET.Element) -> str:
    pieces: list[str] = []
    for child in node.iter():
        if child.tag == f"{W}t":
            pieces.append(child.text or "")
        elif child.tag == f"{W}tab":
            pieces.append("\t")
        elif child.tag in (f"{W}br", f"{W}cr"):
            pieces.append("\n")
    return "".join(pieces).strip()


def _docx_text(path: Path) -> str:
    root = ET.fromstring(_read_archive_member(path, DOCX_BODY))
    body = root.find(f".//{W}body")
    if body is None:
        raise ValueError("DOCX không có nội dung tài liệu.")
    blocks: list[str] = []
    for block in list(body):
        if block.tag == f"{W}p":
            value = _word_paragraph(block)
            if value:
                blocks.append(value)
        elif block.tag == f"{W}tbl":
            for row in block.findall(f"./{W}tr"):
                cells = []
                for cell in row.findall(f"./{W}tc"):
                    paragraphs = [_word_paragraph(p) for p in cell.findall(f".//{W}p")]
                    cells.append("\n".join(v for v in paragraphs if v))
                if any(cells):
                    blocks.append(" | ".join(cells))
    return _normalise_text("\n".join(blocks), path.name)


def _pptx_text(path: Path) -> str:
    try:
        with zipfile.ZipFile(path) as archive:
            names = sorted(
                (n for n in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                key=lambda n: int(re.search(r"slide(\d+)", n).group(1)),
            )
    except (zipfile.BadZipFile, OSError) as exc:
        raise ValueError(f"{path.name}: presentation bị hỏng.") from exc
    blocks = []
    for name in names[:500]:
        root = ET.fromstring(_read_archive_member(path, name))
        values = [node.text or "" for node in root.iter(f"{PPTX_NS}t")]
        if values:
            blocks.append(" | ".join(values))
    return _normalise_text("\n\n".join(blocks), path.name)


def _odt_text(path: Path) -> str:
    root = ET.fromstring(_read_archive_member(path, "content.xml"))
    blocks = []
    for node in root.iter():
        if node.tag in (f"{ODT_TEXT_NS}p", f"{ODT_TEXT_NS}h"):
            value = "".join(node.itertext()).strip()
            if value:
                blocks.append(value)
    return _normalise_text("\n".join(blocks), path.name)


def _pdf_text(path: Path) -> str:
    if path.stat().st_size > MAX_PDF_BYTES:
        raise ValueError("PDF vượt giới hạn 64 MB để đọc an toàn.")
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ValueError("Đọc PDF cần gói pypdf. Chạy scripts\\windows\\setup.cmd để cài lại.") from exc
    try:
        reader = PdfReader(str(path), strict=False)
        if reader.is_encrypted:
            try:
                unlocked = reader.decrypt("")
            except Exception:
                unlocked = 0
            if not unlocked:
                raise ValueError("PDF có mật khẩu; không tự mở khóa.")
        if len(reader.pages) > MAX_PDF_PAGES:
            raise ValueError(f"PDF có hơn {MAX_PDF_PAGES} trang; hãy tách tài liệu.")
        blocks = []
        for index, page in enumerate(reader.pages, 1):
            text = (page.extract_text() or "").strip()
            if text:
                blocks.append(f"[Trang {index}]\n{text}")
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Không đọc được nội dung PDF: {exc}") from exc
    return _normalise_text("\n\n".join(blocks), path.name)


def extract_script_text(path: Path) -> str:
    """Extract text from supported documents without executing embedded content."""
    path = Path(path)
    ext = path.suffix.casefold()
    if ext in TEXT_EXTENSIONS:
        raw = _read_text(path)
        if ext in {".html", ".htm"}:
            parser = _VisibleHTML()
            parser.feed(raw)
            raw = "".join(parser.parts)
        elif ext == ".rtf":
            raw = _rtf_text(raw)
        return _normalise_text(raw, path.name)
    if ext in {".docx", ".docm"}:
        try:
            return _docx_text(path)
        except ET.ParseError as exc:
            raise ValueError(f"{path.name}: cấu trúc Word XML không hợp lệ.") from exc
    if ext in {".pptx", ".pptm"}:
        try:
            return _pptx_text(path)
        except ET.ParseError as exc:
            raise ValueError(f"{path.name}: cấu trúc PowerPoint XML không hợp lệ.") from exc
    if ext == ".odt":
        try:
            return _odt_text(path)
        except ET.ParseError as exc:
            raise ValueError(f"{path.name}: cấu trúc OpenDocument XML không hợp lệ.") from exc
    if ext == ".pdf":
        return _pdf_text(path)
    if ext in LEGACY_OFFICE or ext in {".xlsx", ".xlsm"}:
        from lecture import legacy_office

        reader = {".doc": legacy_office.doc_text, ".ppt": legacy_office.ppt_text,
                  ".xls": legacy_office.xls_text}.get(ext, legacy_office.xlsx_text)
        try:
            return _normalise_text(reader(path), path.name)
        except (struct.error, ET.ParseError, IndexError, OSError) as exc:
            raise ValueError(f"{path.name}: file bị hỏng hoặc định dạng lạ, không đọc được.") from exc
    if ext in UNSUPPORTED_DOCUMENT_EXTENSIONS:
        raise ValueError(
            f"{path.name}: định dạng của Apple/InDesign chưa hỗ trợ trực tiếp. "
            "Hãy xuất ra PDF, DOCX hoặc TXT."
        )
    raise ValueError(f"{path.name}: định dạng tài liệu chưa được hỗ trợ.")


# Backwards-compatible public name for callers and existing tests.
def extract_docx_text(path: Path) -> str:
    return extract_script_text(path)


def inventory_signature(entries: list[dict[str, Any]]) -> str:
    """Stable signature for supported media and script documents in the input folder."""
    payload = [
        (str(entry["name"]), int(entry["bytes"]), int(entry.get("mtime_ns", 0)))
        for entry in sorted(entries, key=lambda row: str(row["name"]))
    ]
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode("utf-8")).hexdigest()
