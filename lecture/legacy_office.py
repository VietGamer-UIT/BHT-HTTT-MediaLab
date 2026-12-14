"""Read text from old Office files (.doc, .ppt, .xls) and from .xlsx without Office installed.

Only text is read. Macros and embedded objects are never run."""

from __future__ import annotations

import re
import struct
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

MAX_STREAM_BYTES = 64 * 1024 * 1024
MAX_ROWS = 2000
SHEET_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
# Placeholder text that PowerPoint keeps in master slides.
PPT_PLACEHOLDERS = re.compile(r"^(click to (edit|add)|bấm để (sửa|thêm)|nhấp để (sửa|thêm))", re.IGNORECASE)


def _ole(path: Path):
    try:
        import olefile
    except ImportError as exc:
        raise ValueError("Đọc file Office đời cũ cần gói olefile. Bấm đúp MediaLab.cmd để cài bổ sung.") from exc
    if not olefile.isOleFile(str(path)):
        raise ValueError(f"{path.name}: không phải file Office đời cũ hợp lệ.")
    return olefile.OleFileIO(str(path))


def _stream(ole, name: str) -> bytes:
    if not ole.exists(name):
        raise ValueError(f"Thiếu phần {name} trong file.")
    if ole.get_size(name) > MAX_STREAM_BYTES:
        raise ValueError("File quá lớn để đọc an toàn.")
    return ole.openstream(name).read()


def _clean_word(text: str) -> str:
    # Field codes sit between 0x13 and 0x14; keep only the shown result (0x14 to 0x15).
    text = re.sub(r"\x13[^\x13\x14\x15]*\x14", "", text)
    text = re.sub(r"\x13[^\x13\x14\x15]*\x15", "", text)
    text = text.replace("\x07", " | ").replace("\r", "\n").replace("\x0b", "\n").replace("\x0c", "\n")
    return re.sub(r"[\x00-\x08\x0e-\x1f]", "", text)


def doc_text(path: Path) -> str:
    """Word 97-2003: follow the piece table, which holds where every run of text is."""
    with _ole(path) as ole:
        word = _stream(ole, "WordDocument")
        if len(word) < 0x1AA:
            raise ValueError(f"{path.name}: file Word bị hỏng.")
        flags = struct.unpack_from("<H", word, 0x0A)[0]
        if flags & 0x0100:
            raise ValueError(f"{path.name}: file Word có mật khẩu; không tự mở khóa.")
        table = _stream(ole, "1Table" if flags & 0x0200 else "0Table")
    ccp_text = struct.unpack_from("<i", word, 0x4C)[0]
    fc_clx, lcb_clx = struct.unpack_from("<II", word, 0x1A2)
    clx = table[fc_clx:fc_clx + lcb_clx]
    pos = 0
    while pos < len(clx) and clx[pos] == 0x01:  # skip property modifiers
        pos += 3 + struct.unpack_from("<H", clx, pos + 1)[0]
    if pos >= len(clx) or clx[pos] != 0x02:
        raise ValueError(f"{path.name}: không tìm thấy bảng nội dung trong file Word.")
    size = struct.unpack_from("<I", clx, pos + 1)[0]
    plc = clx[pos + 5:pos + 5 + size]
    count = (len(plc) - 4) // 12
    cps = struct.unpack_from(f"<{count + 1}I", plc, 0)
    parts, done = [], 0
    for index in range(count):
        if done >= ccp_text > 0:
            break
        length = cps[index + 1] - cps[index]
        if ccp_text > 0:
            length = min(length, ccp_text - done)
        fc = struct.unpack_from("<I", plc, 4 * (count + 1) + 8 * index + 2)[0]
        if fc & 0x40000000:  # one byte per character, Windows-1252
            start = (fc & ~0x40000000) // 2
            parts.append(word[start:start + length].decode("cp1252", errors="replace"))
        else:
            parts.append(word[fc:fc + 2 * length].decode("utf-16-le", errors="replace"))
        done += length
    return _clean_word("".join(parts))


