from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.video.bht_accuracy import calculate_network_delay
from tools.video import bht_explainer_pipeline as pipeline


INPUTS = {
    "total_delay_ms": 5,
    "bitrate_mbps": 20,
    "distance_km": 300,
    "propagation_speed_m_s": 300_000_000,
}


def test_network_delay_reference_result_and_reverse_checks():
    result = calculate_network_delay(INPUTS, example_id="network-delay")
    assert result["results"] == {
        "total_delay_ms": 5,
        "propagation_delay_ms": 1,
        "transmission_delay_ms": 4,
        "packet_length_bits": 80_000,
        "packet_length_bytes": 10_000,
        "packet_length_kB": 10,
        "bits_per_byte": 8,
        "decimal_bytes_per_kB": 1000,
    }
    assert all(result["checks"].values())
    assert result["provenance_type"] == "derived_calculation"
    assert [step["id"] for step in result["steps"]] == [
        "propagation-delay", "transmission-delay", "packet-length", "byte-conversion"
    ]


@pytest.mark.parametrize(
    "inputs",
    [
        {**INPUTS, "total_delay_ms": True},
        {**INPUTS, "bitrate_mbps": float("inf")},
        {**INPUTS, "distance_km": 0},
        {**INPUTS, "propagation_speed_m_s": -1},
        {**INPUTS, "unknown": 1},
        {key: value for key, value in INPUTS.items() if key != "distance_km"},
    ],
)
def test_calculator_rejects_invalid_inputs(inputs):
    with pytest.raises(ValueError):
        calculate_network_delay(inputs, example_id="invalid")


def test_calculator_rejects_total_delay_not_greater_than_propagation():
    with pytest.raises(ValueError, match="lớn hơn propagation delay"):
        calculate_network_delay({**INPUTS, "total_delay_ms": 0.5}, example_id="invalid")


def test_calculator_does_not_round_fractional_packet_bits():
    values = {
        "total_delay_ms": 1.0005,
        "bitrate_mbps": 1,
        "distance_km": 300,
        "propagation_speed_m_s": 300_000_000,
    }
    with pytest.raises(ValueError, match="số nguyên bit"):
        calculate_network_delay(values, example_id="fractional")


def lesson_fixture(*, script_status="draft", calculation_status="draft"):
    facts = [
        ("fact-total", "Tổng delay là 5 ms.", 5, "ms"),
        ("fact-rate", "Bitrate là 20 Mbps.", 20, "Mbps"),
        ("fact-distance", "Khoảng cách là 300 km.", 300, "km"),
        ("fact-speed", "Tốc độ lan truyền là 3 × 10^8 m/s.", 300_000_000, "m/s"),
    ]
    return {
        "title": "Phân biệt Transmission và Propagation Delay",
        "language": "vi",
        "audience": "Sinh viên UIT đã biết các đại lượng cơ bản trong mạng máy tính.",
        "learning_objectives": [
            "Phân biệt transmission delay và propagation delay.",
            "Tính được kích thước gói tin từ tổng thời gian trễ.",
        ],
        "target_duration_seconds": 30,
        "output_profile": "vertical_9_16",
        "voice_mode": "silent",
        "brand_profile": "ban-hoc-tap-httt",
        "sources": [{
            "id": "source-problem",
            "title": "Đề bài do người dùng cung cấp",
            "kind": "other",
            "locator": "Prompt input",
        }],
        "facts": [
            {
                "id": item[0], "claim": item[1], "value": item[2],
                "unit": item[3], "provenance_type": "user_supplied",
            }
            for item in facts
        ],
        "worked_examples": [{
            "id": "network-delay",
            "type": "network_delay",
            "inputs": INPUTS,
            "fact_refs": [item[0] for item in facts],
            "source_refs": ["source-problem"],
        }],
        "script_review": {"status": script_status},
        "calculation_review": {"status": calculation_status},
        "sections": [{
            "id": "solve",
            "label": "Tính kích thước packet",
            "narration": (
                "Propagation Delay là thời gian tín hiệu đi qua khoảng cách giữa hai router. "
                "Transmission Delay là thời gian đưa toàn bộ bit của packet lên đường truyền. "
                "Ta tính riêng hai đại lượng rồi lấy bitrate nhân với Transmission Delay "
                "để tìm kích thước packet."
            ),
            "estimated_duration_seconds": 30,
            "fact_refs": [item[0] for item in facts],
            "source_refs": ["source-problem"],
            "visual_cues": [{
                "type": "network_delay",
                "description": "Minh họa riêng hai thành phần delay giữa hai router.",
                "source_id": "network-delay",
            }],
        }],
    }


def write_lesson(tmp_path: Path, lesson: dict) -> Path:
    path = tmp_path / "lesson.json"
    path.write_text(json.dumps(lesson, ensure_ascii=False), encoding="utf-8")
    return path


def test_network_delay_cue_uses_calculator_output_and_preserves_provenance(tmp_path):
    path = write_lesson(tmp_path, lesson_fixture())
    prepared = pipeline.prepare_pipeline(
        path, tmp_path / "out.mp4", tmp_path / "artifacts", render_runtime="remotion"
    )
    cut = prepared["payload"]["edit_decisions"]["cuts"][0]
    assert cut["type"] == "network_delay_scene"
    assert cut["transmissionDelayMs"] == 4
    assert cut["propagationDelayMs"] == 1
    assert cut["packetLengthBits"] == 80_000
    assert cut["packetLengthBytes"] == 10_000
    scene = prepared["scene_plan"][0]
    assert scene["calculation_id"] == "network-delay"
    assert scene["calculation_provenance"] == "derived_calculation"
    assert scene["fact_refs"] == ["fact-distance", "fact-rate", "fact-speed", "fact-total"]
    assert scene["source_refs"] == ["source-problem"]
    artifact = json.loads((tmp_path / "artifacts" / "calculations.json").read_text(encoding="utf-8"))
    assert artifact["calculations"][0]["results"]["packet_length_kB"] == 10


def test_network_calculation_requires_its_own_approval_before_render(tmp_path):
    lesson = lesson_fixture(script_status="approved", calculation_status="draft")
    path = write_lesson(tmp_path, lesson)
    prepared = pipeline.prepare_pipeline(
        path, tmp_path / "out.mp4", tmp_path / "artifacts", render_runtime="remotion"
    )
    assert prepared["qa_report"]["status"] == "needs_review"
    assert {
        check["name"]: check["status"]
        for check in prepared["qa_report"]["checks"]
    }["calculation_human_approval"] == "needs_review"
    with pytest.raises(PermissionError, match="calculation_review.status"):
        pipeline.render_prepared(prepared)
    manifest = json.loads((tmp_path / "artifacts" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["stages"]["render"]["status"] == "awaiting_human"
    assert manifest["calculation_review"]["status"] == "draft"


def test_network_delay_cue_rejects_unknown_example_reference():
    lesson = lesson_fixture()
    lesson["sections"][0]["visual_cues"][0]["source_id"] = "missing-example"
    with pytest.raises(ValueError, match="worked example không tồn tại"):
        pipeline.validate_lesson_contract(lesson)


def test_network_delay_contract_rejects_inconsistent_total_delay():
    lesson = lesson_fixture()
    lesson["worked_examples"][0]["inputs"]["total_delay_ms"] = 0.5
    with pytest.raises(ValueError, match="lớn hơn propagation delay"):
        pipeline.validate_lesson_contract(lesson)
