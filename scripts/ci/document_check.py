"""Đọc bộ tài liệu mẫu K20, K21 (mọi đuôi file) bằng đúng hàm MediaLab dùng, và báo file nào đọc sai.

Chạy: python scripts/ci/document_check.py
Mã thoát khác 0 nghĩa là có file đọc không ra nội dung mong đợi.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.video.bht_intake import collect_intake  # noqa: E402

SAMPLES = ROOT / "tests" / "fixtures" / "tai-lieu-mau"


def check(name: str, expect: list[str]) -> list[str]:
    """Return the expected phrases that did not come out of the file."""
    intake = collect_intake("", [SAMPLES / name], vision_model=None)
    text = " ".join(row["text"] for row in intake["excerpts"]).casefold()
    return [phrase for phrase in expect if phrase.casefold() not in text]


def main() -> int:
    spec = json.loads((SAMPLES / "noi-dung.json").read_text(encoding="utf-8"))
    failed = 0
    for name, sample in spec.items():
        try:
            missing = check(name, sample["expect"])
        except Exception as exc:  # report every file, not just the first failure
            missing = [f"{type(exc).__name__}: {exc}"]
        print(("ĐỌC ĐƯỢC  " if not missing else "ĐỌC SAI   ") + name + ("" if not missing else f"  thiếu {missing}"))
        failed += bool(missing)
    print(f"{len(spec) - failed}/{len(spec)} file đọc đúng.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
