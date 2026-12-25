"""Prepare and locally render validated BHT lesson documents.

The adapter uses the existing Remotion composition stack, the existing local
Piper provider when explicitly selected, and no cloud generation providers.
Subtitle timing derived from a script is only an estimate until aligned to the
final audio and reviewed by a human.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import unicodedata
import subprocess
import time
from pathlib import Path
from typing import Any

import jsonschema

from tools.video.bht_algorithms import calculate_worked_example
from tools.video.bht_math_text import pretty_cut, pretty_math
from tools.video.bht_plot import plot_figure
from tools.video.bht_voice import brand_narration, split_sentences, synthesize_sections

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "schemas" / "artifacts" / "bht-lesson.schema.json"
PLAYBOOK = "bht-educational-motion"
FAMILY_BY_PROFILE = {
    "vertical_9_16": "bht-explainer-vertical",
    "landscape_16_9": "bht-explainer-landscape",
    "square_1_1": "bht-explainer-square",
}
PROFILE_DIMS = {
    "vertical_9_16": (1080, 1920),
    "landscape_16_9": (1920, 1080),
    "square_1_1": (1080, 1080),
}
SUPPORTED_RENDER_RUNTIMES = frozenset({"remotion"})


def load_lesson(path: Path) -> tuple[dict[str, Any], Path]:
    """Load and schema-validate a lesson JSON file."""
    path = Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Không tìm thấy lesson JSON: {path}")
    lesson = json.loads(path.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(lesson, schema)
    return lesson, path.parent


def _audio_duration(path: Path) -> float:
    """Probe a supplied/local narration file with ffprobe."""
    if not path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file voice/audio: {path}")
    try:
        proc = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=45,
        )
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError("FFprobe vượt timeout khi đọc thời lượng narration.") from exc
    if proc.returncode != 0:
        raise ValueError(f"Không đọc được thời lượng voice/audio: {proc.stderr[-800:]}")
    try:
        duration = float(proc.stdout.strip())
    except ValueError as exc:
        raise ValueError("Không xác định được thời lượng voice/audio.") from exc
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Voice/audio có thời lượng không hữu hạn hoặc không hợp lệ.")
    return duration


def _prepare_voice(
    lesson: dict[str, Any], lesson_dir: Path
) -> tuple[str | None, float | None, list[list[tuple[float, float]]] | None]:
    """Resolve a supplied recording, or speak the narration locally one sentence at a time.

    Returns (audio path, duration, timeline). The timeline holds the real (start, end) of every
    sentence per section when the voice was synthesized here, so captions and scenes follow it.
    """
    voice_mode = lesson.get("voice_mode", "supplied_audio")
    if voice_mode == "silent":
        return None, None, None

    if voice_mode == "supplied_audio":
        voice_value = lesson.get("voice_path")
        if not voice_value:
            raise ValueError("voice_mode=supplied_audio cần voice_path.")
        voice_path = Path(voice_value)
        if not voice_path.is_absolute():
            voice_path = lesson_dir / voice_path
        voice_path = voice_path.resolve()
        return str(voice_path), _audio_duration(voice_path), None

    if voice_mode not in ("local_tts", "local_piper"):
        raise ValueError(f"voice_mode không hợp lệ: {voice_mode}")

    settings = brand_narration()
    if voice_mode == "local_piper":
        engine = "piper"
        voice = str(lesson.get("voice_model") or settings.get("piper_voice") or "").strip()
        if not voice:
            raise ValueError("Không tìm thấy giọng Piper tiếng Việt; khai báo voice_model trong lesson.")
        if not Path(voice).name.casefold().startswith("vi_vn-"):
            raise ValueError("MediaLab chỉ nhận Piper voice model tiếng Việt vi_VN-; không tự chuyển sang giọng tiếng Anh.")
    else:
        engine = str(settings.get("provider") or "vieneu")
        voice = str(lesson.get("voice_name") or settings.get("voice") or "Hải Đăng")

    sections = [split_sentences(section["narration"]) or [section["narration"].strip()] for section in lesson["sections"]]
    work = lesson_dir / "medialab-work"
    work.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    options = {"length_scale": float(lesson.get("voice_length_scale", 1.0)), "sentence_silence": 0.0}
    # The voice stays VieNeu for every video. If it fails to start (model half-downloaded, a busy
    # file), load it again once; if it still fails, render a captions-only draft so the student can
    # check the frames and script, and say plainly that the final video needs the voice fixed.
    for attempt in (1, 2):
        try:
            path, timeline = synthesize_sections(sections, work, engine=engine, voice=voice, piper_options=options)
        except Exception as exc:
            print(f"[CẢNH BÁO] Giọng đọc {engine} lỗi (lần {attempt}): {exc}", flush=True)
            if engine == "vieneu":
                import tools.video.bht_voice as bht_voice
                bht_voice._VIENEU = None
            continue
        print(f"Giọng đọc ({engine}) xong sau {time.monotonic() - started:.0f} giây", flush=True)
        return str(path), _audio_duration(path), timeline
    print("[CẢNH BÁO] Giọng đọc không chạy được trên máy này. Đây chỉ là BẢN NHÁP có phụ đề, không có lời đọc. "
          "Bấm đúp MediaLab.cmd để cài lại giọng đọc rồi dựng lại, hoặc tải kịch bản về để máy khác dựng.", flush=True)
    lesson["voice_mode"] = "silent"
    return None, None, None


def _estimated_timeline(lesson: dict[str, Any], audio_duration: float | None) -> list[list[tuple[float, float]]]:
    """Sentence spans spread by word count when no voice was synthesized here."""
    sections = lesson["sections"]
    raw = [
        float(section.get("estimated_duration_seconds") or max(2.5, len(section["narration"].split()) / 2.6))
        for section in sections
    ]
    target = audio_duration or float(lesson.get("target_duration_seconds") or sum(raw))
    scale = target / max(sum(raw), 0.001)
    timeline, cursor = [], 0.0
    for section, duration in zip(sections, raw):
        duration *= scale
        sentences = split_sentences(section["narration"]) or [section["narration"]]
        weights = [max(1, len(sentence.split())) for sentence in sentences]
        spans, inner = [], cursor
        for weight in weights:
            span = duration * weight / sum(weights)
            spans.append((inner, inner + span))
            inner += span
        timeline.append(spans)
        cursor += duration
    return timeline


def _source_assets(lesson: dict[str, Any], lesson_dir: Path) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    assets: list[dict[str, Any]] = []
    by_path: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(lesson.get("assets", []), 1):
        permission = item["permission"]
        if permission == "not_for_publication":
            continue
        relative = Path(item["path"])
        resolved = (lesson_dir / relative).resolve()
        try:
            resolved.relative_to(lesson_dir.resolve())
        except ValueError as exc:
            raise ValueError(f"Asset path nằm ngoài thư mục lesson: {item['path']}") from exc
        if not resolved.is_file():
            raise FileNotFoundError(f"Không tìm thấy asset: {resolved}")
        asset_id = f"bht-asset-{index:03d}"
        record = {
            "id": asset_id,
            "path": str(resolved),
            "type": resolved.suffix.lower().lstrip("."),
            "purpose": item["purpose"],
            "permission": permission,
            "source_url": item.get("source_url"),
        }
        assets.append(record)
        by_path[item["path"]] = record
        by_path[asset_id] = record
    return assets, by_path


def _fact_lookup(lesson: dict[str, Any]) -> dict[str, dict[str, Any]]:
    facts = {item["id"]: item for item in lesson.get("facts", [])}
    for section in lesson["sections"]:
        for ref in section.get("fact_refs", []):
            if ref not in facts:
                raise ValueError(f"Section {section['id']} tham chiếu fact không tồn tại: {ref}")
        for cue in section.get("visual_cues", []):
            for ref in cue.get("fact_refs", []):
                if ref not in facts:
                    raise ValueError(
                        f"Visual cue trong section {section['id']} tham chiếu fact không tồn tại: {ref}"
                    )
    for chart in lesson.get("charts", []):
        for ref in chart.get("fact_refs", []):
            if ref not in facts:
                raise ValueError(f"Chart {chart['id']} tham chiếu fact không tồn tại: {ref}")
    return facts


def _chart_cut(chart: dict[str, Any], start: float, end: float) -> dict[str, Any]:
    categories = chart["categories"]
    series = chart["series"]
    for item in series:
        if len(item["values"]) != len(categories):
            raise ValueError(f"Chart {chart['id']} có số values không khớp categories.")

    base = {
        "in_seconds": start,
        "out_seconds": end,
        "title": chart["title"],
        "unit": chart.get("unit"),
        "showGrid": True,
        "showValues": True,
        "chartAnimation": "grow-up",
    }
    if chart["type"] == "bar":
        values = []
        for series_index, item in enumerate(series):
            for category, value in zip(categories, item["values"]):
                if value is None:
                    continue
                label = category if len(series) == 1 else f"{category} · {item['name']}"
                values.append({"label": label, "value": value})
        if not values:
            raise ValueError(f"Bar chart {chart['id']} không có giá trị để hiển thị.")
        return {
            "type": "bht_scene", "bhtKind": "bars", "title": chart["title"], "bars": values,
            "unit": chart.get("unit"), "highlight": chart.get("highlight"),
            "in_seconds": start, "out_seconds": end,
        }

    if chart["type"] == "line":
        chart_series = []
        for item in series:
            points = [
                {"x": index, "y": value}
                for index, value in enumerate(item["values"])
                if value is not None
            ]
            if len(points) < 2:
                raise ValueError(f"Line chart {chart['id']} cần ít nhất hai điểm hợp lệ.")
            chart_series.append({"label": item["name"], "data": points})
        return {
            "type": "line_chart", "chartSeries": chart_series,
            "showLegend": True, "chartAnimation": "draw", **base
        }

    if chart["type"] == "pie":
        if len(series) != 1:
            raise ValueError(f"Pie chart {chart['id']} hiện cần đúng một series.")
        values = [
            {"label": category, "value": value}
            for category, value in zip(categories, series[0]["values"])
            if value is not None
        ]
        if any(item["value"] < 0 for item in values) or not values:
            raise ValueError(f"Pie chart {chart['id']} cần các giá trị không âm và có dữ liệu.")
        return {
            "type": "pie_chart", "chartData": values,
            "donut": False, "showLegend": True, "chartAnimation": "expand", **base
        }

    rows = []
    for category_index, category in enumerate(categories):
        cells = [f"{item['name']}: {item['values'][category_index]}" for item in series]
        rows.append(f"{category} — " + "; ".join(cells))
    return {
        "type": "text_card",
        "text": chart["title"] + "\\n" + "\\n".join(rows),
        "fontSize": 28,
        "in_seconds": start,
        "out_seconds": end,
    }


def _cue_cut(
    cue: dict[str, Any],
    section: dict[str, Any],
    start: float,
    end: float,
    chart_lookup: dict[str, dict[str, Any]],
    fact_lookup: dict[str, dict[str, Any]],
    asset_lookup: dict[str, dict[str, Any]],
    worked_example_lookup: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    cue_type = cue["type"]
    description = cue["description"]
    base = {"in_seconds": start, "out_seconds": end, "reason": description}
    source_id = cue.get("source_id")
    figure = {"plot": plot_figure(cue["plot"])} if cue.get("plot") else None
    if cue.get("trap"):
        base["trap"] = {key: pretty_math(value) for key, value in cue["trap"].items()}

    if cue_type == "chart":
        chart = chart_lookup.get(str(source_id))
        if chart is None:
            raise ValueError(f"Chart cue ở section {section['id']} phải tham chiếu chart id hợp lệ.")
        return {**base, **_chart_cut(chart, start, end)}

    if cue_type == "network_delay":
        calculation = worked_example_lookup.get(str(source_id))
        if calculation is None or calculation.get("type", "network_delay") != "network_delay":
            raise ValueError(
                f"Network delay cue ở section {section['id']} phải tham chiếu worked example network delay hợp lệ."
            )
        inputs = calculation["inputs"]
        results = calculation["results"]
        return {
            **base,
            "type": "network_delay_scene",
            "calculationId": calculation["id"],
            "totalDelayMs": results["total_delay_ms"],
            "transmissionDelayMs": results["transmission_delay_ms"],
            "propagationDelayMs": results["propagation_delay_ms"],
            "bitrateMbps": inputs["bitrate_mbps"]["value"],
            "distanceKm": inputs["distance_km"]["value"],
            "propagationSpeedMps": inputs["propagation_speed_m_s"]["value"],
            "packetLengthBits": results["packet_length_bits"],
            "packetLengthBytes": results["packet_length_bytes"],
            "packetLengthKb": results["packet_length_kB"],
        }

    if cue_type in {"paging", "bankers", "working_set"}:
        calculation = worked_example_lookup.get(str(source_id))
        if calculation is None or calculation.get("type") != cue_type:
            raise ValueError(
                f"{cue_type} cue ở section {section['id']} phải tham chiếu worked example cùng loại."
            )
        if cue_type == "paging":
            names = list(calculation["results"]["algorithms"])
            only = cue.get("algorithm")
            if only:
                if only not in names:
                    raise ValueError(f"Cue ở section {section['id']} chọn {only} nhưng worked example không tính thuật toán này.")
                names = [only]
            title = " · ".join(names)
        else:
            title = "Banker's Algorithm" if cue_type == "bankers" else "Working Set"
        return {
            **base,
            "type": "algorithm_simulator_scene",
            "algorithmMode": cue_type,
            "algorithmTitle": title,
            "algorithmData": calculation,
            **({"algorithmFilter": names} if cue_type == "paging" else {}),
            "caption": description,
        }

    if cue_type == "flow":
        items = cue.get("items")
        if not items:
            raise ValueError(f"Flow cue ở section {section['id']} cần danh sách items.")
        return {**base, "type": "flow_scene", "title": section["label"], "flowSteps": list(items), "caption": description,
                **({"figure": figure} if figure else {})}

    if figure and cue_type == "diagram" and not cue.get("items"):
        return {**base, "type": "bht_scene", "bhtKind": "figure", "title": section["label"], "figure": figure}

    if source_id and str(source_id) in asset_lookup:
        asset = asset_lookup[str(source_id)]
        return {**base, "type": "image", "source": asset["id"], "title": description}

    items = [str(item) for item in cue.get("items") or []]
    if cue_type == "quiz":
        return {**base, "type": "bht_scene", "bhtKind": "quiz", "title": "Đố nhanh", "text": cue.get("quiz") or description,
                **({"options": list(cue["options"])} if cue.get("options") else {})}
    if cue_type == "teaser":
        teaser = cue.get("teaser") or {"title": description}
        return {**base, "type": "bht_scene", "bhtKind": "teaser", "title": teaser["title"], "items": list(teaser.get("items") or []) or None}
    if cue_type == "code" and (cue.get("code") or cue.get("memory") or cue.get("result")):
        # Code card, byte cells and the result: each sentence lights the next line and drops the next block.
        return {**base, "type": "bht_scene", "bhtKind": "lab", "title": cue.get("hook") or section["label"],
                "items": items or None, "code": cue.get("code") or None, "memory": cue.get("memory"),
                "result": cue.get("result"), **({"hook": True} if cue.get("hook") else {})}
    if cue_type == "title":
        if cue.get("hook") and (items or cue.get("stamp")):
            # The joke told beat by beat: a shout, then chat bubbles or punchlines, then the stamp.
            return {**base, "type": "bht_scene", "bhtKind": "meme", "title": cue["hook"], "items": items or None,
                    **({"stamp": cue["stamp"]} if cue.get("stamp") else {})}
        if cue.get("hook"):
            # The hook is what stops the scroll, so it gets the big type; the video's name sits under it.
            return {**base, "type": "bht_scene", "bhtKind": "hero", "hook": True,
                    "title": cue["hook"], "subtitle": section.get("label") or description}
        return {
            **base, "type": "bht_scene", "bhtKind": "hero",
            "title": section.get("label") or description,
            "subtitle": description if description != section.get("label") else None,
        }

    if cue_type == "stat_card":
        refs = cue.get("fact_refs") or section.get("fact_refs", [])
        fact = next((fact_lookup[ref] for ref in refs if ref in fact_lookup), None)
        if fact and fact.get("value") is not None:
            return {
                **base, "type": "bht_scene", "bhtKind": "stat",
                "value": str(fact["value"]), "unit": fact.get("unit"),
                "title": section["label"], "subtitle": fact["claim"],
            }

    if cue_type == "recap" and items:
        return {**base, "type": "bht_scene", "bhtKind": "recap", "title": section["label"], "items": items, "subtitle": description,
                **({"figure": figure} if figure else {})}

    kind = {"formula": "formula", "step": "statement", "recap": "statement"}.get(cue_type, "statement")
    if figure:
        kind = "statement"
    return {
        **base, "type": "bht_scene", "bhtKind": kind,
        "title": section["label"], "text": description, "items": items or None,
        **({"figure": figure} if figure else {}),
    }


def spoken_key(word: str) -> str:
    """A word as the scenes match it: lower case, no tone marks, letters and digits only."""
    plain = unicodedata.normalize("NFD", word.casefold().replace("đ", "d"))
    return re.sub(r"[^a-z0-9]", "", "".join(ch for ch in plain if unicodedata.category(ch) != "Mn"))


CAPTION_BREAK_BEFORE = {
    "và", "là", "của", "khi", "thì", "nhưng", "để", "với", "trong", "giữa", "các", "những", "một",
    "không", "được", "sẽ", "đã", "đang", "vì", "nên", "mà", "hoặc", "hay", "từ", "cho", "theo",
    "như", "rằng", "nếu", "bằng", "ở", "tại", "sau", "trước", "rồi", "cũng", "lại", "về",
}
# Short one-line chunks, the way short-video captions read: a few words, cut at natural breaks.
CAPTION_WORDS = {"vertical_9_16": 6, "landscape_16_9": 10, "square_1_1": 7}


def caption_pages(sentence: str, limit: int) -> list[list[str]]:
    """Cut a sentence into subtitle pages: whole sentence when it fits, else at commas, else at the limit."""
    tokens = sentence.split()
    if len(tokens) <= limit:
        return [tokens]
    pages: list[list[str]] = []
    current: list[str] = []
    for token in tokens:
        current.append(token)
        clause = token.endswith((",", ";", ":"))
        if clause and len(current) >= max(4, limit // 2):
            pages.append(current)
            current = []
        elif len(current) >= limit:
            # Vietnamese words are often two syllables ("hiện tượng"), so a hard cut can split one.
            # Prefer to start the next page on a small linking word, which never belongs to the word before.
            cut = next((i for i in range(len(current) - 1, limit // 2 - 1, -1)
                        if current[i].lower().strip("\"'“”(") in CAPTION_BREAK_BEFORE
                        or current[i - 1] in ("–", "-", "—")), len(current))
            pages.append(current[:cut])
            current = current[cut:]
    if current:
        if pages and len(current) <= 3 and len(pages[-1]) + len(current) <= limit + 3:
            pages[-1].extend(current)
        else:
            pages.append(current)
    return pages


def _caption_cues(
    lesson: dict[str, Any], timeline: list[list[tuple[float, float]]], limit: int
) -> list[tuple[float, float, list[str]]]:
    cues = []
    for section, spans in zip(lesson["sections"], timeline):
        sentences = split_sentences(section["narration"]) or [section["narration"]]
        for sentence, (start, end) in zip(sentences, spans):
            pages = caption_pages(sentence, limit)
            total = sum(len(page) for page in pages)
            cursor = start
            for page in pages:
                length = (end - start) * len(page) / total
                cues.append((cursor, cursor + length, page))
                cursor += length
    return cues


def _caption_words(cues: list[tuple[float, float, list[str]]]) -> list[dict[str, Any]]:
    words: list[dict[str, Any]] = []
    for start, end, page in cues:
        weights = [max(1, len(token)) for token in page]
        cursor = start
        for index, (token, weight) in enumerate(zip(page, weights)):
            length = (end - start) * weight / sum(weights)
            words.append({
                "word": token,
                "startMs": round(cursor * 1000),
                "endMs": round((cursor + length) * 1000),
                "pageBreakAfter": index == len(page) - 1,
            })
            cursor += length
    return words


def _write_srt(cues: list[tuple[float, float, list[str]]], output: Path) -> None:
    def stamp(seconds: float) -> str:
        total_ms = round(seconds * 1000)
        hours, remaining = divmod(total_ms, 3_600_000)
        minutes, remaining = divmod(remaining, 60_000)
        seconds_int, millis = divmod(remaining, 1000)
        return f"{hours:02d}:{minutes:02d}:{seconds_int:02d},{millis:03d}"

    blocks = [
        f"{index}\n{stamp(start)} --> {stamp(end)}\n{' '.join(page)}"
        for index, (start, end, page) in enumerate(cues, start=1)
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


MASCOT_POSES = {
    "title": "think", "paging": "point", "working_set": "point", "bankers": "point",
    "network_delay": "point", "chart": "point", "flow": "explain", "step": "explain",
    "formula": "explain", "worked_example": "point", "recap": "cheer", "stat_card": "cheer", "quiz": "think",
    "code": "point", "teaser": "wave",
}
# Sections about tips or common mistakes get the surprised face ("!").
TIP_WORDS = re.compile(r"\b(mẹo|lưu ý|chú ý|dễ sai|hay sai|nhầm|bẫy|cẩn thận|tips?)\b", re.IGNORECASE)


def _mascot_poses(cue: dict[str, Any], section: dict[str, Any], section_index: int, cue_index: int,
                  last_section: bool) -> tuple[str, str | None]:
    """Mascot expression for one cut, plus an optional second one for its second half.

    The usual arc of a BHT video uses all six: wave to open, think about the question, explain the
    concept or formula, point at the worked example, look surprised at the tips, cheer at the recap.
    """
    text = " ".join(str(section.get(key) or "") for key in ("label", "narration"))
    if section_index == 0 and cue_index == 0:
        return "wave", ("think" if "?" in text else "explain")
    if cue.get("trap"):
        # The mascot holds up the "BẪY!" sign while the trap card is on screen.
        return MASCOT_POSES.get(cue["type"], "explain"), "trap"
    if last_section and cue["type"] == "recap":
        return "cheer", "snap"
    if last_section and cue["type"] in ("recap", "title", "flow", "stat_card"):
        if cue_index == 0 and TIP_WORDS.search(str(section.get("label") or "")):
            return "surprise", "cheer"
        return "cheer", None
    if TIP_WORDS.search(str(section.get("label") or "")) or (cue["type"] == "flow" and TIP_WORDS.search(text)):
        return "surprise", "explain"
    if cue["type"] == "title" and "?" in text:
        return "think", None
    return MASCOT_POSES.get(cue["type"], "explain"), None


def build_render_inputs(
    lesson: dict[str, Any],
    lesson_dir: Path,
    output_path: Path,
    *,
    render_runtime: str,
    srt_path: Path | None = None,
    output_profile: str | None = None,
) -> dict[str, Any]:
    """Build a VideoCompose payload using the explicitly approved runtime."""
    if render_runtime not in SUPPORTED_RENDER_RUNTIMES:
        supported = ", ".join(sorted(SUPPORTED_RENDER_RUNTIMES))
        raise ValueError(f"BHT Explainer hiện chỉ hỗ trợ render_runtime={supported!r}; {render_runtime!r} chưa có adapter tương thích. Không tự chuyển renderer.")
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(lesson, schema)
    lesson_dir = Path(lesson_dir).resolve()
    output_path = Path(output_path).resolve()
    profile = output_profile or lesson["output_profile"]
    if profile not in PROFILE_DIMS:
        raise ValueError(f"Khổ video không hỗ trợ: {profile}")

    voice_mode = lesson.get("voice_mode", "supplied_audio")
    audio_path, audio_duration, timeline = _prepare_voice(lesson, lesson_dir)
    timing_quality = "measured_per_sentence" if timeline else (
        "estimated_from_script" if audio_duration is None else "estimated_proportional_to_audio_duration"
    )
    if timeline is None:
        timeline = _estimated_timeline(lesson, audio_duration)
    total = audio_duration or (timeline[-1][-1][1] if timeline and timeline[-1] else 0.0)

    sections = lesson["sections"]
    bounds = []
    for index, spans in enumerate(timeline):
        start = 0.0 if index == 0 else spans[0][0] - 0.25
        end = total if index == len(timeline) - 1 else timeline[index + 1][0][0] - 0.25
        bounds.append((start, end))
    durations = [end - start for start, end in bounds]

    assets, asset_lookup = _source_assets(lesson, lesson_dir)
    facts = _fact_lookup(lesson)
    charts = {chart["id"]: chart for chart in lesson.get("charts", [])}
    worked_examples = {
        item["id"]: calculate_worked_example(item)
        for item in lesson.get("worked_examples", [])
    }

    cuts: list[dict[str, Any]] = []
    for section_index, (section, spans, (section_start, section_end)) in enumerate(zip(sections, timeline, bounds)):
        cues = section["visual_cues"]
        count, sentences = len(cues), len(spans)
        splits = [(i * sentences // count, (i + 1) * sentences // count) for i in range(count)]
        tail = 0
        while tail < count - 1 and cues[count - 1 - tail]["type"] in ("quiz", "teaser"):
            tail += 1
        if tail and sentences >= count:
            # The quick quiz and the next-episode card take one closing sentence each; the rest is the lesson card.
            head, body = count - tail, sentences - tail
            splits = [(i * body // head, (i + 1) * body // head) for i in range(head)]
            splits += [(body + j, body + j + 1) for j in range(tail)]
        for cue_index, cue in enumerate(cues):
            beats: list[float] = []
            if sentences >= count:
                first, after = splits[cue_index]
                cue_start = section_start if cue_index == 0 else spans[first][0] - 0.2
                cue_end = section_end if cue_index == count - 1 else spans[after][0] - 0.2
                beats = [round(max(0.0, spans[k][0] - cue_start), 2) for k in range(first, after)]
            else:
                share = (section_end - section_start) / count
                cue_start, cue_end = section_start + cue_index * share, section_start + (cue_index + 1) * share
            cut = _cue_cut(cue, section, cue_start, cue_end, charts, facts, asset_lookup, worked_examples)
            cut["id"] = f"{section['id']}-{cue_index + 1}"
            if beats:
                # When each sentence starts, relative to this card: the scene changes on every one.
                cut["beats"] = beats
            if section_index > 0:
                cut["progress"] = [section_index, len(sections) - 1]
            if cut.get("type") in ("bht_scene", "flow_scene", "algorithm_simulator_scene"):
                cut.setdefault("kicker", str(lesson.get("kicker") or lesson.get("title") or "")[:60])
            pose, then = _mascot_poses(cue, section, section_index, cue_index, section_index == len(sections) - 1)
            cut["mascotPose"] = pose
            if then and then != pose:
                cut["mascotThen"] = then
            if section_index == len(sections) - 1 and cut.get("bhtKind") == "recap":
                cut["snap"] = True
            if section_index == 0 and cue_index == 0 and lesson.get("episode"):
                cut["episode"] = str(lesson["episode"])[:60]
            if section_index == 0 and cue_index == 0 and cut.get("type") == "bht_scene" and cut.get("bhtKind") == "hero":
                cut["opening"] = True
                if cut.get("hook"):
                    cut["subtitle"] = str(lesson.get("title") or cut.get("subtitle") or "")[:120]
            cuts.append(pretty_cut(cut))

    scene_plan = [
        {
            "type": cut.get("type", "text_card"),
            "description": cut.get("reason", cut.get("title", cut.get("text", ""))),
            "shot_intent": "Make the current learning point visible when its narration is spoken.",
            "narrative_role": "student_to_student_explanation",
            "information_role": cut.get("type", "educational_visual"),
            "shot_language": {"shot_size": "graphic", "camera_movement": "static"},
            "hero_moment": cut.get("type") in ("hero_title", "stat_card", "pie_chart", "bar_chart", "line_chart", "bht_scene"),
        }
        for cut in cuts
    ]

    caption_cues = _caption_cues(lesson, timeline, CAPTION_WORDS[profile])
    captions = _caption_words(caption_cues)
    for cut in cuts:
        # The words spoken during this card, so a picture can land on the word that names it.
        start, end = cut["in_seconds"], cut["out_seconds"]
        cut["words"] = [{"w": spoken_key(word["word"]), "t": round(word["startMs"] / 1000 - start, 2)}
                        for word in captions if start <= word["startMs"] / 1000 < end and spoken_key(word["word"])]
    if srt_path:
        _write_srt(caption_cues, Path(srt_path))

    width, height = PROFILE_DIMS[profile]
    vertical = profile == "vertical_9_16"
    caption_props = {
        "wordsPerPage": CAPTION_WORDS[profile] + 4,
        "fontSize": 52 if vertical else 40,
        "color": "#F5F8FC",
        "highlightColor": "#FFB84D",
        "backgroundColor": "rgba(11,27,51,0.90)",
        "fontFamily": "'Be Vietnam Pro', 'Segoe UI', Arial, sans-serif",
        # Vertical: above the app's bottom bar and clear of the right-hand buttons.
        "bottomOffset": round(height * (0.13 if vertical else 0.065)),
        "wordStyle": {"textShadow": "none"},
        "inactiveWordStyle": {"opacity": 0.72},
        "boxStyle": {"border": "2px solid rgba(76,194,255,0.55)", "borderRadius": 16,
                     "maxWidth": "80%" if vertical else "74%", "padding": "12px 26px"},
        "textStyle": {"lineHeight": 1.35},
    }
    decision = {
        "render_runtime": render_runtime,
        "renderer_family": FAMILY_BY_PROFILE[profile],
        "playbook": PLAYBOOK,
        "cuts": cuts,
        "captions": captions,
        "mascot": {"enabled": bool(lesson.get("mascot", True)), "name": "MediaLab"},
        "subtitles": {
            "enabled": True,
            "source": str(Path(srt_path).resolve()) if srt_path else None,
            "caption_props": caption_props,
            "timing_quality": timing_quality,
            "human_sync_required": timing_quality != "measured_per_sentence",
        },
        "metadata": {
            "lesson_title": lesson["title"],
            "audience": lesson["audience"],
            "learning_objectives": lesson["learning_objectives"],
            "output_profile": profile,
            "resolution": f"{width}x{height}",
            "estimated_duration_seconds": round(sum(durations), 2),
            "voice_mode": voice_mode,
            "external_generation_budget_usd": 0.0,
            # No logo clip before the lesson: the video opens on the question, the outro keeps the logo.
            "brand_intro": False,
        },
    }
    result = {
        "operation": "render",
        "edit_decisions": decision,
        "scene_plan": scene_plan,
        "derived_calculations": list(worked_examples.values()),
        "asset_manifest": {"version": "1.0", "assets": assets},
        "output_path": str(output_path),
        "script_text": "\n\n".join(section["narration"] for section in lesson["sections"]),
        "fps": 30,
    }
    if srt_path:
        result["subtitle_path"] = str(Path(srt_path).resolve())
    if audio_path:
        result["audio_path"] = audio_path
    return result


def render_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Execute only the runtime explicitly carried by approved edit decisions."""
    decision = payload.get("edit_decisions")
    if not isinstance(decision, dict):
        raise ValueError("Render payload thiếu edit_decisions đã được duyệt.")
    runtime = decision.get("render_runtime")
    if runtime not in SUPPORTED_RENDER_RUNTIMES:
        supported = ", ".join(sorted(SUPPORTED_RENDER_RUNTIMES))
        raise ValueError(f"Render payload yêu cầu runtime chưa được BHT adapter hỗ trợ: {runtime!r}. Runtime hiện hỗ trợ: {supported}. Không tự chuyển renderer.")
    from tools.video.video_compose import VideoCompose
    started = time.monotonic()
    result = VideoCompose().execute(payload)
    print(f"Dựng hình và ghép logo xong sau {time.monotonic() - started:.0f} giây", flush=True)
    if not result.success:
        raise RuntimeError(result.error or "VideoCompose render thất bại.")
    return result.data or {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare or render a local BHT explainer from lesson JSON.")
    parser.add_argument("lesson", type=Path)
    parser.add_argument("--output", type=Path, required=True, help="Target MP4 path")
    parser.add_argument("--srt", type=Path, help="Optional estimated SRT output path")
    parser.add_argument("--render-runtime", choices=sorted(SUPPORTED_RENDER_RUNTIMES), required=True, help="Runtime explicitly approved in the production proposal")
    parser.add_argument("--write-inputs", type=Path, help="Optional: write VideoCompose render JSON to this path")
    parser.add_argument("--render", action="store_true", help="Run the local Remotion/VideoCompose render now")
    parser.add_argument("--profile", choices=sorted(PROFILE_DIMS), help="Override the lesson's output_profile (dọc 9:16 hoặc ngang 16:9)")
    args = parser.parse_args()

    lesson, lesson_dir = load_lesson(args.lesson)
    payload = build_render_inputs(lesson, lesson_dir, args.output, render_runtime=args.render_runtime, srt_path=args.srt, output_profile=args.profile)
    if args.write_inputs:
        args.write_inputs.parent.mkdir(parents=True, exist_ok=True)
        args.write_inputs.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"MediaLab render inputs: {args.write_inputs}")
    print(f"Renderer: {payload['edit_decisions']['renderer_family']}")
    print(f"Duration estimate: {payload['edit_decisions']['metadata']['estimated_duration_seconds']:.1f}s")
    if args.render:
        result = render_payload(payload)
        print(f"MediaLab render completed: {args.output}")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("Preview mode: JSON inputs prepared. Re-run with --render to render locally.")
    if payload["edit_decisions"]["subtitles"]["timing_quality"] != "measured_per_sentence":
        print("Caption timing is estimated; synchronize against final voice before publication.")
    return 0



if __name__ == "__main__":
    raise SystemExit(main())
