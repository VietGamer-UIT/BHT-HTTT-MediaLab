"""Source-grounded BHT Explainer orchestration built on the shared MediaLab renderer.

This module validates lesson provenance and chart data, plans scenes, generates
Vietnamese sentence captions, persists a path-safe job manifest, and delegates
rendering to the existing VideoCompose/Remotion path. It does not perform
research or fabricate citations. Caption timestamps remain estimates until a
human aligns and reviews them against the final narration.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import jsonschema

from tools.video.bht_algorithms import calculate_worked_example
from tools.video.bht_alignment import align_vietnamese_audio, write_aligned_srt

from lecture.job_manifest import new_manifest, safe_artifact_path, save_manifest
from tools.video.bht_lesson import (
    PROFILE_DIMS,
    SUPPORTED_RENDER_RUNTIMES,
    build_render_inputs,
    load_lesson,
    render_payload,
)

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "schemas" / "artifacts" / "bht-lesson.schema.json"
SRT_TIMESTAMP = re.compile(
    r"^(?P<h>\d{2}):(?P<m>\d{2}):(?P<s>\d{2}),(?P<ms>\d{3})$"
)


def _read_schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def _validate_schema(lesson: dict[str, Any]) -> None:
    schema = _read_schema()
    validator = jsonschema.Draft202012Validator(
        schema, format_checker=jsonschema.FormatChecker()
    )
    errors = sorted(validator.iter_errors(lesson), key=lambda item: list(item.path))
    if errors:
        details = "; ".join(
            f"{'.'.join(str(part) for part in error.path) or '<root>'}: {error.message}"
            for error in errors[:8]
        )
        raise ValueError(f"Lesson artifact không hợp lệ: {details}")


def _source_index(lesson: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Build only from explicit lesson sources and source metadata supplied on facts."""
    result: dict[str, dict[str, Any]] = {}
    for source in lesson.get("sources", []):
        source_id = source["id"]
        if source_id in result:
            raise ValueError(f"Source id bị trùng: {source_id}")
        result[source_id] = dict(source)

    # Backwards-compatible source fields on a fact are real supplied provenance.
    # Normalize them to a source record without inventing publisher/date metadata.
    for fact in lesson.get("facts", []):
        source_url = fact.get("source_url")
        source_title = fact.get("source_title")
        if source_url and source_title:
            source_id = f"fact-source-{fact['id']}"
            result.setdefault(
                source_id,
                {
                    "id": source_id,
                    "title": source_title,
                    "publisher": None,
                    "url": source_url,
                    "published_at": fact.get("source_date"),
                    "retrieved_at": None,
                    "kind": "reference",
                    "locator": fact.get("note"),
                },
            )
    return result


