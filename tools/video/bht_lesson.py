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

import yaml
import subprocess
from pathlib import Path
from typing import Any

import jsonschema

from tools.video.bht_algorithms import calculate_worked_example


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


def _prepare_voice(lesson: dict[str, Any], lesson_dir: Path) -> tuple[str | None, float | None]:
    """Resolve a supplied recording or synthesize locally with a Vietnamese Piper voice."""
    voice_mode = lesson.get("voice_mode", "supplied_audio")
    if voice_mode == "silent":
        return None, None

    if voice_mode == "supplied_audio":
        voice_value = lesson.get("voice_path")
        if not voice_value:
            raise ValueError("voice_mode=supplied_audio cần voice_path.")
        voice_path = Path(voice_value)
        if not voice_path.is_absolute():
            voice_path = lesson_dir / voice_path
        voice_path = voice_path.resolve()
        return str(voice_path), _audio_duration(voice_path)

    if voice_mode == "local_piper":
        model = str(lesson.get("voice_model") or "").strip()
        if not model:
            brand_path = ROOT / "assets" / "branding" / "ban-hoc-tap-httt" / "brand.yaml"
            brand_data = yaml.safe_load(brand_path.read_text(encoding="utf-8")) if brand_path.is_file() else {}
            model = str((brand_data or {}).get("narration", {}).get("voice") or "").strip()
        if not model:
            raise ValueError("Không tìm thấy voice tiếng Việt mặc định trong BHT brand profile; khai báo voice_model trong lesson.")

        model_name = Path(model).name.casefold()
        if not model_name.startswith("vi_vn-"):
            raise ValueError(
                "MediaLab chỉ nhận Piper voice model tiếng Việt vi_VN-; "
                "không tự chuyển sang giọng tiếng Anh."
            )
        generated_dir = lesson_dir / "medialab-work"
        generated_dir.mkdir(parents=True, exist_ok=True)
        narration_path = generated_dir / "narration-vi.wav"
        from tools.audio.piper_tts import PiperTTS

        result = PiperTTS().execute({
            "text": "\n\n".join(
                section["narration"].strip() for section in lesson["sections"]
            ),
            "model": model,
            "length_scale": float(lesson.get("voice_length_scale", 1.0)),
            "sentence_silence": float(lesson.get("voice_sentence_silence", 0.3)),
            "output_path": str(narration_path),
        })
        if not result.success:
            raise RuntimeError(result.error or "Piper TTS không tạo được voice.")
        return str(narration_path), _audio_duration(narration_path)

    raise ValueError(f"voice_mode không hợp lệ: {voice_mode}")


def _section_durations(lesson: dict[str, Any], audio_duration: float | None) -> list[float]:
    sections = lesson["sections"]
    raw = [
        float(section.get("estimated_duration_seconds") or max(2.5, len(section["narration"].split()) / 2.6))
        for section in sections
    ]
    target = audio_duration or float(lesson.get("target_duration_seconds") or sum(raw))
    scale = target / max(sum(raw), 0.001)
    return [duration * scale for duration in raw]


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
        return {"type": "bar_chart", "chartData": values, **base}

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
        return {**base, "type": "flow_scene", "title": section["label"], "flowSteps": list(items), "caption": description}

    if source_id and str(source_id) in asset_lookup:
        asset = asset_lookup[str(source_id)]
        return {**base, "type": "image", "source": asset["id"], "title": description}

    if cue_type == "title":
        return {
            **base, "type": "hero_title",
            "text": section.get("label") or description,
            "heroSubtitle": description,
            "accentColor": "#4CC2FF",
            "textColor": "#F5F8FC",
        }

    if cue_type == "stat_card":
        refs = cue.get("fact_refs") or section.get("fact_refs", [])
        fact = next((fact_lookup[ref] for ref in refs if ref in fact_lookup), None)
        if fact and fact.get("value") is not None:
            return {
                **base, "type": "stat_card",
                "stat": str(fact["value"]) + (f" {fact['unit']}" if fact.get("unit") else ""),
                "subtitle": fact["claim"],
                "accentColor": "#FFB84D",
                "backgroundColor": "#0B1B33",
                "color": "#F5F8FC",
            }

    if cue_type == "step":
        return {
            **base, "type": "callout", "title": section["label"],
            "text": description, "callout_type": "info",
            "backgroundColor": "#14294A", "textColor": "#F5F8FC",
        }

    return {
        **base, "type": "text_card",
        "text": description,
        "fontSize": 30 if cue_type in ("formula", "worked_example", "recap") else 26,
        "color": "#F5F8FC",
        "backgroundColor": "#0B1B33",
    }


def _split_sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part.strip()]

def _caption_words(lesson: dict[str, Any], durations: list[float]) -> list[dict[str, Any]]:
    words: list[dict[str, Any]] = []
    cursor = 0.0
    for section, duration in zip(lesson["sections"], durations):
        sentences = _split_sentences(section["narration"]) or [section["narration"]]
        weights = [max(1, len(sentence.split())) for sentence in sentences]
        total_weight = sum(weights)
        sentence_cursor = cursor
        for sentence, weight in zip(sentences, weights):
            tokens = re.findall(r"\S+", sentence.strip())
            sentence_duration = duration * weight / total_weight
            if not tokens:
                sentence_cursor += sentence_duration
                continue
            word_duration = sentence_duration / len(tokens)
            for index, token in enumerate(tokens):
                start = sentence_cursor + index * word_duration
                end = sentence_cursor + (index + 1) * word_duration
                words.append({
                    "word": token,
                    "startMs": round(start * 1000),
                    "endMs": round(end * 1000),
                    "pageBreakAfter": index == len(tokens) - 1,
                })
            sentence_cursor += sentence_duration
        cursor += duration
    return words

