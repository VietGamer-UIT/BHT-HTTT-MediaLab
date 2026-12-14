"""Tạo lại bộ tài liệu mẫu dùng để kiểm tra MediaLab đọc đủ mọi đuôi file.

Cần LibreOffice (soffice), python-pptx, openpyxl và Pillow. Chạy:
    python tests/fixtures/tai-lieu-mau/tao_mau.py
Các file sinh ra được commit sẵn, nên người dùng không cần chạy script này.
"""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from openpyxl import Workbook
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation

HERE = Path(__file__).resolve().parent
SAMPLES = json.loads((HERE / "noi-dung.json").read_text(encoding="utf-8"))
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def soffice(source: Path, to: str) -> Path:
    subprocess.run(["soffice", "--headless", "--convert-to", to, "--outdir", str(source.parent), str(source)],
                   check=True, capture_output=True, timeout=180)
    return source.with_suffix("." + to.split(":")[0])


def docx(path: Path, lines: list[str]) -> None:
    with tempfile.TemporaryDirectory() as temp:
        text = Path(temp) / (path.stem + ".txt")
        text.write_text("\n".join(lines), encoding="utf-8")
        out = soffice(text, "docx:MS Word 2007 XML")
        shutil.move(out, path)


def pptx(path: Path, lines: list[str]) -> None:
    deck = Presentation()
    for line in lines:
        slide = deck.slides.add_slide(deck.slide_layouts[1])
        slide.shapes.title.text = line.split(":")[0]
        slide.placeholders[1].text = line
    deck.save(str(path))


def xlsx(path: Path, lines: list[str]) -> None:
    book = Workbook()
    sheet = book.active
    for line in lines:
        sheet.append([cell.strip() for cell in line.split("|")])
    book.save(str(path))


def image(path: Path, lines: list[str]) -> None:
    font = ImageFont.truetype(FONT, 34)
    canvas = Image.new("RGB", (1500, 90 + 60 * len(lines)), "white")
    draw = ImageDraw.Draw(canvas)
    for index, line in enumerate(lines):
        draw.text((50, 45 + 60 * index), line, fill="black", font=font)
    canvas.save(str(path))


def legacy(path: Path, lines: list[str], maker, filter_name: str) -> None:
    with tempfile.TemporaryDirectory() as temp:
        modern = Path(temp) / (path.stem + path.suffix + "x")
        maker(modern, lines)
        shutil.move(soffice(modern, path.suffix[1:] + ":" + filter_name), path)


def main() -> None:
    for name, sample in SAMPLES.items():
        path, lines = HERE / name, sample["lines"]
        suffix = path.suffix
        if suffix in {".txt", ".md"}:
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        elif suffix == ".docx":
            docx(path, lines)
        elif suffix == ".pptx":
            pptx(path, lines)
        elif suffix == ".xlsx":
            xlsx(path, lines)
        elif suffix == ".png":
            image(path, lines)
        elif suffix == ".doc":
            legacy(path, lines, docx, "MS Word 97")
        elif suffix == ".ppt":
            legacy(path, lines, pptx, "MS PowerPoint 97")
        elif suffix == ".xls":
            legacy(path, lines, xlsx, "MS Excel 97")
        elif suffix == ".pdf" and sample.get("scanned"):
            with tempfile.TemporaryDirectory() as temp:
                picture = Path(temp) / "page.png"
                image(picture, lines)
                Image.open(picture).convert("RGB").save(str(path), resolution=150)
        elif suffix == ".pdf":
            with tempfile.TemporaryDirectory() as temp:
                word = Path(temp) / (path.stem + ".docx")
                docx(word, lines)
                shutil.move(soffice(word, "pdf"), path)
        elif suffix == ".odt":
            with tempfile.TemporaryDirectory() as temp:
                word = Path(temp) / (path.stem + ".docx")
                docx(word, lines)
                shutil.move(soffice(word, "odt"), path)
        print("Đã tạo", path.name)


if __name__ == "__main__":
    main()