def validate_lesson_contract(lesson: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Validate referential integrity and data constraints beyond JSON Schema."""
    _validate_schema(lesson)

    facts_list = lesson.get("facts", [])
    facts = {item["id"]: item for item in facts_list}
    if len(facts) != len(facts_list):
        raise ValueError("Fact id phải duy nhất.")

    sources = _source_index(lesson)
    declared_source_ids = {item["id"] for item in lesson.get("sources", [])}
    for fact in facts_list:
        for source_id in fact.get("source_ids", []):
            if source_id not in declared_source_ids:
                raise ValueError(
                    f"Fact {fact['id']} tham chiếu source không tồn tại: {source_id}"
                )
        if fact.get("provenance_type") == "verified_source":
            has_legacy_source = bool(fact.get("source_title") and fact.get("source_url"))
            has_registry_source = bool(fact.get("source_ids"))
            if not (has_legacy_source or has_registry_source):
                raise ValueError(
                    f"Fact {fact['id']} được đánh dấu verified_source nhưng không có nguồn."
                )
        if fact.get("provenance_type") in {"ai_inference", "unverified"} and not fact.get("note"):
            raise ValueError(
                f"Fact {fact['id']} cần note giải thích vì sao nội dung chưa được xác minh."
            )

    def check_fact_refs(owner: str, refs: list[str]) -> None:
        for ref in refs:
            if ref not in facts:
                raise ValueError(f"{owner} tham chiếu fact không tồn tại: {ref}")

    def check_source_refs(owner: str, refs: list[str]) -> None:
        for ref in refs:
            if ref not in declared_source_ids:
                raise ValueError(f"{owner} tham chiếu source không tồn tại: {ref}")

    chart_index: dict[str, dict[str, Any]] = {}
    for chart in lesson.get("charts", []):
        chart_id = chart["id"]
        if chart_id in chart_index:
            raise ValueError(f"Chart id bị trùng: {chart_id}")
        chart_index[chart_id] = chart
        categories = chart.get("categories", [])
        if not categories or any(not str(item).strip() for item in categories):
            raise ValueError(f"Chart {chart_id} cần categories không rỗng.")
        if len(set(categories)) != len(categories):
            raise ValueError(f"Chart {chart_id} có category bị trùng.")
        series = chart.get("series", [])
        if not series:
            raise ValueError(f"Chart {chart_id} cần ít nhất một series.")
        for item in series:
            values = item.get("values", [])
            if len(values) != len(categories):
                raise ValueError(
                    f"Chart {chart_id}: số values không khớp số categories."
                )
            for value in values:
                if value is None:
                    continue
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ValueError(
                        f"Chart {chart_id} chỉ chấp nhận số hữu hạn hoặc null."
                    )
                if not math.isfinite(float(value)):
                    raise ValueError(f"Chart {chart_id} chứa NaN hoặc Infinity.")
        if chart["type"] in {"bar", "line"} and any(
            value is not None and value < 0
            for item in series
            for value in item["values"]
        ):
            raise ValueError(
                f"Chart {chart_id} hiện không hỗ trợ giá trị âm; "
                "renderer BHT đang dùng trục y bắt đầu từ 0."
            )
        if chart["type"] == "bar":
            if not any(value is not None for item in series for value in item["values"]):
                raise ValueError(f"Bar chart {chart_id} không có dữ liệu.")
        elif chart["type"] == "line":
            for item in series:
                valid = [value for value in item["values"] if value is not None]
                if len(valid) < 2:
                    raise ValueError(
                        f"Line chart {chart_id} cần ít nhất hai điểm hợp lệ cho mỗi series."
                    )
        elif chart["type"] == "pie":
            if len(series) != 1:
                raise ValueError(f"Pie chart {chart_id} hiện cần đúng một series.")
            values = [value for value in series[0]["values"] if value is not None]
            if not values or any(value < 0 for value in values) or sum(values) <= 0:
                raise ValueError(
                    f"Pie chart {chart_id} cần dữ liệu không âm có tổng lớn hơn 0."
                )
        check_fact_refs(f"Chart {chart_id}", chart.get("fact_refs", []))
        check_source_refs(f"Chart {chart_id}", chart.get("source_refs", []))

    for section in lesson.get("sections", []):
        check_fact_refs(
            f"Section {section['id']}", section.get("fact_refs", [])
        )
        check_source_refs(
            f"Section {section['id']}", section.get("source_refs", [])
        )
        for cue in section.get("visual_cues", []):
            owner = f"Visual cue trong section {section['id']}"
            check_fact_refs(owner, cue.get("fact_refs", []))
            check_source_refs(owner, cue.get("source_refs", []))
            if cue["type"] == "chart":
                chart_id = cue.get("source_id")
                if not chart_id or chart_id not in chart_index:
                    raise ValueError(
                        f"{owner} loại chart phải tham chiếu chart id hợp lệ."
                    )

    worked_example_index: dict[str, dict[str, Any]] = {}
    for example in lesson.get("worked_examples", []):
        example_id = example["id"]
        if example_id in worked_example_index:
            raise ValueError(f"Worked example id bị trùng: {example_id}")
        check_fact_refs(
            f"Worked example {example_id}", example.get("fact_refs", [])
        )
        check_source_refs(
            f"Worked example {example_id}", example.get("source_refs", [])
        )
        worked_example_index[example_id] = calculate_worked_example(example)

    for section in lesson.get("sections", []):
        for cue in section.get("visual_cues", []):
            if cue["type"] in {"network_delay", "paging", "bankers", "working_set"}:
                example_id = cue.get("source_id")
                if not example_id or example_id not in worked_example_index:
                    raise ValueError(
                        f"Visual cue worked example không tồn tại: {example_id!r}."
                    )

    return sources


def _fact_source_refs(
    fact: dict[str, Any], source_index: dict[str, dict[str, Any]]
) -> list[str]:
    refs = list(fact.get("source_ids", []))
    if fact.get("source_title") and fact.get("source_url"):
        legacy_id = f"fact-source-{fact['id']}"
        if legacy_id in source_index:
            refs.append(legacy_id)
    return sorted(set(refs))


def _fact_status(fact: dict[str, Any]) -> str:
    provenance = fact.get("provenance_type", "unverified")
    return {
        "verified_source": "source_declared_verified_by_author",
        "user_supplied": "user_supplied_review",
        "illustrative_example": "illustrative_example",
        "ai_inference": "ai_inference_review",
        "unverified": "unverified_review",
    }.get(provenance, "unverified_review")


def build_scene_plan(
    lesson: dict[str, Any],
    payload: dict[str, Any],
    source_index: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Enrich adapter cuts with contiguous timing and fact/source traceability."""
    sections = lesson["sections"]
    cuts = payload["edit_decisions"]["cuts"]
    base_scenes = payload.get("scene_plan", [])
    expected_count = sum(len(section["visual_cues"]) for section in sections)
    if len(cuts) != expected_count or len(base_scenes) != expected_count:
        raise ValueError(
            f"Scene mapping không đầy đủ: {len(cuts)} cuts, "
            f"{len(base_scenes)} base scenes, {expected_count} cues."
        )

    facts = {item["id"]: item for item in lesson.get("facts", [])}
    charts = {item["id"]: item for item in lesson.get("charts", [])}
    worked_examples = {
        item["id"]: item for item in lesson.get("worked_examples", [])
    }
    calculations = {
        item["id"]: item for item in payload.get("derived_calculations", [])
    }
    scene_plan: list[dict[str, Any]] = []
    cut_index = 0
    previous_end = 0.0

    for section in sections:
        for _cue_index, cue in enumerate(section["visual_cues"]):
            cut = cuts[cut_index]
            start = float(cut["in_seconds"])
            end = float(cut["out_seconds"])
            if abs(start - previous_end) > 0.002:
                raise ValueError(
                    f"Cut {cut.get('id')} có gap/overlap trong scene timeline."
                )
            if end <= start:
                raise ValueError(f"Cut {cut.get('id')} có duration không hợp lệ.")

            fact_refs = set(section.get("fact_refs", []))
            fact_refs.update(cue.get("fact_refs", []))
            chart_id = cue.get("source_id") if cue["type"] == "chart" else None
            calculation_id = (
                cue.get("source_id")
                if cue["type"] in {"network_delay", "paging", "bankers", "working_set"}
                else None
            )
            if chart_id:
                fact_refs.update(charts[chart_id].get("fact_refs", []))
            if calculation_id:
                fact_refs.update(
                    worked_examples[calculation_id].get("fact_refs", [])
                )
            refs = set(section.get("source_refs", []))
            refs.update(cue.get("source_refs", []))
            if chart_id:
                refs.update(charts[chart_id].get("source_refs", []))
            if calculation_id:
                refs.update(
                    worked_examples[calculation_id].get("source_refs", [])
                )

            fact_provenance = []
            for fact_id in sorted(fact_refs):
                fact = facts[fact_id]
                refs.update(_fact_source_refs(fact, source_index))
                fact_provenance.append(
                    {
                        "fact_id": fact_id,
                        "provenance_type": fact["provenance_type"],
                        "review_status": _fact_status(fact),
                        "source_refs": _fact_source_refs(fact, source_index),
                        "note": fact.get("note"),
                    }
                )
            source_refs = sorted(refs)
            source_provenance = [
                source_index[source_id]
                for source_id in source_refs
                if source_id in source_index
            ]
            statuses = [item["review_status"] for item in fact_provenance]
            review_status = (
                "needs_review"
                if any(status.endswith("_review") for status in statuses)
                else "grounded_or_user_supplied"
            )

            cut.update(
                {
                    "fact_refs": sorted(fact_refs),
                    "source_refs": source_refs,
                    "source_provenance": source_provenance,
                    "content_review_status": review_status,
                }
            )
            base_scene = base_scenes[cut_index]
            scene_plan.append(
                {
                    **base_scene,
                    "scene_id": cut["id"],
                    "section_id": section["id"],
                    "start_seconds": round(start, 4),
                    "end_seconds": round(end, 4),
                    "duration_seconds": round(end - start, 4),
                    "narration_cue": section["narration"],
                    "narration_timing": (
                        "word_level_forced_alignment"
                        if payload["edit_decisions"]["subtitles"]["timing_quality"] == "forced_alignment_whisperx_local"
                        else "section_level_estimate_not_forced_alignment"
                    ),
                    "visual_purpose": cue["description"],
                    "visual_type": cue["type"],
                    "chart_id": chart_id,
                    "calculation_id": calculation_id,
                    "calculation_provenance": (
                        calculations[calculation_id]["provenance_type"]
                        if calculation_id
                        else None
                    ),
                    "asset_source_id": cue.get("source_id")
                    if cue["type"] not in {"chart", "network_delay", "paging", "bankers", "working_set"}
                    else None,
                    "fact_refs": sorted(fact_refs),
                    "fact_provenance": fact_provenance,
                    "source_refs": source_refs,
                    "sources": source_provenance,
                    "content_review_status": review_status,
                    "subtitle_timing_provenance": payload["edit_decisions"][
                        "subtitles"
                    ]["timing_quality"],
                    "transition": "template_default",
                }
            )
            previous_end = end
            cut_index += 1

    expected_duration = float(
        payload["edit_decisions"]["metadata"]["estimated_duration_seconds"]
    )
    if not scene_plan or abs(scene_plan[0]["start_seconds"]) > 0.002:
        raise ValueError("Scene plan không bắt đầu tại 0 giây.")
    if abs(previous_end - expected_duration) > 0.02:
        raise ValueError("Scene plan không bao phủ hết thời lượng narration dự kiến.")
    return scene_plan


def _resolve_piper_model(lesson: dict[str, Any]) -> str:
    """Fail closed unless the Piper CLI and a local Vietnamese model are present."""
    model = str(lesson.get("voice_model") or "").strip()
    if not model:
        import yaml

        brand_path = (
            ROOT
            / "assets"
            / "branding"
            / "ban-hoc-tap-httt"
            / "brand.yaml"
        )
        brand = (
            yaml.safe_load(brand_path.read_text(encoding="utf-8"))
            if brand_path.is_file()
            else {}
        )
        narration = (brand or {}).get("narration", {})
        model = str(narration.get("piper_voice") or narration.get("voice") or "").strip()

    if not model:
        raise RuntimeError(
            "Không tìm thấy Piper voice tiếng Việt; khai báo voice_model trong lesson."
        )
    if not Path(model).name.casefold().startswith("vi_vn-"):
        raise ValueError(
            "BHT Explainer chỉ nhận Piper voice model vi_VN-; không fallback tiếng Anh."
        )

    from tools.audio.piper_tts import PiperTTS
    from tools.base_tool import ToolStatus

    piper = PiperTTS()
    if piper.get_status() != ToolStatus.AVAILABLE:
        raise RuntimeError(
            "Piper CLI chưa sẵn sàng. Cài Piper và chạy lại; không gọi cloud TTS thay thế."
        )
    if not piper.vouches_for_model(model):
        raise FileNotFoundError(
            f"Không tìm thấy local Piper model '{model}'. Hãy cài model tiếng Việt trước; "
            "pipeline không tự tải model."
        )
    lesson["voice_model"] = model
    return model


def _write_json(root: Path, relative: str, data: Any) -> Path:
    target = safe_artifact_path(root, relative)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{target.name}-", suffix=".tmp", dir=target.parent
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, target)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    return target


