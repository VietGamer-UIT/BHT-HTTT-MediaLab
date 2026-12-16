"""Turn a script the user wrote themselves into a lesson, with no AI step.

Two shapes are accepted:

* a plain-text script (typed into the app or attached as .txt/.md), see
  `examples/kich-ban-mau.txt`;
* a full `*.lesson.json` that follows `schemas/artifacts/bht-lesson.schema.json`.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

import jsonschema

from tools.video.bht_plot import PlotError, plot_figure

SCHEMA = Path(__file__).resolve().parents[2] / "schemas" / "artifacts" / "bht-lesson.schema.json"
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}


def looks_like_script(text: str) -> bool:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return bool(lines) and lines[0].startswith("# ") and any(line.startswith("## ") for line in lines)


def _slug(text: str, used: set[str]) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", text.casefold().encode("ascii", "ignore").decode()).strip("-") or "phan"
    slug, n = base[:40], 2
    while slug in used:
        slug, n = f"{base[:36]}-{n}", n + 1
    used.add(slug)
    return slug


PLOT_KEYS = {"đồ thị", "do thi", "plot"}
TRAP_KEYS = {"bẫy", "bay", "trap"}
QUIZ_KEYS = {"đố nhanh", "do nhanh", "quiz"}
STAMP_KEYS = {"dấu", "dau", "stamp"}


def _key(line: str) -> str:
    return line.split(":", 1)[0].strip().casefold() if ":" in line else ""


def _trap(value: str, label: str) -> dict[str, str]:
    """'Bẫy: chỗ hay sai => cách đúng'. The part after => is optional."""
    wrong, _, right = value.partition("=>")
    wrong, right = wrong.strip(), right.strip()
    if not 2 <= len(wrong) <= 80 or len(right) > 80:
        raise ValueError(f"Phần \"{label}\", dòng Bẫy: ghi chỗ hay sai rồi => cách đúng, mỗi bên dưới 80 ký tự.")
    return {"wrong": wrong, **({"right": right} if right else {})}


def parse_script(text: str, images: dict[str, Path] | None = None) -> tuple[dict[str, Any], list[Path]]:
    """Read the plain-text script. Returns the lesson and the image files it uses."""
    images = images or {}
    title, kicker, sections, used, needed = "", "", [], set(), []
    current: dict[str, Any] | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("## "):
            current = {"label": line[3:].strip()[:60], "speech": [], "items": [], "image": None, "plot": None, "hook": None,
                       "trap": None, "quiz": None, "stamp": None}
            sections.append(current)
        elif line.startswith("# ") and not title:
            title = line[2:].strip()
        elif current is None:
            if line.casefold().startswith("môn:"):
                kicker = line.split(":", 1)[1].strip()[:60]
        elif line.startswith(("- ", "* ", "• ")):
            current["items"].append(line[2:].strip()[:80])
        elif _key(line) in PLOT_KEYS:
            formula = line.split(":", 1)[1].strip()
            if current["plot"]:
                raise ValueError(f"Phần \"{current['label']}\" có hai dòng Đồ thị. Mỗi phần vẽ một hình; "
                                 "muốn nhiều đường thì ghi chung một dòng, cách nhau bằng dấu chấm phẩy.")
            try:
                plot_figure(formula)
            except PlotError as error:
                raise ValueError(f"Phần \"{current['label']}\", dòng Đồ thị: {error}") from error
            current["plot"] = formula
        elif line.casefold().startswith("hook:"):
            if len(sections) > 1:
                raise ValueError(f"Dòng Hook nằm ở phần \"{current['label']}\". Hook chỉ dùng ở phần đầu tiên.")
            hook = line.split(":", 1)[1].strip()
            if not 3 <= len(hook) <= 120:
                raise ValueError("Dòng Hook cần từ 3 đến 120 ký tự, một câu ngắn là đẹp nhất.")
            current["hook"] = hook
        elif _key(line) in TRAP_KEYS:
            if current["trap"]:
                raise ValueError(f"Phần \"{current['label']}\" có hai dòng Bẫy. Mỗi phần một bẫy thôi.")
            current["trap"] = _trap(line.split(":", 1)[1], current["label"])
        elif _key(line) in QUIZ_KEYS:
            quiz = line.split(":", 1)[1].strip()
            if not 3 <= len(quiz) <= 120:
                raise ValueError("Dòng Đố nhanh cần từ 3 đến 120 ký tự.")
            current["quiz"] = quiz
        elif _key(line) in STAMP_KEYS:
            if len(sections) > 1:
                raise ValueError(f"Dòng Dấu nằm ở phần \"{current['label']}\". Con dấu chỉ dùng ở phần đầu, cùng với Hook.")
            stamp = line.split(":", 1)[1].strip()
            if not 1 <= len(stamp) <= 20:
                raise ValueError("Dòng Dấu cần một hai chữ thôi, ví dụ: Dấu: TOANG!")
            current["stamp"] = stamp
        elif line.casefold().startswith("hình:"):
            name = Path(line.split(":", 1)[1].strip()).name
            if name.casefold() not in images:
                raise ValueError(f"Phần \"{current['label']}\" cần hình {name}, nhưng chưa đính kèm file này.")
            current["image"] = images[name.casefold()]
        else:
            current["speech"].append(line)
    if len(title) < 3:
        raise ValueError("Dòng đầu kịch bản phải là tên video, bắt đầu bằng '# '.")
    for part in sections:
        if part["hook"] and not part["speech"]:
            part["speech"].append(part["hook"])
        if part["quiz"] and not part["speech"]:
            part["speech"].append(part["quiz"])
        if part["stamp"] and not part["hook"]:
            raise ValueError("Dòng Dấu cần đi cùng dòng Hook ở phần đầu.")
    sections = [s for s in sections if s["speech"]]
    if not sections:
        raise ValueError("Kịch bản cần ít nhất một phần '## ' có lời đọc.")
    out, assets = [], []
    for index, part in enumerate(sections):
        speech = " ".join(part["speech"])
        last = index == len(sections) - 1
        if part["image"] is not None:
            cue: dict[str, Any] = {"type": "diagram", "description": part["label"], "source_id": part["image"].name}
            if part["image"] not in needed:
                needed.append(part["image"])
                assets.append({"path": part["image"].name, "purpose": part["label"], "permission": "user_owned"})
        elif part["quiz"] and not part["items"] and not part["plot"] and not part["trap"]:
            cue = {"type": "quiz", "description": part["label"], "quiz": part["quiz"]}
        elif part["plot"] and not part["items"]:
            cue = {"type": "diagram", "description": part["label"]}
        elif index == 0 and not part["plot"]:
            # The opening card shows the video's own name in large type, not the part's label.
            cue = {"type": "title", "description": part["label"]}
            if part["hook"]:
                cue["hook"] = part["hook"]
            part["label"] = title[:60]
        elif last and part["items"]:
            cue = {"type": "recap", "description": part["label"]}
        elif len(part["items"]) >= 2:
            cue = {"type": "flow", "description": part["label"]}
        else:
            cue = {"type": "step", "description": part["label"]}
        if part["items"] and (cue["type"] not in {"title", "diagram", "quiz"} or cue.get("hook")):
            # A hook's lines are the joke told beat by beat: chat bubbles or short punchlines.
            cue["items"] = part["items"][:8]
        if part["stamp"] and cue.get("hook"):
            cue["stamp"] = part["stamp"]
        if part["plot"] and part["image"] is None:
            cue["plot"] = part["plot"]
        if part["trap"] and cue["type"] != "title":
            cue["trap"] = part["trap"]
        cues = [cue]
        if part["quiz"] and cue["type"] != "quiz":
            cues.append({"type": "quiz", "description": part["label"], "quiz": part["quiz"]})
        out.append({"id": _slug(part["label"], used), "label": part["label"], "narration": speech,
                    "estimated_duration_seconds": min(120, max(3, round(len(speech.split()) / 2.6, 1))),
                    "visual_cues": cues})
    lesson: dict[str, Any] = {
        "title": title[:120], "language": "vi", "audience": "Sinh viên UIT",
        "learning_objectives": ["Hiểu được: " + title[:200]],
        "output_profile": "vertical_9_16", "voice_mode": "local_tts", "brand_profile": "ban-hoc-tap-httt",
        "mascot": True, "sections": out,
        "target_duration_seconds": max(15, min(1800, round(sum(s["estimated_duration_seconds"] for s in out)))),
        "script_review": {"status": "draft", "notes": "Kịch bản do người dùng tự viết."},
    }
    if kicker:
        lesson["kicker"] = kicker
    if assets:
        lesson["assets"] = assets
    return lesson, needed


def ready_lesson(prompt: str, inputs: list[str], root: Path, *, output_profile: str,
                 voice_mode: str) -> dict[str, Any] | None:
    """A lesson the user prepared, written into `root`, or None when they only asked a question."""
    files = [Path(item) for item in inputs]
    images = {f.name.casefold(): f for f in files if f.suffix.lower() in IMAGE_SUFFIXES and f.is_file()}
    lesson, needed = None, []
    for f in files:
        if f.name.lower().endswith(".json") and f.is_file():
            data = json.loads(f.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict) and isinstance(data.get("sections"), list):
                lesson = data
                for asset in data.get("assets", []):
                    path = images.get(Path(str(asset.get("path", ""))).name.casefold())
                    if path is None:
                        raise ValueError(f"Kịch bản cần hình {asset.get('path')}, nhưng chưa đính kèm file này.")
                    asset["path"] = path.name
                    needed.append(path)
                break
    if lesson is None:
        texts = [prompt] + [f.read_text(encoding="utf-8-sig") for f in files
                            if f.suffix.lower() in {".txt", ".md"} and f.is_file()]
        script = next((t for t in texts if looks_like_script(t)), None)
        if script is None:
            return None
        lesson, needed = parse_script(script, images)
    lesson["output_profile"] = output_profile
    lesson["voice_mode"] = voice_mode
    lesson.setdefault("brand_profile", "ban-hoc-tap-httt")
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    errors = sorted(jsonschema.validators.validator_for(schema)(schema).iter_errors(lesson),
                    key=lambda e: [str(p) for p in e.path])
    if errors:
        where = "/".join(str(p) for p in errors[0].path) or "kịch bản"
        raise ValueError(f"Kịch bản sai ở {where}: {errors[0].message}")
    root.mkdir(parents=True, exist_ok=True)
    for path in needed:
        shutil.copy2(path, root / path.name)
    return lesson
