import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "ci"))
SAMPLES = ROOT / "tests" / "fixtures" / "tai-lieu-mau"
SPEC = json.loads((SAMPLES / "noi-dung.json").read_text(encoding="utf-8"))
NEEDS_OCR = {name for name, item in SPEC.items() if item.get("scanned") or name.endswith(".png")}


@pytest.mark.parametrize("name", sorted(SPEC))
def test_every_sample_document_is_read(name):
    """Word, PowerPoint, Excel (old and new), PDF, scanned PDF, pictures, OpenDocument, TXT, Markdown."""
    if name in NEEDS_OCR and not shutil.which("tesseract"):
        pytest.skip("máy này chưa có Tesseract")
    from document_check import check

    assert check(name, SPEC[name]["expect"]) == []