def _srt_seconds(value: str) -> float:
    match = SRT_TIMESTAMP.fullmatch(value.strip())
    if not match:
        raise ValueError(f"SRT timestamp không hợp lệ: {value}")
    parts = {key: int(number) for key, number in match.groupdict().items()}
    if parts["m"] > 59 or parts["s"] > 59:
        raise ValueError(f"SRT timestamp ngoài miền hợp lệ: {value}")
    return (
        parts["h"] * 3600
        + parts["m"] * 60
        + parts["s"]
        + parts["ms"] / 1000
    )


def validate_srt(path: Path) -> list[dict[str, Any]]:
    """Validate sentence-level SRT structure and monotonic timing."""
    if not path.is_file():
        raise FileNotFoundError(f"Không tìm thấy subtitle SRT: {path}")
    text = path.read_text(encoding="utf-8-sig")
    blocks = [block.strip() for block in re.split(r"\n\s*\n", text) if block.strip()]
    cues: list[dict[str, Any]] = []
    previous_end = 0.0
    for index, block in enumerate(blocks, 1):
        lines = block.splitlines()
        if len(lines) < 3 or lines[0].strip() != str(index):
            raise ValueError(f"SRT cue {index} có cấu trúc hoặc số thứ tự không hợp lệ.")
        pair = lines[1].split(" --> ")
        if len(pair) != 2:
            raise ValueError(f"SRT cue {index} thiếu time range.")
        start, end = _srt_seconds(pair[0]), _srt_seconds(pair[1])
        if end <= start or start < previous_end - 0.001:
            raise ValueError(f"SRT cue {index} có timing overlap hoặc không hợp lệ.")
        caption = "\n".join(lines[2:]).strip()
        if not caption:
            raise ValueError(f"SRT cue {index} không có text.")
        cues.append({"index": index, "start": start, "end": end, "text": caption})
        previous_end = end
    if not cues:
        raise ValueError("SRT không có cue.")
    return cues


