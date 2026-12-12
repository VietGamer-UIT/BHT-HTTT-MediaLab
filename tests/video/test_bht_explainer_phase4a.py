from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.video import bht_explainer_pipeline as pipeline


def lesson_fixture(*, review_status: str = "draft") -> dict:
    return {
        "title": "Đọc biểu đồ cơ bản",
        "language": "vi",
        "audience": "Sinh viên UIT",
        "learning_objectives": ["Đọc được giá trị và so sánh dữ liệu trong biểu đồ."],
        "target_duration_seconds": 30,
        "output_profile": "vertical_9_16",
        "voice_mode": "silent",
        "brand_profile": "ban-hoc-tap-httt",
        "metadata": {"course": "Nhập môn Hệ thống Thông tin", "subject": "Data literacy"},
        "sources": [
            {
                "id": "src-dataset",
                "title": "Bảng dữ liệu do người dùng cung cấp",
                "publisher": None,
                "url": None,
                "published_at": None,
                "retrieved_at": None,
                "kind": "user_document",
                "locator": "Sheet 1",
            }
        ],
        "script_review": {"status": review_status},
        "facts": [
            {
                "id": "fact-sales",
                "claim": "Giá trị mẫu của nhóm A là 12 đơn vị.",
                "value": 12,
                "unit": "đơn vị",
                "provenance_type": "verified_source",
                "source_ids": ["src-dataset"],
            },
            {
                "id": "fact-open",
                "claim": "Đây là nhận định đang chờ kiểm chứng.",
                "provenance_type": "unverified",
                "note": "Chưa tìm được tài liệu xác nhận.",
            },
        ],
        "sections": [
            {
                "id": "intro",
                "label": "Đọc dữ liệu",
                "narration": "Biểu đồ giúp chúng ta so sánh dữ liệu. Hãy quan sát giá trị của nhóm A.",
                "estimated_duration_seconds": 30,
                "fact_refs": ["fact-sales"],
                "source_refs": ["src-dataset"],
                "visual_cues": [
                    {
                        "type": "title",
                        "description": "Giới thiệu mục tiêu bài học có một nhận định cần rà soát.",
                        "fact_refs": ["fact-open"],
                    },
                    {
                        "type": "chart",
                        "description": "So sánh các giá trị được cung cấp.",
                        "source_id": "chart-sales",
                        "fact_refs": ["fact-sales"],
                    },
                ],
            }
        ],
        "charts": [
            {
                "id": "chart-sales",
                "type": "bar",
                "title": "Giá trị theo nhóm",
                "categories": ["A", "B"],
                "series": [{"name": "Mẫu", "values": [12, 8]}],
                "fact_refs": ["fact-sales"],
                "source_refs": ["src-dataset"],
            }
        ],
    }


def write_lesson(tmp_path: Path, lesson: dict) -> Path:
    path = tmp_path / "lesson.json"
    path.write_text(json.dumps(lesson, ensure_ascii=False), encoding="utf-8")
    return path


def test_schema_accepts_explicit_sources_and_script_review(tmp_path):
    path = write_lesson(tmp_path, lesson_fixture())
    loaded, _ = pipeline.load_lesson(path)
    sources = pipeline.validate_lesson_contract(loaded)
    assert sources["src-dataset"]["title"] == "Bảng dữ liệu do người dùng cung cấp"
    assert loaded["script_review"]["status"] == "draft"


def test_schema_rejects_verified_fact_without_source(tmp_path):
    lesson = lesson_fixture()
    lesson["facts"][0].pop("source_ids")
    path = write_lesson(tmp_path, lesson)
    with pytest.raises(Exception):
        pipeline.load_lesson(path)


def test_referential_validation_rejects_unknown_source_and_fact(tmp_path):
    lesson = lesson_fixture()
    lesson["sections"][0]["source_refs"] = ["made-up-source"]
    with pytest.raises(ValueError, match="source không tồn tại"):
        pipeline.validate_lesson_contract(lesson)

    lesson = lesson_fixture()
    lesson["sections"][0]["fact_refs"] = ["made-up-fact"]
    with pytest.raises(ValueError, match="fact không tồn tại"):
        pipeline.validate_lesson_contract(lesson)


