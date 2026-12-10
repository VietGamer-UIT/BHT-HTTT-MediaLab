import json
from pathlib import Path

import jsonschema
import yaml

from lib.pipeline_loader import load_pipeline
from styles.playbook_loader import load_playbook


ROOT = Path(__file__).resolve().parents[2]


def test_bht_explainer_pipeline_references_existing_skills_and_playbook():
    pipeline = load_pipeline("bht-explainer")
    playbook = load_playbook("bht-educational-motion")

    assert pipeline["name"] == "bht-explainer"
    assert pipeline["orchestration"]["budget_default_usd"] == 0.0
    assert "bht-educational-motion" in pipeline["compatible_playbooks"]["recommended"]
    assert playbook["identity"]["name"] == "BHT Educational Motion"
    assert playbook["asset_generation"]["diagram_style"].startswith("precise SVG")
    asset_skill = (ROOT / "skills" / "pipelines" / "bht-explainer" / "asset-director.md").read_text(encoding="utf-8")
    edit_skill = (ROOT / "skills" / "pipelines" / "bht-explainer" / "edit-director.md").read_text(encoding="utf-8")
    assert "Do not call paid image/video/TTS generation" in asset_skill
    assert "Piper" in edit_skill and "never switch to English" not in edit_skill.lower()
    assert playbook["visual_language"]["color_palette"]["background"] == "#FBF8F2"

    for skill in pipeline["required_skills"]:
        if skill.startswith("pipelines/bht-explainer/"):
            assert (ROOT / "skills" / skill).with_suffix(".md").is_file()

    renderer = (ROOT / "tools" / "video" / "video_compose.py").read_text(encoding="utf-8")
    remotion_root = (ROOT / "remotion-composer" / "src" / "Root.tsx").read_text(encoding="utf-8")
    for family, composition in [
        ("bht-explainer-vertical", "BHTExplainerVertical"),
        ("bht-explainer-landscape", "BHTExplainerLandscape"),
        ("bht-explainer-square", "BHTExplainerSquare"),
    ]:
        assert f'"{family}": "{composition}"' in renderer
        assert f'id="{composition}"' in remotion_root
    assert '"bht-educational-motion": {' in remotion_root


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


def test_bht_lesson_schema_rejects_non_vietnamese_input():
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
