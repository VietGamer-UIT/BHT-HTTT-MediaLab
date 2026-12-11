from pathlib import Path

import pytest

from tools.video.bht_lesson import build_render_inputs


def lesson_template():
    return {
        "title": "BHT lesson",
        "language": "vi",
        "audience": "Sinh viên UIT",
        "learning_objectives": ["Hiểu cách đọc biểu đồ và rút ra một kết luận có căn cứ."],
        "target_duration_seconds": 18,
        "output_profile": "vertical_9_16",
        "voice_mode": "silent",
        "brand_profile": "ban-hoc-tap-httt",
        "facts": [
            {
                "id": "f1",
                "claim": "Dữ liệu ví dụ do người dùng cung cấp.",
                "value": 10,
                "unit": "đơn vị",
                "provenance_type": "user_supplied"
            }
        ],
        "glossary": [
            {"term": "B-roll", "canonical": "B-roll", "meaning_vi": "cảnh minh họa"}
        ],
        "sections": [
            {
                "id": "s1",
                "label": "Mở đầu",
                "narration": "Hãy đọc dữ liệu trước. Sau đó rút ra kết luận.",
                "estimated_duration_seconds": 8,
                "fact_refs": ["f1"],
                "visual_cues": [
                    {"type": "step", "description": "Bước 1: đọc trục và đơn vị."},
                    {"type": "chart", "description": "So sánh giá trị.", "source_id": "chart1"}
                ]
            }
        ],
        "charts": [
            {
                "id": "chart1",
                "type": "bar",
                "title": "Ví dụ minh họa",
                "unit": "đơn vị",
                "categories": ["A", "B"],
                "series": [{"name": "Giá trị", "values": [10, 15]}],
                "fact_refs": ["f1"]
            }
        ],
        "assets": []
    }


def test_build_render_inputs_maps_lesson_to_bht_remotion_family_and_chart(tmp_path):
    lesson = lesson_template()
    output = tmp_path / "renders" / "lesson.mp4"
    srt = tmp_path / "renders" / "lesson.srt"

    payload = build_render_inputs(lesson, tmp_path, output, render_runtime="remotion", srt_path=srt)

    decision = payload["edit_decisions"]
    assert payload["operation"] == "render"
    assert payload["subtitle_path"] == str(srt.resolve())
    assert payload["fps"] == 30
    assert decision["render_runtime"] == "remotion"
    assert decision["renderer_family"] == "bht-explainer-vertical"
    assert decision["playbook"] == "bht-educational-motion"
    assert [cut["type"] for cut in decision["cuts"]] == ["callout", "bar_chart"]
    assert decision["cuts"][0]["callout_type"] == "info"
    assert decision["cuts"][1]["chartData"] == [
        {"label": "A", "value": 10}, {"label": "B", "value": 15}
    ]
    assert payload["scene_plan"][0]["shot_intent"]
    assert len(decision["captions"]) > 3
    assert any(word["pageBreakAfter"] for word in decision["captions"])
    assert "human_sync_required" in decision["subtitles"]
    assert srt.is_file()
    srt_text = srt.read_text(encoding="utf-8")
    assert "Hãy đọc dữ liệu trước." in srt_text
    assert "-->" in srt_text
    assert r"\n" not in srt_text


@pytest.mark.parametrize(
    "profile, renderer",
    [
        ("vertical_9_16", "bht-explainer-vertical"),
        ("landscape_16_9", "bht-explainer-landscape"),
        ("square_1_1", "bht-explainer-square"),
    ],
)
def test_render_input_builder_routes_each_canvas_profile(tmp_path, profile, renderer):
    lesson = lesson_template()
    lesson["output_profile"] = profile
    lesson["sections"][0]["visual_cues"] = [
        {"type": "title", "description": "Mục tiêu bài học."}
    ]

    payload = build_render_inputs(lesson, tmp_path, tmp_path / "video.mp4", render_runtime="remotion")

    assert payload["edit_decisions"]["renderer_family"] == renderer


def test_supplied_audio_requires_an_existing_file(tmp_path):
    lesson = lesson_template()
    lesson["voice_mode"] = "supplied_audio"
    lesson["voice_path"] = "missing.wav"

    with pytest.raises(FileNotFoundError, match="Không tìm thấy file voice"):
        build_render_inputs(lesson, tmp_path, tmp_path / "video.mp4", render_runtime="remotion")


def test_local_piper_generates_vietnamese_voice_without_cloud(monkeypatch, tmp_path):
    from types import SimpleNamespace

    from tools.audio.piper_tts import PiperTTS
    from tools.video import bht_lesson

    lesson = lesson_template()
    lesson["voice_mode"] = "local_piper"
    lesson["voice_model"] = "vi_VN-vais1000-medium"

    generated = {}

    def fake_execute(self, inputs):
        generated.update(inputs)
        output = Path(inputs["output_path"])
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(b"RIFF-test")
        return SimpleNamespace(success=True, error=None)

    monkeypatch.setattr(PiperTTS, "execute", fake_execute)
    monkeypatch.setattr(bht_lesson, "_audio_duration", lambda path: 18.0)

    payload = build_render_inputs(lesson, tmp_path, tmp_path / "video.mp4", render_runtime="remotion")

    assert generated["model"] == "vi_VN-vais1000-medium"
    assert "Hãy đọc dữ liệu trước." in generated["text"]
    assert payload["audio_path"].endswith("medialab-work/narration-vi.wav")
    assert payload["edit_decisions"]["metadata"]["voice_mode"] == "local_piper"