@pytest.mark.parametrize("bad_value", [float("nan"), float("inf"), -float("inf"), True])
def test_chart_validation_rejects_non_finite_or_boolean_values(bad_value):
    lesson = lesson_fixture()
    lesson["charts"][0]["series"][0]["values"][0] = bad_value
    with pytest.raises(ValueError):
        pipeline.validate_lesson_contract(lesson)


@pytest.mark.parametrize("values", [[0, 0], [-1, 2], [None, None]])
def test_pie_chart_rejects_empty_negative_or_zero_total(values):
    lesson = lesson_fixture()
    lesson["charts"][0].update(
        {"type": "pie", "series": [{"name": "Tỷ trọng", "values": values}]}
    )
    with pytest.raises(ValueError, match="tổng lớn hơn 0"):
        pipeline.validate_lesson_contract(lesson)


def test_line_chart_requires_two_valid_points_per_series():
    lesson = lesson_fixture()
    lesson["charts"][0].update(
        {"type": "line", "series": [{"name": "Trend", "values": [4, None]}]}
    )
    with pytest.raises(ValueError, match="ít nhất hai điểm"):
        pipeline.validate_lesson_contract(lesson)


def test_prepare_builds_contiguous_scenes_provenance_srt_and_manifest(tmp_path):
    lesson_path = write_lesson(tmp_path, lesson_fixture())
    artifacts = tmp_path / "job-artifacts"
    prepared = pipeline.prepare_pipeline(
        lesson_path,
        tmp_path / "renders" / "lesson.mp4",
        artifacts,
        render_runtime="remotion",
    )

    scenes = prepared["scene_plan"]
    assert len(scenes) == 2
    assert scenes[0]["start_seconds"] == 0
    assert scenes[0]["end_seconds"] == pytest.approx(scenes[1]["start_seconds"])
    assert scenes[-1]["end_seconds"] == pytest.approx(30.0)
    assert scenes[1]["fact_refs"] == ["fact-sales"]
    assert scenes[1]["source_refs"] == ["src-dataset"]
    assert scenes[1]["fact_provenance"][0]["review_status"] == "source_declared_verified_by_author"
    assert scenes[1]["content_review_status"] == "grounded_or_user_supplied"
    assert scenes[0]["content_review_status"] == "needs_review"
    assert any(item["provenance_type"] == "unverified" for item in scenes[0]["fact_provenance"])

    assert prepared["payload"]["edit_decisions"]["renderer_family"] == "bht-explainer-vertical"
    assert prepared["payload"]["edit_decisions"]["cuts"][1]["chartData"] == [
        {"label": "A", "value": 12},
        {"label": "B", "value": 8},
    ]
    assert (artifacts / "lesson.json").is_file()
    assert (artifacts / "sources.json").is_file()
    assert (artifacts / "scene-plan.json").is_file()
    assert (artifacts / "captions.json").is_file()
    assert (artifacts / "render-input.json").is_file()
    assert (artifacts / "subtitles.vi.srt").is_file()
    manifest = json.loads((artifacts / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["script"]["status"] == "draft"
    assert manifest["scene_plan"]["scene_count"] == 2
    assert manifest["qa"]["status"] == "needs_review"
    assert manifest["subtitle_generation"]["timing_provenance"] == "estimated_from_script"


def test_captions_explicitly_disclaim_exact_word_alignment(tmp_path):
    path = write_lesson(tmp_path, lesson_fixture())
    prepared = pipeline.prepare_pipeline(
        path,
        tmp_path / "out.mp4",
        tmp_path / "artifacts",
        render_runtime="remotion",
    )
    captions = json.loads(
        (tmp_path / "artifacts" / "captions.json").read_text(encoding="utf-8")
    )
    assert captions["word_level_alignment_exact"] is False
    assert captions["human_sync_required"] is True
    cues = pipeline.validate_srt(prepared["subtitle_path"])
    assert len(cues) == 2
    assert cues[0]["start"] == 0
    assert cues[1]["start"] >= cues[0]["end"]


def test_script_must_be_approved_before_renderer_can_run(tmp_path):
    path = write_lesson(tmp_path, lesson_fixture(review_status="draft"))
    prepared = pipeline.prepare_pipeline(
        path,
        tmp_path / "out.mp4",
        tmp_path / "artifacts",
        render_runtime="remotion",
    )
    with pytest.raises(PermissionError, match="script_review.status"):
        pipeline.render_prepared(prepared)
    manifest = json.loads(
        (tmp_path / "artifacts" / "manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["stages"]["render"]["status"] == "awaiting_human"


def test_piper_preflight_rejects_english_voice_without_fallback():
    lesson = {"voice_model": "en_US-lessac-medium"}
    with pytest.raises(ValueError, match="không fallback tiếng Anh"):
        pipeline._resolve_piper_model(lesson)


def test_piper_preflight_requires_local_cli_and_installed_vietnamese_model(monkeypatch):
    from tools.audio import piper_tts
    from tools.base_tool import ToolStatus

    class FakePiper:
        def get_status(self):
            return ToolStatus.AVAILABLE

        def vouches_for_model(self, model):
            return False

    monkeypatch.setattr(piper_tts, "PiperTTS", FakePiper)
    with pytest.raises(FileNotFoundError, match="không tự tải model"):
        pipeline._resolve_piper_model({"voice_model": "vi_VN-missing-medium"})


def test_approved_render_uses_shared_video_compose_and_keeps_human_review_pending(
    monkeypatch, tmp_path
):
    lesson_path = write_lesson(tmp_path, lesson_fixture(review_status="approved"))
    prepared = pipeline.prepare_pipeline(
        lesson_path,
        tmp_path / "out.mp4",
        tmp_path / "artifacts",
        render_runtime="remotion",
    )

    class FakeVideoCompose:
        def get_info(self):
            return {"render_engines": {"remotion": True}}

    def fake_render(payload):
        assert payload["edit_decisions"]["render_runtime"] == "remotion"
        prepared["output_path"].parent.mkdir(parents=True, exist_ok=True)
        prepared["output_path"].write_bytes(b"mock mp4")
        return {"final_review_status": "pass", "final_review": {"status": "pass"}}

    monkeypatch.setattr(pipeline, "render_payload", fake_render)
    monkeypatch.setattr(
        "tools.video.video_compose.VideoCompose", FakeVideoCompose
    )
    monkeypatch.setattr(
        pipeline,
        "run_render_qa",
        lambda _: {
            "schema_version": "1.0",
            "status": "needs_human_review",
            "checks": [{"name": "mocked_media_qa", "status": "passed"}],
            "human_review": {"visual_watch_through": "pending"},
        },
    )

    result = pipeline.render_prepared(prepared)
    assert result["manifest"]["rendering"]["status"] == "completed"
    assert result["manifest"]["qa"]["status"] == "needs_review"
    assert result["manifest"]["qa"]["human_review"]["visual_watch_through"] == "pending"


def test_render_failure_persists_failed_manifest(monkeypatch, tmp_path):
    lesson_path = write_lesson(tmp_path, lesson_fixture(review_status="approved"))
    prepared = pipeline.prepare_pipeline(
        lesson_path,
        tmp_path / "out.mp4",
        tmp_path / "artifacts",
        render_runtime="remotion",
    )

    class FakeVideoCompose:
        def get_info(self):
            return {"render_engines": {"remotion": True}}

    monkeypatch.setattr(pipeline, "render_payload", lambda _: (_ for _ in ()).throw(RuntimeError("render failed")))
    monkeypatch.setattr(
        "tools.video.video_compose.VideoCompose", FakeVideoCompose
    )
    with pytest.raises(RuntimeError, match="render failed"):
        pipeline.render_prepared(prepared)
    manifest = json.loads(
        (tmp_path / "artifacts" / "manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["status"] == "failed"
    assert manifest["rendering"]["status"] == "failed"
    assert manifest["qa"]["status"] == "failed"


@pytest.mark.parametrize(
    ("profile", "renderer"),
    [
        ("vertical_9_16", "bht-explainer-vertical"),
        ("landscape_16_9", "bht-explainer-landscape"),
        ("square_1_1", "bht-explainer-square"),
    ],
)
def test_output_profile_maps_to_existing_bht_composition(tmp_path, profile, renderer):
    lesson = lesson_fixture()
    lesson["output_profile"] = profile
    path = write_lesson(tmp_path, lesson)
    prepared = pipeline.prepare_pipeline(
        path,
        tmp_path / "out.mp4",
        tmp_path / "artifacts",
        render_runtime="remotion",
    )
    assert prepared["payload"]["edit_decisions"]["renderer_family"] == renderer


def test_chart_values_length_must_match_categories():
    lesson = lesson_fixture()
    lesson["charts"][0]["series"][0]["values"] = [12]
    with pytest.raises(ValueError, match="không khớp"):
        pipeline.validate_lesson_contract(lesson)


def test_source_provenance_is_not_misrepresented_as_machine_verified(tmp_path):
    lesson = lesson_fixture()
    lesson["sections"][0]["visual_cues"][0]["fact_refs"] = ["fact-open"]
    path = write_lesson(tmp_path, lesson)
    prepared = pipeline.prepare_pipeline(
        path,
        tmp_path / "out.mp4",
        tmp_path / "artifacts",
        render_runtime="remotion",
    )
    first_scene = prepared["scene_plan"][0]
    unverified = next(
        item for item in first_scene["fact_provenance"]
        if item["fact_id"] == "fact-open"
    )
    assert unverified["review_status"] == "unverified_review"
    assert first_scene["content_review_status"] == "needs_review"


@pytest.mark.parametrize("chart_type", ["bar", "line"])
def test_current_bar_and_line_renderer_reject_negative_values(chart_type):
    lesson = lesson_fixture()
    lesson["charts"][0].update(
        {"type": chart_type, "series": [{"name": "Series", "values": [4, -1]}]}
    )
    with pytest.raises(ValueError, match="không hỗ trợ giá trị âm"):
        pipeline.validate_lesson_contract(lesson)


def test_render_qa_checks_duration_audio_and_subtitle_bounds(monkeypatch, tmp_path):
    lesson_path = write_lesson(tmp_path, lesson_fixture())
    prepared = pipeline.prepare_pipeline(
        lesson_path,
        tmp_path / "out.mp4",
        tmp_path / "artifacts",
        render_runtime="remotion",
    )
    prepared["output_path"].parent.mkdir(parents=True, exist_ok=True)
    prepared["output_path"].write_bytes(b"mock mp4")
    expected_duration = (
        float(prepared["payload"]["edit_decisions"]["metadata"]["estimated_duration_seconds"])
        + pipeline._branding_padding_seconds(prepared["payload"]["edit_decisions"])
        + float(prepared["payload"].get("tailPaddingSeconds", 1.0))
    )
    monkeypatch.setattr(
        pipeline,
        "_probe_render",
        lambda _: {
            "duration_seconds": expected_duration,
            "video_duration_seconds": expected_duration,
            "audio_duration_seconds": expected_duration,
            "width": 1080,
            "height": 1920,
            "video_codec": "h264",
            "audio_present": True,
            "audio_codec": "aac",
        },
    )
    monkeypatch.setattr(pipeline, "_decode_render", lambda _: None)
    prepared["lesson"]["voice_mode"] = "supplied_audio"

    report = pipeline.run_render_qa(prepared)
    checks = {item["name"]: item for item in report["checks"]}
    assert report["status"] == "needs_human_review"
    assert checks["rendered_duration"]["status"] == "passed"
    assert checks["rendered_duration"]["expected_seconds"] == expected_duration
    assert checks["audio_video_duration_delta"]["status"] == "passed"
    assert checks["subtitle_video_bounds"]["status"] == "passed"


def test_render_qa_fails_when_subtitles_extend_past_video(monkeypatch, tmp_path):
    lesson_path = write_lesson(tmp_path, lesson_fixture())
    prepared = pipeline.prepare_pipeline(
        lesson_path,
        tmp_path / "out.mp4",
        tmp_path / "artifacts",
        render_runtime="remotion",
    )
    prepared["output_path"].parent.mkdir(parents=True, exist_ok=True)
    prepared["output_path"].write_bytes(b"mock mp4")
    monkeypatch.setattr(
        pipeline,
        "_probe_render",
        lambda _: {
            "duration_seconds": 15.0,
            "video_duration_seconds": 15.0,
            "audio_duration_seconds": None,
            "width": 1080,
            "height": 1920,
            "video_codec": "h264",
            "audio_present": False,
            "audio_codec": None,
        },
    )
    monkeypatch.setattr(pipeline, "_decode_render", lambda _: None)
    report = pipeline.run_render_qa(prepared)
    checks = {item["name"]: item for item in report["checks"]}
    assert report["status"] == "failed"
    assert checks["rendered_duration"]["status"] == "needs_review"
    assert checks["subtitle_video_bounds"]["status"] == "failed"