def _artifact_record(manifest: dict[str, Any], relative: str, kind: str) -> None:
    record = {"path": relative, "type": kind}
    if record not in manifest["artifacts"]:
        manifest["artifacts"].append(record)


def _persist(
    artifacts_dir: Path, manifest: dict[str, Any], qa_report: dict[str, Any]
) -> None:
    _write_json(artifacts_dir, "qa-report.json", qa_report)
    _artifact_record(manifest, "qa-report.json", "qa_report")
    _artifact_record(manifest, "manifest.json", "lesson_manifest")
    save_manifest(artifacts_dir, manifest)


def prepare_pipeline(
    lesson_path: Path,
    output_path: Path,
    artifacts_dir: Path,
    *,
    render_runtime: str,
    srt_path: Path | None = None,
    require_forced_alignment: bool = False,
) -> dict[str, Any]:
    """Validate and prepare a complete, reviewable BHT lesson render package."""
    if render_runtime not in SUPPORTED_RENDER_RUNTIMES:
        raise ValueError(
            f"BHT Explainer hiện hỗ trợ {sorted(SUPPORTED_RENDER_RUNTIMES)}; "
            "không tự chuyển renderer."
        )

    lesson, lesson_dir = load_lesson(Path(lesson_path))
    sources = validate_lesson_contract(lesson)
    voice_model = None
    if lesson.get("voice_mode", "supplied_audio") == "local_piper":
        voice_model = _resolve_piper_model(lesson)

    root = Path(artifacts_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    output = Path(output_path).resolve()
    subtitle_output = Path(srt_path).resolve() if srt_path else root / "subtitles.vi.srt"
    subtitle_output.parent.mkdir(parents=True, exist_ok=True)
    payload = build_render_inputs(
        lesson,
        lesson_dir,
        output,
        render_runtime=render_runtime,
        srt_path=subtitle_output,
    )
    narration_text = "\n\n".join(
        section["narration"] for section in lesson["sections"]
    )
    alignment: dict[str, Any] = {
        "status": "not_requested",
        "provider": None,
        "reason": "Lesson không có audio; caption timing ước lượng từ script.",
        "words": [],
    }
    audio_path = payload.get("audio_path")
    if audio_path:
        alignment = align_vietnamese_audio(Path(audio_path), narration_text)
        if alignment.get("status") == "aligned":
            payload["edit_decisions"]["captions"] = alignment["words"]
            payload["edit_decisions"]["subtitles"]["timing_quality"] = "forced_alignment_whisperx_local"
            payload["edit_decisions"]["subtitles"]["alignment_provider"] = alignment.get("provider")
            payload["edit_decisions"]["subtitles"]["human_sync_required"] = True
            write_aligned_srt(alignment["words"], subtitle_output)
        else:
            payload["edit_decisions"]["subtitles"]["alignment_status"] = "unavailable"
            payload["edit_decisions"]["subtitles"]["alignment_reason"] = alignment.get("reason")
    if require_forced_alignment and alignment.get("status") != "aligned":
        raise RuntimeError(
            "Bắt buộc forced alignment nhưng WhisperX/local Vietnamese alignment model chưa khả dụng: "
            + str(alignment.get("reason") or alignment.get("status"))
        )
    scenes = build_scene_plan(lesson, payload, sources)
    payload["scene_plan"] = scenes
    calculation_artifact = {
        "provenance_type": "derived_calculation",
        "calculations": payload.get("derived_calculations", []),
    }

    caption_artifact = {
        "language": "vi",
        "cues": payload["edit_decisions"]["captions"],
        "timing_provenance": payload["edit_decisions"]["subtitles"]["timing_quality"],
        "alignment": alignment.get("provider") if alignment.get("status") == "aligned" else "estimated_from_section_and_sentence_duration",
        "alignment_status": alignment.get("status"),
        "alignment_reason": alignment.get("reason"),
        "aligned_word_count": alignment.get("aligned_word_count", 0),
        "expected_word_count": alignment.get("expected_word_count", 0),
        "word_level_alignment_exact": alignment.get("status") == "aligned",
        "human_sync_required": True,
    }
    subtitle_cues = validate_srt(subtitle_output)
    source_artifact = {
        "sources": list(sources.values()),
        "facts": [
            {
                "id": fact["id"],
                "claim": fact["claim"],
                "provenance_type": fact["provenance_type"],
                "source_refs": _fact_source_refs(fact, sources),
                "review_status": _fact_status(fact),
                "note": fact.get("note"),
            }
            for fact in lesson.get("facts", [])
        ],
    }

    script_review = lesson.get("script_review", {})
    script_status = script_review.get("status", "draft")
    voice_mode = lesson.get("voice_mode", "supplied_audio")
    calculations_approved = (
        not calculation_artifact["calculations"]
        or lesson.get("calculation_review", {}).get("status") == "approved"
    )
    qa_report = {
        "schema_version": "1.0",
        "status": (
            "prepared"
            if script_status == "approved" and calculations_approved
            else "needs_review"
        ),
        "checks": [
            {"name": "lesson_schema", "status": "passed"},
            {"name": "source_and_fact_references", "status": "passed"},
            {"name": "chart_values_and_shape", "status": "passed"},
            {
                "name": "derived_calculations_recomputed",
                "status": "passed" if calculation_artifact["calculations"] else "not_applicable",
                "calculation_count": len(calculation_artifact["calculations"]),
            },
            {
                "name": "calculation_human_approval",
                "status": (
                    "not_applicable"
                    if not calculation_artifact["calculations"]
                    else (
                        "passed"
                        if lesson.get("calculation_review", {}).get("status") == "approved"
                        else "needs_review"
                    )
                ),
            },
            {"name": "scene_plan_coverage", "status": "passed"},
            {"name": "subtitle_structure", "status": "passed", "cue_count": len(subtitle_cues)},
            {
                "name": "script_human_approval",
                "status": "passed" if script_status == "approved" else "needs_review",
            },
            {
                "name": "narration",
                "status": "not_requested" if voice_mode == "silent" else "prepared",
            },
        ],
        "human_review": {
            "script_accuracy": "approved" if script_status == "approved" else "pending",
            "calculation_accuracy": (
                "not_applicable"
                if not calculation_artifact["calculations"]
                else (
                    "approved"
                    if lesson.get("calculation_review", {}).get("status") == "approved"
                    else "pending"
                )
            ),
            "technical_terms": "pending",
            "narration_listening": "pending" if voice_mode != "silent" else "not_applicable",
            "subtitle_sync_and_proofreading": "pending",
            "visual_watch_through": "pending",
            "source_and_permissions_review": "pending",
        },
        "timing_limitations": [
            *([] if alignment.get("status") == "aligned" else [
                "Caption/SRT timing is estimated from script section and sentence lengths.",
                "Local forced alignment is unavailable for this render.",
            ]),
            "Even forced alignment requires human subtitle proofreading before publication.",
        ],
    }

    manifest = new_manifest([str(Path(lesson_path).resolve())])
    manifest["status"] = "created"
    manifest["input_files"][0]["status"] = "validated"
    manifest["inspection"] = {
        "status": "completed",
        "results": [{"kind": "lesson_json", "status": "valid"}],
    }
    manifest["lesson"] = {
        "title": lesson["title"],
        "language": "vi",
        "audience": lesson["audience"],
        "learning_objectives": lesson["learning_objectives"],
        "output_profile": lesson["output_profile"],
        "target_duration_seconds": lesson.get("target_duration_seconds"),
    }
    manifest["sources"] = source_artifact
    manifest["script"] = {
        "status": script_status,
        "review_required_before_render": True,
        "reviewed_by": script_review.get("reviewed_by"),
        "reviewed_at": script_review.get("reviewed_at"),
    }
    calculation_review = lesson.get("calculation_review", {})
    manifest["calculation_review"] = {
        "status": calculation_review.get("status", "draft")
        if calculation_artifact["calculations"]
        else "not_applicable",
        "reviewed_by": calculation_review.get("reviewed_by"),
        "reviewed_at": calculation_review.get("reviewed_at"),
        "review_required_before_render": bool(calculation_artifact["calculations"]),
    }
    manifest["calculations"] = {
        "status": "prepared",
        "count": len(calculation_artifact["calculations"]),
        "path": "calculations.json",
    }
    narration_path = payload.get("audio_path")
    manifest["narration"] = {
        "status": "not_requested" if voice_mode == "silent" else "prepared",
        "language": "vi",
        "mode": voice_mode,
        "provider": "vieneu" if voice_mode == "local_tts" else "piper" if voice_mode == "local_piper" else (
            "supplied" if voice_mode == "supplied_audio" else None
        ),
        "voice_model": voice_model,
        "audio_path": narration_path,
        "duration_seconds": payload["edit_decisions"]["metadata"]["estimated_duration_seconds"],
    }
    manifest["scene_plan"] = {
        "status": "prepared",
        "scene_count": len(scenes),
        "path": "scene-plan.json",
    }
    manifest["subtitle_generation"] = {
        "status": "prepared",
        "language": "vi",
        "path": str(subtitle_output),
        "cue_count": len(subtitle_cues),
        "timing_provenance": caption_artifact["timing_provenance"],
        "alignment_status": caption_artifact["alignment_status"],
        "alignment_provider": alignment.get("provider"),
    }
    manifest["rendering"] = {
        "status": "prepared",
        "runtime": render_runtime,
        "output_path": str(output),
        "resolution": payload["edit_decisions"]["metadata"]["resolution"],
        "fps": payload["fps"],
        "artifacts": [],
    }
    manifest["qa"] = {
        "status": "needs_review",
        "checks": qa_report["checks"],
        "problems": [],
        "human_review": qa_report["human_review"],
    }
    if script_status != "approved":
        manifest["warnings"].append(
            "Script đang ở trạng thái draft; phải được con người duyệt trước khi render."
        )
    if any(
        item["review_status"] in {"ai_inference_review", "unverified_review"}
        for item in source_artifact["facts"]
    ):
        manifest["warnings"].append(
            "Có fact suy luận/chưa xác minh; kiểm tra QA report và scene provenance."
        )

    for relative, data, kind in (
        ("lesson.json", lesson, "lesson_artifact"),
        ("sources.json", source_artifact, "source_provenance"),
        ("calculations.json", calculation_artifact, "derived_calculations"),
        ("scene-plan.json", scenes, "scene_plan"),
        ("captions.json", caption_artifact, "captions"),
        ("render-input.json", payload, "render_payload"),
    ):
        _write_json(root, relative, data)
        _artifact_record(manifest, relative, kind)
    if subtitle_output.is_relative_to(root):
        _artifact_record(manifest, subtitle_output.relative_to(root).as_posix(), "subtitle_srt")
    else:
        manifest["warnings"].append(
            "SRT được lưu ngoài artifacts directory; đường dẫn tuyệt đối được ghi trong manifest."
        )
    _persist(root, manifest, qa_report)

    return {
        "lesson": lesson,
        "payload": payload,
        "artifacts_dir": root,
        "output_path": output,
        "manifest": manifest,
        "qa_report": qa_report,
        "caption_artifact": caption_artifact,
        "alignment": alignment,
        "scene_plan": scenes,
        "subtitle_path": subtitle_output,
    }


def _probe_render(path: Path) -> dict[str, Any]:
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=45,
    )
    if proc.returncode != 0:
        raise RuntimeError("FFprobe không đọc được video đầu ra.")
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("FFprobe trả về JSON không hợp lệ.") from exc
    streams = data.get("streams", [])
    videos = [item for item in streams if item.get("codec_type") == "video"]
    audios = [item for item in streams if item.get("codec_type") == "audio"]
    if not videos:
        raise RuntimeError("Video đầu ra không có video stream.")
    duration = float((data.get("format") or {}).get("duration") or 0)
    if not math.isfinite(duration) or duration <= 0:
        raise RuntimeError("Thời lượng video đầu ra không hợp lệ.")
    def stream_duration(stream: dict[str, Any], fallback: float) -> float:
        raw_duration = stream.get("duration")
        if raw_duration is None:
            return fallback
        try:
            value = float(raw_duration)
        except (TypeError, ValueError):
            return fallback
        return value if math.isfinite(value) and value > 0 else fallback

    return {
        "duration_seconds": duration,
        "video_duration_seconds": stream_duration(videos[0], duration),
        "audio_duration_seconds": stream_duration(audios[0], duration) if audios else None,
        "width": int(videos[0].get("width") or 0),
        "height": int(videos[0].get("height") or 0),
        "video_codec": videos[0].get("codec_name"),
        "audio_present": bool(audios),
        "audio_codec": audios[0].get("codec_name") if audios else None,
    }


