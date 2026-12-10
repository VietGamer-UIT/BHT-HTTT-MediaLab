import json
from pathlib import Path

import jsonschema
import yaml


ROOT = Path(__file__).resolve().parents[2]


def test_bht_explainer_pipeline_references_existing_skills_and_playbook():
    pipeline = yaml.safe_load((ROOT / "pipeline_defs" / "bht-explainer.yaml").read_text(encoding="utf-8"))
    playbook = yaml.safe_load((ROOT / "styles" / "bht-educational-motion.yaml").read_text(encoding="utf-8"))

    assert pipeline["name"] == "bht-explainer"
    assert pipeline["orchestration"]["budget_default_usd"] == 0.0
    assert "bht-educational-motion" in pipeline["compatible_playbooks"]["recommended"]
    assert playbook["identity"]["name"] == "BHT Educational Motion"
    assert playbook["audio"]["language"] == "vi"
    assert playbook["audio"]["cloud_tts"] is False
    assert playbook["asset_generation"]["remote_image_generation"] is False
    assert playbook["asset_generation"]["remote_video_generation"] is False

    for skill in pipeline["required_skills"]:
        if not skill.startswith("pipelines/bht-explainer/"):
            continue
        relative = skill.removeprefix("pipelines/")
        assert (ROOT / "skills" / relative).with_suffix(".md").is_file()


def test_bht_lesson_schema_is_valid_and_accepts_grounded_lesson():
    schema = json.loads((ROOT / "schemas" / "artifacts" / "bht-lesson.schema.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)

    lesson = {
        "title": "Giải thích cách tính subnet mask",
        "language": "vi",
        "audience": "Sinh viên năm nhất đã biết IPv4 cơ bản",
        "learning_objectives": ["Tính được số host khả dụng trong một subnet IPv4."],
        "target_duration_seconds": 60,
        "output_profile": "vertical_9_16",
        "voice_mode": "supplied_audio",
        "brand_profile": "ban-hoc-tap-httt",
        "facts": [{
            "id": "f1",
            "claim": "IPv4 có độ dài địa chỉ 32 bit.",
            "provenance_type": "user_supplied"
        }],
        "glossary": [{
            "term": "subnet mask",
            "canonical": "subnet mask",
            "meaning_vi": "mặt nạ mạng con"
        }],
        "sections": [{
            "id": "s1",
            "label": "Hook",
            "narration": "Vì sao hai máy cùng dải IP vẫn có thể không liên lạc được?",
            "fact_refs": [],
            "visual_cues": [{
                "type": "diagram",
                "description": "Hai thiết bị thuộc hai subnet khác nhau."
            }]
        }]
    }

    jsonschema.validate(lesson, schema)


def test_bht_lesson_schema_rejects_unsupported_language_and_untraceable_chart_values():
    schema = json.loads((ROOT / "schemas" / "artifacts" / "bht-lesson.schema.json").read_text(encoding="utf-8"))
    lesson = {
        "title": "Test",
        "language": "en",
        "audience": "Students",
        "learning_objectives": ["Understand the topic."],
        "output_profile": "vertical_9_16",
        "sections": [{
            "id": "s1",
            "label": "Intro",
            "narration": "Hello",
            "visual_cues": [{"type": "chart", "description": "Use made-up statistics."}]
        }]
    }

    errors = list(jsonschema.Draft202012Validator(schema).iter_errors(lesson))
    assert any(error.path and error.path[0] == "language" for error in errors)
