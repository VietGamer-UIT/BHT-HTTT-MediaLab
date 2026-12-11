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
    assert playbook["audio"]["language"] == "vi"
    assert playbook["audio"]["cloud_tts"] is False
    assert playbook["asset_generation"]["default_mode"] == "local-code-first"
    assert playbook["asset_generation"]["remote_image_generation"] is False
    assert playbook["asset_generation"]["remote_video_generation"] is False
    assert playbook["asset_generation"]["diagram_style"].startswith("precise SVG")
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
        "voice_mode": "silent",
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



def test_bht_proposal_and_edit_schemas_accept_all_locked_output_profiles():
    proposal_schema = json.loads(
        (ROOT / "schemas" / "artifacts" / "proposal_packet.schema.json").read_text(encoding="utf-8")
    )
    edit_schema = json.loads(
        (ROOT / "schemas" / "artifacts" / "edit_decisions.schema.json").read_text(encoding="utf-8")
    )
    jsonschema.Draft202012Validator.check_schema(proposal_schema)
    jsonschema.Draft202012Validator.check_schema(edit_schema)

    profiles = {
        "vertical_9_16": "bht-explainer-vertical",
        "landscape_16_9": "bht-explainer-landscape",
        "square_1_1": "bht-explainer-square",
    }
    for output_profile, renderer_family in profiles.items():
        proposal = {
            "version": "1.0",
            "concept_options": [
                {
                    "id": f"c{index}",
                    "title": f"Concept {index}",
                    "hook": "Why does this principle matter?",
                    "narrative_structure": "tutorial",
                    "visual_approach": "A progressive, data-grounded diagram sequence.",
                    "target_duration_seconds": 60,
                    "why_this_works": "It explains the researched learning objective step by step.",
                }
                for index in range(1, 4)
            ],
            "selected_concept": {
                "concept_id": "c1",
                "rationale": "Recommended for user review; approval is still pending.",
            },
            "production_plan": {
                "pipeline": "bht-explainer",
                "stages": [
                    {
                        "stage": "proposal",
                        "tools": [
                            {
                                "tool_name": "video_compose",
                                "role": "Discover local rendering engines.",
                                "available": True,
                            }
                        ],
                        "approach": "Use the actual local runtime availability response.",
                    }
                ],
                "delivery_promise": {
                    "promise_type": "data_explainer",
                    "motion_required": True,
                    "tone_mode": "educational",
                    "quality_floor": "presentable",
                },
                "renderer_family": renderer_family,
                "render_runtime": "remotion",
                "composition_mode": "templated",
                "output_profile": output_profile,
                "fps": 30,
            },
            "cost_estimate": {
                "total_estimated_usd": 0.0,
                "line_items": [],
                "budget_cap_usd": 0.0,
                "budget_verdict": "within_budget",
            },
            "approval": {"status": "pending"},
        }
        jsonschema.validate(proposal, proposal_schema)

        edit_decisions = {
            "version": "1.0",
            "cuts": [],
            "renderer_family": renderer_family,
            "render_runtime": "remotion",
            "composition_mode": "templated",
            "output_profile": output_profile,
            "fps": 30,
        }
        jsonschema.validate(edit_decisions, edit_schema)