def _decode_render(path: Path) -> None:
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60 * 60,
    )
    if proc.returncode != 0:
        raise RuntimeError("FFmpeg full-decode QA thất bại.")


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_render_qa(prepared: dict[str, Any]) -> dict[str, Any]:
    """Probe and fully decode the real output; this is machine QA, not human approval."""
    output = Path(prepared["output_path"])
    lesson = prepared["lesson"]
    if not output.is_file() or output.stat().st_size <= 0:
        raise FileNotFoundError("Render không tạo được MP4 đầu ra hợp lệ.")

    info = _probe_render(output)
    _decode_render(output)
    expected_size = PROFILE_DIMS[lesson["output_profile"]]
    content_duration = float(
        prepared["payload"]["edit_decisions"]["metadata"]["estimated_duration_seconds"]
    )
    edit_decisions = prepared["payload"]["edit_decisions"]
    branding_padding = _branding_padding_seconds(edit_decisions)
    # Root.tsx appends a one-second tail by default for the final fade;
    # brand intro/outro cards are then concatenated around the content render.
    render_tail_padding = float(prepared["payload"].get("tailPaddingSeconds", 1.0))
    expected_duration = content_duration + branding_padding + render_tail_padding
    duration_tolerance = max(2.0, expected_duration * 0.10)
    duration_delta = abs(info["duration_seconds"] - expected_duration)
    audio_required = lesson.get("voice_mode", "supplied_audio") != "silent"
    audio_duration = info["audio_duration_seconds"]
    audio_video_delta = (
        abs(float(audio_duration) - info["video_duration_seconds"])
        if audio_required and audio_duration is not None
        else None
    )
    checks = [
        {"name": "file_exists_nonzero", "status": "passed", "bytes": output.stat().st_size},
        {"name": "ffprobe_video_stream", "status": "passed", "video_codec": info["video_codec"]},
        {
            "name": "resolution",
            "status": "passed" if (info["width"], info["height"]) == expected_size else "failed",
            "expected": f"{expected_size[0]}x{expected_size[1]}",
            "actual": f"{info['width']}x{info['height']}",
        },
        {
            "name": "rendered_duration",
            "status": "passed" if duration_delta <= duration_tolerance else "needs_review",
            "expected_seconds": round(expected_duration, 3),
            "content_seconds": round(content_duration, 3),
            "branding_padding_seconds": round(branding_padding, 3),
            "render_tail_padding_seconds": round(render_tail_padding, 3),
            "actual_seconds": info["duration_seconds"],
            "tolerance_seconds": duration_tolerance,
        },
        {"name": "full_decode", "status": "passed"},
        {
            "name": "audio_stream",
            "status": "passed" if not audio_required or info["audio_present"] else "failed",
            "required": audio_required,
            "present": info["audio_present"],
        },
    ]
    if audio_required and audio_video_delta is not None:
        checks.append(
            {
                "name": "audio_video_duration_delta",
                "status": "passed" if audio_video_delta <= 1.0 else "needs_review",
                "delta_seconds": round(audio_video_delta, 4),
            }
        )
    subtitle_cues = validate_srt(Path(prepared["subtitle_path"]))
    subtitle_in_bounds = subtitle_cues[-1]["end"] <= info["duration_seconds"] + 0.05
    checks.extend(
        [
            {
                "name": "subtitle_structure",
                "status": "passed",
                "cue_count": len(subtitle_cues),
                "timing_provenance": prepared["payload"]["edit_decisions"]["subtitles"]["timing_quality"],
            },
            {
                "name": "subtitle_video_bounds",
                "status": "passed" if subtitle_in_bounds else "failed",
                "last_caption_end_seconds": subtitle_cues[-1]["end"],
                "video_duration_seconds": info["duration_seconds"],
            },
        ]
    )
    machine_failed = any(check["status"] == "failed" for check in checks)
    human_review = {
        "script_accuracy": "pending",
        "calculation_accuracy": (
            "not_applicable"
            if not prepared["payload"].get("derived_calculations")
            else (
                "approved"
                if lesson.get("calculation_review", {}).get("status") == "approved"
                else "pending"
            )
        ),
        "technical_terms": "pending",
        "narration_listening": "pending" if info["audio_present"] else "not_applicable",
        "subtitle_sync_and_proofreading": "pending",
        "visual_watch_through": "pending",
        "source_and_permissions_review": "pending",
    }
    return {
        "schema_version": "1.0",
        "status": "failed" if machine_failed else "needs_human_review",
        "output": str(output),
        "output_sha256": _file_sha256(output),
        "media": info,
        "checks": checks,
        "human_review": human_review,
        "timing_limitations": [
            "A successful full decode does not verify that the visuals teach the intended concept.",
            *([] if prepared.get("caption_artifact", {}).get("alignment_status") == "aligned"
              else ["Caption timing remains estimated; local forced alignment was unavailable."]),
            "Human subtitle proofreading remains required.",
        ],
    }