def _write_srt(sections: list[dict[str, Any]], durations: list[float], output: Path) -> None:
    def stamp(seconds: float) -> str:
        total_ms = round(seconds * 1000)
        hours, remaining = divmod(total_ms, 3_600_000)
        minutes, remaining = divmod(remaining, 60_000)
        seconds_int, millis = divmod(remaining, 1000)
        return f"{hours:02d}:{minutes:02d}:{seconds_int:02d},{millis:03d}"

    cursor = 0.0
    cues = []
    cue_index = 1
    for section, duration in zip(sections, durations):
        sentences = _split_sentences(section["narration"]) or [section["narration"].strip()]
        weights = [max(1, len(sentence.split())) for sentence in sentences]
        total_weight = sum(weights)
        sentence_cursor = cursor
        for sentence, weight in zip(sentences, weights):
            sentence_duration = duration * weight / total_weight
            cues.append(
                f"{cue_index}\n{stamp(sentence_cursor)} --> {stamp(sentence_cursor + sentence_duration)}\n{sentence}"
            )
            cue_index += 1
            sentence_cursor += sentence_duration
        cursor += duration
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n\n".join(cues) + "\n", encoding="utf-8")

def build_render_inputs(
    lesson: dict[str, Any],
    lesson_dir: Path,
    output_path: Path,
    *,
    render_runtime: str,
    srt_path: Path | None = None,
) -> dict[str, Any]:
    """Build a VideoCompose payload using the explicitly approved runtime."""
    if render_runtime not in SUPPORTED_RENDER_RUNTIMES:
        supported = ", ".join(sorted(SUPPORTED_RENDER_RUNTIMES))
        raise ValueError(f"BHT Explainer hiện chỉ hỗ trợ render_runtime={supported!r}; {render_runtime!r} chưa có adapter tương thích. Không tự chuyển renderer.")
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(lesson, schema)
    lesson_dir = Path(lesson_dir).resolve()
    output_path = Path(output_path).resolve()

    voice_mode = lesson.get("voice_mode", "supplied_audio")
    audio_path, audio_duration = _prepare_voice(lesson, lesson_dir)

    durations = _section_durations(lesson, audio_duration)
    assets, asset_lookup = _source_assets(lesson, lesson_dir)
    facts = _fact_lookup(lesson)
    charts = {chart["id"]: chart for chart in lesson.get("charts", [])}
    worked_examples = {
        item["id"]: calculate_worked_example(item)
        for item in lesson.get("worked_examples", [])
    }

    cuts: list[dict[str, Any]] = []
    section_start = 0.0
    for section, section_duration in zip(lesson["sections"], durations):
        cues = section["visual_cues"]
        cue_share = section_duration / len(cues)
        for cue_index, cue in enumerate(cues):
            cue_start = section_start + cue_index * cue_share
            cue_end = section_start + (cue_index + 1) * cue_share
            cut = _cue_cut(
                cue,
                section,
                cue_start,
                cue_end,
                charts,
                facts,
                asset_lookup,
                worked_examples,
            )
            cut["id"] = f"{section['id']}-{cue_index + 1}"
            cuts.append(cut)
        section_start += section_duration

    scene_plan = [
        {
            "type": cut.get("type", "text_card"),
            "description": cut.get("reason", cut.get("title", cut.get("text", ""))),
            "shot_intent": "Make the current learning point visible when its narration is spoken.",
            "narrative_role": "student_to_student_explanation",
            "information_role": cut.get("type", "educational_visual"),
            "shot_language": {"shot_size": "graphic", "camera_movement": "static"},
            "hero_moment": cut.get("type") in ("hero_title", "stat_card", "pie_chart", "bar_chart", "line_chart"),
        }
        for cut in cuts
    ]

    captions = _caption_words(lesson, durations)
    if srt_path:
        _write_srt(lesson["sections"], durations, Path(srt_path))

    profile = lesson["output_profile"]
    width, height = PROFILE_DIMS[profile]
    caption_props = {
        "wordsPerPage": 5 if profile == "landscape_16_9" else 4,
        "fontSize": 32 if profile == "vertical_9_16" else 30,
        "color": "#F5F8FC",
        "highlightColor": "#FFB84D",
        "backgroundColor": "rgba(11,27,51,0.88)",
        "fontFamily": "Arial, Noto Sans, sans-serif",
        "bottomOffset": round(height * 0.10),
        "wordStyle": {"textShadow": "none"},
        "inactiveWordStyle": {"opacity": 0.48},
        "boxStyle": {"border": "1px solid #4CC2FF", "borderRadius": 12},
    }
    decision = {
        "render_runtime": render_runtime,
        "renderer_family": FAMILY_BY_PROFILE[profile],
        "playbook": PLAYBOOK,
        "cuts": cuts,
        "captions": captions,
        "subtitles": {
            "enabled": True,
            "source": str(Path(srt_path).resolve()) if srt_path else None,
            "caption_props": caption_props,
            "timing_quality": "estimated_from_script" if audio_duration is None else "estimated_proportional_to_audio_duration",
            "human_sync_required": True,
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
    result = VideoCompose().execute(payload)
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
    args = parser.parse_args()

    lesson, lesson_dir = load_lesson(args.lesson)
    payload = build_render_inputs(lesson, lesson_dir, args.output, render_runtime=args.render_runtime, srt_path=args.srt)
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
    print("Caption timing is estimated; synchronize against final voice before publication.")
    return 0



if __name__ == "__main__":
    raise SystemExit(main())