def test_local_piper_rejects_non_vietnamese_models(tmp_path):
    lesson = lesson_template()
    lesson["voice_mode"] = "local_piper"
    lesson["voice_model"] = "en_US-lessac-medium"

    with pytest.raises(ValueError, match="chỉ nhận Piper voice model tiếng Việt"):
        build_render_inputs(lesson, tmp_path, tmp_path / "video.mp4", render_runtime="remotion")


def test_lesson_asset_paths_cannot_escape_the_lesson_folder(tmp_path):
    lesson = lesson_template()
    lesson["assets"] = [{
        "path": "../secret.png",
        "purpose": "diagram",
        "permission": "user_owned"
    }]

    with pytest.raises(ValueError, match="nằm ngoài thư mục lesson"):
        build_render_inputs(lesson, tmp_path, tmp_path / "video.mp4", render_runtime="remotion")


def test_line_chart_requires_two_valid_points(tmp_path):
    lesson = lesson_template()
    lesson["charts"] = [{
        "id": "chart1",
        "type": "line",
        "title": "Trend",
        "categories": ["A"],
        "series": [{"name": "Trend", "values": [3]}],
        "fact_refs": ["f1"]
    }]

    with pytest.raises(ValueError, match="ít nhất hai điểm"):
        build_render_inputs(lesson, tmp_path, tmp_path / "video.mp4", render_runtime="remotion")


def test_title_cue_maps_to_the_hero_title_component_contract(tmp_path):
    lesson = lesson_template()
    lesson["sections"][0]["visual_cues"] = [
        {"type": "title", "description": "Mục tiêu của buổi học"}
    ]

    payload = build_render_inputs(lesson, tmp_path, tmp_path / "video.mp4", render_runtime="remotion")
    title = payload["edit_decisions"]["cuts"][0]

    assert title["type"] == "hero_title"
    assert title["text"] == "Mở đầu"
    assert title["heroSubtitle"] == "Mục tiêu của buổi học"


def test_render_payload_calls_the_existing_video_compose_tool(monkeypatch):
    from types import SimpleNamespace

    from tools.video import video_compose
    from tools.video.bht_lesson import render_payload

    seen = {}

    class FakeVideoCompose:
        def execute(self, payload):
            seen.update(payload)
            return SimpleNamespace(success=True, data={"rendered": True})

    monkeypatch.setattr(video_compose, "VideoCompose", FakeVideoCompose)
    result = render_payload({"operation": "render", "output_path": "local.mp4", "edit_decisions": {"render_runtime": "remotion"}})

    assert result == {"rendered": True}
    assert seen["output_path"] == "local.mp4"


def test_local_piper_defaults_to_the_official_bht_brand_voice(monkeypatch, tmp_path):
    from types import SimpleNamespace

    from tools.audio.piper_tts import PiperTTS
    from tools.video import bht_lesson

    lesson = lesson_template()
    lesson["voice_mode"] = "local_piper"
    captured = {}

    def fake_execute(self, inputs):
        captured.update(inputs)
        Path(inputs["output_path"]).parent.mkdir(parents=True, exist_ok=True)
        Path(inputs["output_path"]).write_bytes(b"RIFF-test")
        return SimpleNamespace(success=True, error=None)

    monkeypatch.setattr(PiperTTS, "execute", fake_execute)
    monkeypatch.setattr(bht_lesson, "_audio_duration", lambda path: 18.0)

    payload = build_render_inputs(lesson, tmp_path, tmp_path / "video.mp4", render_runtime="remotion")

    assert captured["model"] == "vi_VN-vais1000-medium"
    assert payload["edit_decisions"]["metadata"]["voice_mode"] == "local_piper"

@pytest.mark.parametrize("runtime", ["hyperframes", "ffmpeg", "unknown"])
def test_lesson_adapter_rejects_runtimes_without_a_bht_composition_adapter(tmp_path, runtime):
    lesson = lesson_template()
    with pytest.raises(ValueError, match="Không tự chuyển renderer"):
        build_render_inputs(lesson, tmp_path, tmp_path / "video.mp4", render_runtime=runtime)


@pytest.mark.parametrize("runtime", [None, "hyperframes", "ffmpeg"])
def test_render_payload_refuses_missing_or_unsupported_runtime(monkeypatch, runtime):
    from tools.video.bht_lesson import render_payload
    from tools.video import video_compose
    called = False
    class MustNotRender:
        def execute(self, payload):
            nonlocal called
            called = True
            raise AssertionError("VideoCompose must not be called for unsupported runtime")
    monkeypatch.setattr(video_compose, "VideoCompose", MustNotRender)
    with pytest.raises(ValueError, match="Không tự chuyển renderer"):
        render_payload({"edit_decisions": {"render_runtime": runtime}})
    assert called is False