def _branding_padding_seconds(edit_decisions: dict[str, Any]) -> float:
    """Return the configured BHT intro/outro time added after the content render."""
    from lib.branding import load_brand

    brand = load_brand(edit_decisions)
    if brand is None:
        return 0.0
    total = 0.0
    for name in ("intro", "outro"):
        section = brand.get(name) or {}
        if section.get("enabled"):
            seconds = float(section.get("seconds") or 0.0)
            if not math.isfinite(seconds) or seconds < 0:
                raise ValueError(f"Brand {name} duration must be a finite non-negative number.")
            total += seconds
    return total


def render_prepared(prepared: dict[str, Any]) -> dict[str, Any]:
    """Run a pre-approved lesson with the shared renderer and persist all outcomes."""
    lesson = prepared["lesson"]
    manifest = prepared["manifest"]
    root = prepared["artifacts_dir"]
    approval = lesson.get("script_review", {}).get("status", "draft")
    has_calculations = bool(prepared["payload"].get("derived_calculations"))
    calculation_status = lesson.get("calculation_review", {}).get("status", "draft")
    blockers = []
    if approval != "approved":
        blockers.append("script_review.status phải là approved")
    if has_calculations and calculation_status != "approved":
        blockers.append("calculation_review.status phải là approved")
    if blockers:
        manifest["status"] = "running"
        manifest["script"]["status"] = approval
        if has_calculations:
            manifest["calculation_review"]["status"] = calculation_status
        manifest["stages"]["render"] = {
            "status": "awaiting_human",
            "reason": "; ".join(blockers),
        }
        blocked_checks = []
        if approval != "approved":
            blocked_checks.append({"name": "script_human_approval", "status": "blocked"})
        if has_calculations and calculation_status != "approved":
            blocked_checks.append(
                {"name": "calculation_human_approval", "status": "blocked"}
            )
        report = {
            **prepared["qa_report"],
            "status": "awaiting_human_approval",
            "checks": prepared["qa_report"]["checks"] + blocked_checks,
        }
        _persist(root, manifest, report)
        raise PermissionError("Chưa render: " + "; ".join(blockers) + ".")

    try:
        from tools.video.video_compose import VideoCompose

        runtime_info = VideoCompose().get_info().get("render_engines", {})
        if runtime_info.get("remotion") is not True:
            raise RuntimeError(
                "Remotion runtime chưa sẵn sàng; cài dependencies theo hướng dẫn. "
                "Không tự fallback sang runtime khác."
            )
        result = render_payload(prepared["payload"])
        output = Path(prepared["output_path"])
        qa = run_render_qa(prepared)
        qa["renderer_report"] = {
            "final_review_status": result.get("final_review_status"),
            "has_final_review": isinstance(result.get("final_review"), dict),
        }
        manifest["rendering"]["status"] = (
            "failed" if qa["status"] == "failed" else "completed"
        )
        manifest["rendering"]["renderer_result"] = {
            "final_review_status": result.get("final_review_status"),
            "has_final_review": isinstance(result.get("final_review"), dict),
        }
        if qa["status"] == "failed":
            manifest["status"] = "failed"
            manifest["qa"] = {
                "status": "failed",
                "checks": qa["checks"],
                "problems": [
                    item["name"] for item in qa["checks"] if item["status"] == "failed"
                ],
                "human_review": qa["human_review"],
            }
        else:
            manifest["status"] = "completed"
            manifest["qa"] = {
                "status": "needs_review",
                "checks": qa["checks"],
                "problems": [],
                "human_review": qa["human_review"],
            }
        manifest["stages"]["render"] = {
            "status": manifest["rendering"]["status"],
        }
        try:
            relative_output = output.relative_to(root).as_posix()
            _artifact_record(manifest, relative_output, "rendered_video")
            manifest["rendering"]["artifacts"] = [
                relative_output,
                "qa-report.json",
            ]
        except ValueError:
            manifest["warnings"].append(
                "MP4 đầu ra nằm ngoài artifacts directory; manifest lưu output_path tuyệt đối."
            )
            manifest["rendering"]["artifacts"] = ["qa-report.json"]
        _persist(root, manifest, qa)
        return {"render_result": result, "qa_report": qa, "manifest": manifest}
    except Exception as exc:
        manifest["status"] = "failed"
        manifest["rendering"]["status"] = "failed"
        manifest["stages"]["render"] = {
            "status": "failed",
            "error_type": type(exc).__name__,
        }
        failed_report = {
            "schema_version": "1.0",
            "status": "failed",
            "checks": [
                {
                    "name": "render_or_qa",
                    "status": "failed",
                    "error_type": type(exc).__name__,
                }
            ],
            "human_review": prepared["qa_report"].get("human_review", {}),
        }
        manifest["qa"] = {
            "status": "failed",
            "checks": failed_report["checks"],
            "problems": [type(exc).__name__],
            "human_review": failed_report["human_review"],
        }
        _persist(root, manifest, failed_report)
        raise