def ppt_text(path: Path) -> str:
    """PowerPoint 97-2003: collect the text atoms in the document stream, in file order."""
    with _ole(path) as ole:
        data = _stream(ole, "PowerPoint Document")
    found: list[str] = []

    def walk(start: int, end: int, depth: int) -> None:
        pos = start
        while pos + 8 <= end and depth < 32:
            ver_inst, kind, length = struct.unpack_from("<HHI", data, pos)
            body, nxt = pos + 8, pos + 8 + length
            if nxt > end:
                return
            if ver_inst & 0x000F == 0x000F:
                walk(body, nxt, depth + 1)
            elif kind == 0x0FA0:
                found.append(data[body:nxt].decode("utf-16-le", errors="replace"))
            elif kind == 0x0FA8:
                found.append(data[body:nxt].decode("latin-1", errors="replace"))
            pos = nxt

    walk(0, len(data), 0)
    lines: list[str] = []
    for value in found:
        value = value.replace("\r", "\n").replace("\x0b", "\n").strip()
        if (value and any(ch.isalnum() for ch in value) and not PPT_PLACEHOLDERS.match(value)
                and value not in lines):
            lines.append(value)
    return "\n".join(lines)


def xls_text(path: Path) -> str:
    try:
        import xlrd
    except ImportError as exc:
        raise ValueError("Đọc file Excel đời cũ cần gói xlrd. Bấm đúp MediaLab.cmd để cài bổ sung.") from exc
    try:
        book = xlrd.open_workbook(str(path), on_demand=True)
    except xlrd.XLRDError as exc:
        raise ValueError(f"{path.name}: không đọc được file Excel ({exc}).") from exc
    blocks = []
    for sheet in book.sheets():
        rows = []
        for row in range(min(sheet.nrows, MAX_ROWS)):
            cells = [str(value).strip() for value in sheet.row_values(row)]
            if any(cells):
                rows.append(" | ".join(cells))
        if rows:
            blocks.append(f"[Trang tính {sheet.name}]\n" + "\n".join(rows))
    return "\n\n".join(blocks)


def xlsx_text(path: Path) -> str:
    try:
        archive = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as exc:
        raise ValueError(f"{path.name}: file Excel bị hỏng.") from exc
    with archive:
        def read(name: str) -> bytes:
            info = archive.getinfo(name)
            if info.file_size > MAX_STREAM_BYTES:
                raise ValueError("File quá lớn để đọc an toàn.")
            return archive.read(name)

        names = archive.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            for item in ET.fromstring(read("xl/sharedStrings.xml")).iter(f"{SHEET_NS}si"):
                shared.append("".join(node.text or "" for node in item.iter(f"{SHEET_NS}t")))
        sheets = sorted((n for n in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)),
                        key=lambda n: int(re.search(r"(\d+)\.xml", n).group(1)))
        blocks = []
        for name in sheets:
            rows = []
            for row in list(ET.fromstring(read(name)).iter(f"{SHEET_NS}row"))[:MAX_ROWS]:
                cells = []
                for cell in row.iter(f"{SHEET_NS}c"):
                    kind, value = cell.get("t"), cell.find(f"{SHEET_NS}v")
                    if kind == "s" and value is not None and value.text and value.text.isdigit():
                        index = int(value.text)
                        cells.append(shared[index] if index < len(shared) else "")
                    elif kind == "inlineStr":
                        cells.append("".join(node.text or "" for node in cell.iter(f"{SHEET_NS}t")))
                    else:
                        cells.append(value.text if value is not None and value.text else "")
                if any(c.strip() for c in cells):
                    rows.append(" | ".join(c.strip() for c in cells))
            if rows:
                blocks.append("\n".join(rows))
        return "\n\n".join(blocks)