def run_pipeline(
    lesson_path: Path,
    output_path: Path,
    artifacts_dir: Path,
    *,
    render_runtime: str,
    render: bool = False,
    srt_path: Path | None = None,
    require_forced_alignment: bool = False,
) -> dict[str, Any]:
    prepared = prepare_pipeline(
        lesson_path,
        output_path,
        artifacts_dir,
        render_runtime=render_runtime,
        srt_path=srt_path,
        require_forced_alignment=require_forced_alignment,
    )
    if not render:
        return prepared
    return render_prepared(prepared)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate and prepare a source-grounded local BHT Explainer lesson."
    )
    parser.add_argument("lesson", type=Path, help="Lesson JSON artifact")
    parser.add_argument("--output", type=Path, required=True, help="Target MP4 path")
    parser.add_argument(
        "--artifacts-dir",
        type=Path,
        required=True,
        help="Directory for lesson, scene, caption, SRT, QA and manifest artifacts",
    )
    parser.add_argument(
        "--render-runtime",
        choices=sorted(SUPPORTED_RENDER_RUNTIMES),
        required=True,
        help="Approved renderer; this Phase 4A adapter supports Remotion only",
    )
    parser.add_argument("--srt", type=Path, help="Optional SRT destination")
    parser.add_argument(
        "--require-forced-alignment",
        action="store_true",
        help="Fail preparation if installed offline WhisperX alignment is unavailable.",
    )
    parser.add_argument(
        "--render",
        action="store_true",
        help="Render only after script_review.status is approved",
    )
    args = parser.parse_args()
    result = run_pipeline(
        args.lesson,
        args.output,
        args.artifacts_dir,
        render_runtime=args.render_runtime,
        render=args.render,
        srt_path=args.srt,
        require_forced_alignment=args.require_forced_alignment,
    )
    print(f"Artifacts: {result['artifacts_dir']}")
    print(f"Scene count: {len(result['scene_plan'])}")
    print(f"QA report: {result['artifacts_dir'] / 'qa-report.json'}")
    if args.render:
        print(f"Render: {result['output_path']}")
        print(f"Machine QA: {result['qa_report']['status']}")
        print("Human watch-through and approval remain required.")
        if result["qa_report"]["status"] == "failed":
            return 2
    else:
        print("Prepared only. Review lesson.json/scene-plan.json and approve the script before --render.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
