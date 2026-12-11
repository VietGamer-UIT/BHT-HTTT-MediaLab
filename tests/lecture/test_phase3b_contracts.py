from __future__ import annotations

import subprocess
import wave
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

from lecture import cuts, publish, render
from lecture.editing_contracts import (
    edit_proposal,
    validate_cut_proposals,
    validate_keep_timeline,
    validate_timeline,
)
from lecture.join import can_passthrough, output_size
from lecture.__main__ import apply_workflow
from lecture.media_manifest import record_stage
from lecture.project import keeps_from_cuts, run
from lecture.stages import clean
from lecture.verify import audio_peak_stats
from lecture.thumbnail import choose_thumbnail_candidates, extract_thumbnail


def test_audio_peak_stats_identifies_near_full_scale_samples_without_loading_whole_file(tmp_path):
    quiet_path = tmp_path / "quiet.wav"
    with wave.open(str(quiet_path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(16000)
        output.writeframes(np.zeros(16000, dtype="<i2").tobytes())

    peak, clipped_ratio = audio_peak_stats(quiet_path)
    assert peak == -120.0
    assert clipped_ratio == 0.0

    clipped_path = tmp_path / "clipped.wav"
    samples = np.array([0, 1000, 32767, -32768, 12000], dtype="<i2")
    with wave.open(str(clipped_path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(16000)
        output.writeframes(samples.tobytes())

    peak, clipped_ratio = audio_peak_stats(clipped_path)
    assert peak == pytest.approx(0.0, abs=0.001)
    assert clipped_ratio == pytest.approx(0.4)


def test_edit_proposal_has_evidence_and_human_review_state():
    proposal = edit_proposal(
        2.0, 4.5, "preserve_explanation", "Giữ thời gian giải thích biểu đồ.",
        confidence=0.96,
        evidence={"transcript_overlap": True, "visual_activity_ratio": 0.2},
    )
    assert proposal["action"] == "preserve_explanation"
    assert proposal["review_status"] == "pending"
    assert proposal["evidence"]["transcript_overlap"] is True
    assert proposal["confidence"] == 0.96


@pytest.mark.parametrize(
    "start,end",
    [(-1, 2), (2, 2), (3, 2), (0, float("inf")), (0, float("nan"))],
)
def test_edit_proposal_rejects_invalid_ranges(start, end):
    with pytest.raises(ValueError):
        edit_proposal(start, end, "cut_candidate", "reason", confidence=0.5)


def test_cut_proposals_reject_negative_and_beyond_source_ranges():
    for cut in (
        {"start": -0.1, "end": 1.0},
        {"start": 1.0, "end": 10.1},
        {"start": 2.0, "end": 1.0},
    ):
        with pytest.raises(ValueError):
            validate_cut_proposals([cut], 10.0)


def test_timeline_validates_source_provenance_order_and_sync():
    segments = [
        {
            "source_id": "cam-a", "source_start": 0, "source_end": 4,
            "output_start": 0, "output_end": 4, "speed": 1,
        },
        {
            "source_id": "slides", "source_start": 2, "source_end": 6,
            "output_start": 4, "output_end": 6, "speed": 2,
        },
    ]
    assert validate_timeline(segments, {"cam-a": 8, "slides": 10}) == segments


@pytest.mark.parametrize(
    "segments,durations",
    [
        ([{"source_id": "a", "source_start": -1, "source_end": 2, "output_start": 0, "output_end": 3}], {"a": 5}),
        ([{"source_id": "a", "source_start": 0, "source_end": 6, "output_start": 0, "output_end": 6}], {"a": 5}),
        ([
            {"source_id": "a", "source_start": 0, "source_end": 3, "output_start": 0, "output_end": 3},
            {"source_id": "a", "source_start": 3, "source_end": 5, "output_start": 2, "output_end": 4},
        ], {"a": 5}),
        ([
            {"source_id": "a", "source_start": 3, "source_end": 5, "output_start": 0, "output_end": 2},
            {"source_id": "a", "source_start": 0, "source_end": 2, "output_start": 2, "output_end": 4},
        ], {"a": 5}),
        ([{"source_id": "missing", "source_start": 0, "source_end": 1, "output_start": 0, "output_end": 1}], {"a": 5}),
        ([{"source_id": "a", "source_start": 0, "source_end": 4, "output_start": 0, "output_end": 3, "speed": 1}], {"a": 5}),
    ],
)
def test_timeline_rejects_invalid_bounds_overlap_reorder_and_sync(segments, durations):
    with pytest.raises(ValueError):
        validate_timeline(segments, durations)


def test_keep_timeline_rejects_negative_out_of_bounds_and_overlap():
    with pytest.raises(ValueError):
        validate_keep_timeline([(-1, 10, 1)], 100)
    with pytest.raises(ValueError):
        validate_keep_timeline([(0, 101, 1)], 100)
    with pytest.raises(ValueError):
        validate_keep_timeline([(0, 20, 1), (19, 30, 1)], 100)


def test_keeps_from_cuts_rejects_invalid_cut_points():
    with pytest.raises(ValueError):
        keeps_from_cuts(300, [{"start": -1, "end": 2, "enabled": True}])
    with pytest.raises(ValueError):
        keeps_from_cuts(300, [{"start": 2, "end": 12, "enabled": True}])


def test_stage_clean_does_not_clamp_invalid_cut_points():
    class Project:
        def load(self, name, default=None):
            return {"duration": 10.0} if name == "source" else default

    with pytest.raises(ValueError, match="nằm ngoài nguồn"):
        clean(Project(), "cuts", {"cuts": [{"start": -1, "end": 2, "enabled": True}]})
    with pytest.raises(ValueError, match="nằm ngoài nguồn"):
        clean(Project(), "cuts", {"cuts": [{"start": 1, "end": 11, "enabled": True}]})


def test_slide_and_screen_content_uses_source_orientation_in_auto_profile():
    portrait = [{"kind": "video", "orientation": "portrait", "seconds": 120}]
    landscape = [{"kind": "video", "orientation": "landscape", "seconds": 120}]
    square = [{"kind": "video", "orientation": "square", "seconds": 120}]
    assert output_size(portrait, "auto", "slides") == (1080, 1920)
    assert output_size(landscape, "auto", "slides") == (1920, 1080)
    assert output_size(square, "auto", "slides") == (1080, 1080)
    assert output_size(portrait, "vertical", "slides") == (1080, 1920)
    assert output_size(portrait, "landscape", "slides") == (1920, 1080)


def test_nvenc_preference_falls_back_to_cpu_encoder(monkeypatch):
    monkeypatch.setenv("LECTURE_ENCODER", "nvenc")
    attempts = []

    def fake_ffmpeg(*args, **kwargs):
        attempts.append(args)
        if "h264_nvenc" in args or "h264_amf" in args:
            raise RuntimeError("encoder unavailable")

    monkeypatch.setattr(render, "ffmpeg", fake_ffmpeg)
    assert render.encoder() == ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21"]
    assert any("h264_nvenc" in args for args in attempts)
    assert any("h264_amf" in args for args in attempts)
    assert any("libx264" in args for args in attempts)


def test_ffmpeg_subprocess_timeout_is_reported_and_terminated(monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs.get("timeout", 1))

    monkeypatch.setattr(subprocess, "run", timeout)
    with pytest.raises(TimeoutError, match="process đã bị dừng"):
        run(["ffmpeg", "-version"], timeout=1)


def test_thumbnail_returns_reviewable_fallback_when_all_frames_are_rejected(monkeypatch, tmp_path):
    video = tmp_path / "source.mp4"
    video.write_bytes(b"placeholder")
    monkeypatch.setattr("lecture.thumbnail._probe_duration", lambda _: 20.0)
    monkeypatch.setattr(
        "lecture.thumbnail.subprocess.run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout=b"", stderr=b""),
    )
    monkeypatch.setattr("lecture.thumbnail._decode_mjpeg_frames", lambda _: [np.zeros((64, 64, 3), dtype=np.uint8)])
    candidates = choose_thumbnail_candidates(video, intro_seconds=0, outro_seconds=0)
    assert len(candidates) == 1
    assert candidates[0]["fallback"] is True
    assert candidates[0]["review_status"] == "pending"
    assert candidates[0]["approved"] is False
    assert candidates[0]["reason"]


def test_thumbnail_extraction_verifies_image_and_rejects_bad_timestamp(monkeypatch, tmp_path):
    video = tmp_path / "source.mp4"
    video.write_bytes(b"placeholder")
    output = tmp_path / "thumbnail.jpg"
    monkeypatch.setattr("lecture.thumbnail._probe_duration", lambda _: 10.0)

    def fake_run(*args, **kwargs):
        Image.new("RGB", (32, 24), "white").save(output, format="JPEG")
        return SimpleNamespace(returncode=0, stderr="")

    monkeypatch.setattr("lecture.thumbnail.subprocess.run", fake_run)
    assert extract_thumbnail(video, 2.0, output) == output
    with pytest.raises(ValueError, match="non-negative"):
        extract_thumbnail(video, -1.0, output)


def test_project_manifest_records_edit_review_render_and_qa(tmp_path):
    class Project:
        def __init__(self):
            self.dir = tmp_path
            self.artifacts = tmp_path / "artifacts"
            self.renders = tmp_path / "renders"
            self.artifacts.mkdir()
            self.renders.mkdir()
            self.data = {
                "source": {
                    "duration": 3.0, "path": str(tmp_path / "joined.mp4"), "joined": True,
                    "timeline_sources": [
                        {"source_id": "cam-a", "source_path": str(tmp_path / "cam-a.mp4"),
                         "source_start": 0.0, "source_end": 1.5, "timeline_start": 0.0, "timeline_end": 1.5,
                         "kind": "video", "orientation": "landscape"},
                        {"source_id": "slides-b", "source_path": str(tmp_path / "slides-b.png"),
                         "source_start": 0.0, "source_end": 1.5, "timeline_start": 1.5, "timeline_end": 3.0,
                         "kind": "image", "orientation": "square"},
                    ],
                },
                "cuts": {"cuts": [{"start": 1.0, "end": 2.0, "enabled": True}]},
                "report": {"checks": [{"ok": True, "text": "valid"}], "problems": []},
            }

        def load(self, name, default=None):
            return self.data.get(name, default)

        def keeps(self):
            return [(0, 30, 1), (60, 90, 2)]

    project = Project()
    (project.artifacts / "cuts.json").write_text("{}", encoding="utf-8")
    (project.artifacts / "source.json").write_text("{}", encoding="utf-8")
    (project.renders / "final.mp4").write_bytes(b"video")
    (project.renders / "final.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nXin chào\n", encoding="utf-8")
    (project.artifacts / "report.json").write_text("{}", encoding="utf-8")

    manifest_path = record_stage(project, "cuts", "awaiting_human")
    import json

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["editing"]["status"] == "awaiting_human"
    assert len(manifest["editing"]["proposals"]) == 1
    assert len(manifest["editing"]["timeline"]) == 2
    assert [item["source_id"] for item in manifest["editing"]["timeline"]] == ["cam-a", "slides-b"]

    manifest_path = record_stage(project, "render", "awaiting_human")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["rendering"]["status"] == "awaiting_human"
    assert manifest["qa"]["status"] == "passed"
    assert {row["type"] for row in manifest["artifacts"]} >= {"edit_proposals", "rendered_video", "subtitle_srt"}



def test_ass_captions_use_vietnamese_font_fallback_contrast_and_wrapping(monkeypatch, tmp_path):
    monkeypatch.setattr(publish, "resolve_font_family", lambda: "Noto Sans")
    ass = tmp_path / "captions.ass"
    publish._ass(
        ass, (1080, 1920), {"Sub": (60, "#FFFFFF", 8, 180)},
        [(0.0, 3.0, "Sub", "Đây là phụ đề tiếng Việt có nội dung dài để kiểm tra tự xuống dòng và không tràn khỏi khung hình.")],
    )
    content = ass.read_text(encoding="utf-8")
    assert "Noto Sans" in content
    assert ",2,1,8,72,72,180,1" in content
    assert r"\N" in content


def test_manifest_package_stage_refreshes_thumbnail_qa_and_final_status(tmp_path):
    class Project:
        def __init__(self):
            self.dir = tmp_path
            self.artifacts = tmp_path / "artifacts"
            self.renders = tmp_path / "renders"
            self.artifacts.mkdir()
            self.renders.mkdir()
            self.data = {
                "source": {"duration": 2.0, "path": str(tmp_path / "source.mp4")},
                "report": {"checks": [{"ok": True, "text": "thumbnail valid"}], "problems": []},
                "clip_qa": {"checks": [{"ok": True, "text": "clip decode valid", "check": "decode"}]},
            }

        def load(self, name, default=None):
            return self.data.get(name, default)

        def keeps(self):
            return [(0, 60, 1)]

    project = Project()
    package = project.renders / "package"
    package.mkdir()
    for name in ("video.mp4", "video.srt", "thumbnail.jpg", "media-manifest.json"):
        (package / name).write_bytes(b"artifact")
    manifest_path = record_stage(project, "package", "completed")
    import json

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["status"] == "completed"
    assert manifest["qa"]["status"] == "passed"
    assert any(check.get("check") == "decode" for check in manifest["qa"]["checks"])
    assert {row["type"] for row in manifest["artifacts"]} >= {"package_video", "thumbnail", "package_manifest"}



def test_static_slide_silence_is_preserved_for_reading_and_explanation():
    levels = np.full(400, -65.0)
    levels[:100] = -20.0
    words = [{"w": "Xin chào", "s": 0.0, "e": 5.0}]
    proposals = cuts.propose(levels, words, [0.0] * 400, 0.05, preserve_motion=True)
    silence = next(item for item in proposals if item["kind"] == "silence")
    assert silence["action"] == "keep"
    assert silence["proposal_action"] == "preserve_explanation"
    assert silence["review_status"] == "pending"
    assert silence["evidence"]["preservation_rule"] == "static_slide_reading_time"


def test_slide_animation_silence_is_preserved_as_animation():
    levels = np.full(400, -65.0)
    levels[:100] = -20.0
    words = [{"w": "Xin chào", "s": 0.0, "e": 5.0}]
    proposals = cuts.propose(levels, words, [0.05] * 400, 0.05, preserve_motion=True)
    silence = next(item for item in proposals if item["kind"] == "silence")
    assert silence["action"] == "keep"
    assert silence["proposal_action"] == "preserve_animation"
    assert silence["evidence"]["visual_activity_ratio"] >= 0.08


def test_presenter_visual_activity_silence_is_only_a_shorten_proposal():
    levels = np.full(400, -65.0)
    levels[:100] = -20.0
    words = [{"w": "Xin chào", "s": 0.0, "e": 5.0}]
    proposals = cuts.propose(levels, words, [0.05] * 400, 0.05, preserve_motion=False)
    silence = next(item for item in proposals if item["kind"] == "silence")
    assert silence["action"] == "fast"
    assert silence["proposal_action"] == "shorten"
    assert silence["review_status"] == "pending"



def test_silence_candidate_is_blocked_when_a_word_overlaps_its_start_boundary():
    levels = np.full(400, -65.0)
    levels[:100] = -20.0
    words = [
        {"w": "Mở đầu.", "s": 0.0, "e": 5.0},
        {"w": "ừ", "s": 5.35, "e": 5.7},
    ]
    proposals = cuts.propose(levels, words, [0.0] * 400, 0.05)
    assert not any(item["enabled"] and item["start"] < 5.7 and item["end"] > 5.35 for item in proposals)


def test_long_static_silent_footage_is_flagged_for_review_not_auto_cut():
    levels = np.full(3000, -65.0)
    levels[:100] = -20.0
    words = [{"w": "Mở đầu.", "s": 0.0, "e": 5.0}]
    proposals = cuts.propose(levels, words, [0.0] * 3000, 0.05)
    candidate = next(item for item in proposals if item["evidence"].get("review_hint") == "potentially_irrelevant_footage")
    assert candidate["proposal_action"] == "review"
    assert candidate["enabled"] is False
    assert candidate["review_status"] == "pending"



def test_silence_is_split_around_transcript_words_without_cutting_them():
    levels = np.full(1600, -65.0)
    levels[:100] = -20.0
    words = [
        {"w": "Mở đầu.", "s": 0.0, "e": 5.0},
        {"w": "một từ giữa khoảng lặng", "s": 40.0, "e": 42.0},
    ]
    proposals = cuts.propose(levels, words, [0.0] * 1600, 0.05)
    enabled_silence = [
        item for item in proposals
        if item["enabled"] and item["kind"] in {"silence", "waiting"}
    ]
    assert enabled_silence
    assert all(not (item["start"] < 42.0 and item["end"] > 40.0) for item in enabled_silence)
    assert any(5.0 < item["start"] < 6.0 and 39.0 < item["end"] <= 40.0 for item in enabled_silence)


def test_academic_formula_and_section_transition_are_preserved():
    levels = np.full(400, -20.0)
    words = [
        {"w": "Theo công thức ta suy ra kết quả của biểu đồ.", "s": 0.0, "e": 4.0},
        {"w": "Tiếp theo chúng ta chuyển sang phần ví dụ.", "s": 6.0, "e": 9.0},
    ]
    proposals = cuts.propose(levels, words, [0.0] * 400, 0.05)
    preserved = [item for item in proposals if item["proposal_action"] == "preserve_explanation"]
    assert {item["kind"] for item in preserved} == {"explanation", "section"}
    assert all(item["action"] == "keep" for item in preserved)
    assert all(item["review_status"] == "pending" for item in preserved)



def test_subtitle_cues_distinguish_asr_estimates_from_human_edits():
    keeps = [(0, 300, 1)]
    asr = render.subtitle_cues(
        [{"w": " Xin", "s": 0.1, "e": 0.3, "p": 0.9},
         {"w": " chào.", "s": 0.3, "e": 0.6, "p": 0.9}],
        keeps, 0.0,
    )
    human = render.subtitle_cues(
        [{"w": " Xin", "s": 0.1, "e": 0.3, "p": 0.9, "timestamp_status": "human_edited"},
         {"w": " chào.", "s": 0.3, "e": 0.6, "p": 0.9, "timestamp_status": "human_edited"}],
        keeps, 0.0,
    )
    assert asr[0]["timestamp_status"] == "asr_estimated"
    assert human[0]["timestamp_status"] == "human_edited"


def test_auto_portrait_slide_profile_allows_matching_passthrough_and_normalizes_mismatch():
    portrait = {"kind": "video", "orientation": "portrait", "width": 1080, "height": 1920,
                "seconds": 60, "sound": True, "hdr": False}
    landscape = {"kind": "video", "orientation": "landscape", "width": 1920, "height": 1080,
                 "seconds": 60, "sound": True, "hdr": False}
    slide_size = output_size([portrait], "auto", "slides")
    assert slide_size == (1080, 1920)
    assert can_passthrough(portrait, slide_size)
    assert not can_passthrough(landscape, slide_size)



def test_shorts_proposal_requires_manual_selection_when_transcript_confidence_is_low():
    class Project:
        def __init__(self):
            self.data = {"transcript": {"words": [{"w": "từ", "p": 0.2} for _ in range(12)]}}
            self.saved = {}

        def load(self, name, default=None):
            return self.data.get(name, default)

        def save(self, name, value):
            self.saved[name] = value

    project = Project()
    publish.propose_clips(project)
    result = project.saved["clips"]
    assert result["clips"] == []
    assert result["proposal_status"] == "manual_selection_required"
    assert result["transcript_confidence_median"] == pytest.approx(0.2)
    assert "Không tự đề xuất Shorts" in result["proposal_warning"]


def test_clip_stage_preserves_heuristic_proposal_and_confidence_metadata():
    class Project:
        def load(self, name, default=None):
            return {"duration": 120.0} if name == "source" else {"duration": 115.0} if name == "report" else default

    result = clean(Project(), "clips", {
        "clips": [{"start": 10, "end": 50, "title": "Mở bài", "enabled": True}],
        "proposal_status": "heuristic_suggestions",
        "proposal_method": "keyword + transcript continuity heuristic",
        "transcript_confidence_median": 0.82,
        "proposal_warning": "Cần người duyệt.",
    })
    assert result["proposal_status"] == "heuristic_suggestions"
    assert result["transcript_confidence_median"] == pytest.approx(0.82)
    assert result["proposal_warning"] == "Cần người duyệt."


def test_render_clips_runs_post_render_qa_and_records_results(monkeypatch, tmp_path):
    class Project:
        def __init__(self):
            self.dir = tmp_path
            self.renders = tmp_path / "renders"
            self.work = tmp_path / "work"
            self.renders.mkdir()
            self.work.mkdir()
            self.data = {
                "cues": {"cues": [{"start": 12.0, "end": 14.0, "text": "Xin chào"}]},
                "clips": {"clips": [{"id": "k1", "start": 10.0, "end": 50.0, "title": "Ví dụ"}]},
            }
            self.saved = {}

        def load(self, name, default=None):
            return self.data.get(name, default)

        def save(self, name, data):
            self.saved[name] = data

    project = Project()
    monkeypatch.setattr(publish, "_colors", lambda _: {"background": "#101418", "accent": "#FFB84D", "text": "#FFFFFF"})
    monkeypatch.setattr(publish, "encoder", lambda: ["-c:v", "libx264"])
    ass_calls = []
    def fake_ass(path, size, styles, events):
        ass_calls.append((size, styles))
        path.write_text("ASS", encoding="utf-8")
    monkeypatch.setattr(publish, "_ass", fake_ass)
    ffmpeg_calls = []
    def fake_ffmpeg(*args, **kwargs):
        ffmpeg_calls.append(args)
        Path(args[-1]).write_bytes(b"video")
    monkeypatch.setattr(publish, "ffmpeg", fake_ffmpeg)
    monkeypatch.setattr(
        publish, "probe",
        lambda _: {"duration": 40.0, "video_duration": 40.0, "audio_duration": 40.0,
                   "width": 1080, "height": 1920, "size_bytes": 1000},
    )
    monkeypatch.setattr(
        publish.subprocess, "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stderr=""),
    )
    publish.render_clips(project, lambda _: None)
    checks = project.saved["clip_qa"]["checks"]
    assert checks
    assert all(check["ok"] for check in checks)
    assert {check["check"] for check in checks} >= {
        "file_size", "duration", "resolution_aspect", "audio_video_sync", "subtitle_burn_in",
        "sentence_opening", "sentence_conclusion", "decode", "black_frames",
    }
    assert project.saved["clip_qa"]["layout"]["policy"] == "fit_pad_no_crop"
    assert ass_calls[0][1]["Title"][2:] == (8, 70)
    assert ass_calls[0][1]["Sub"][2:] == (2, 110)
    video_filter = ffmpeg_calls[0][ffmpeg_calls[0].index("-vf") + 1]
    assert "scale=1080:1440:force_original_aspect_ratio=decrease" in video_filter
    assert "pad=1080:1440" in video_filter and "pad=1080:1920:0:240" in video_filter
    assert "crop=" not in video_filter


def test_clip_qa_flags_start_and_end_that_cut_through_a_sentence(monkeypatch, tmp_path):
    class Project:
        def __init__(self):
            self.renders = tmp_path / "renders"
            self.work = tmp_path / "work"
            self.renders.mkdir()
            self.work.mkdir()
            self.data = {
                "cues": {"cues": [], "offset": 0},
                "clips": {"clips": [{"id": "k1", "start": 5.0, "end": 30.0, "title": "Clip"}]},
                "transcript": {"words": [{"w": "Một câu hoàn chỉnh.", "s": 1.0, "e": 31.0, "p": 0.9}]},
            }
            self.saved = {}

        def load(self, name, default=None):
            return self.data.get(name, default)

        def save(self, name, data):
            self.saved[name] = data

    project = Project()
    monkeypatch.setattr(publish, "_colors", lambda _: {"background": "#101418", "accent": "#FFB84D", "text": "#FFFFFF"})
    monkeypatch.setattr(publish, "encoder", lambda: ["-c:v", "libx264"])
    monkeypatch.setattr(publish, "_ass", lambda path, *args: path.write_text("ASS", encoding="utf-8"))
    monkeypatch.setattr(publish, "ffmpeg", lambda *args, **kwargs: Path(args[-1]).write_bytes(b"video"))
    monkeypatch.setattr(publish, "probe", lambda _: {
        "duration": 25.0, "video_duration": 25.0, "audio_duration": 25.0,
        "width": 1080, "height": 1920, "size_bytes": 1000,
    })
    monkeypatch.setattr(publish, "final_lines", lambda _: [
        {"start": 1.0, "end": 31.0, "text": "Một câu hoàn chỉnh."},
    ])
    monkeypatch.setattr(
        publish.subprocess, "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stderr=""),
    )
    with pytest.raises(RuntimeError, match="Clip QA failed"):
        publish.render_clips(project, lambda _: None)
    boundary = {item["check"]: item for item in project.saved["clip_qa"]["checks"]}
    assert boundary["sentence_opening"]["ok"] is False
    assert boundary["sentence_conclusion"]["ok"] is False


def test_clip_qa_failure_is_persisted_before_stage_failure(monkeypatch, tmp_path):
    class Project:
        def __init__(self):
            self.renders = tmp_path / "renders"
            self.work = tmp_path / "work"
            self.renders.mkdir()
            self.work.mkdir()
            self.data = {
                "cues": {"cues": []},
                "clips": {"clips": [{"id": "k1", "start": 0.0, "end": 20.0, "title": "Clip"}]},
            }
            self.saved = {}

        def load(self, name, default=None):
            return self.data.get(name, default)

        def save(self, name, data):
            self.saved[name] = data

    project = Project()
    monkeypatch.setattr(publish, "_colors", lambda _: {"background": "#101418", "accent": "#FFB84D", "text": "#FFFFFF"})
    monkeypatch.setattr(publish, "encoder", lambda: ["-c:v", "libx264"])
    monkeypatch.setattr(publish, "_ass", lambda path, *args: path.write_text("ASS", encoding="utf-8"))
    monkeypatch.setattr(publish, "ffmpeg", lambda *args, **kwargs: Path(args[-1]).write_bytes(b"video"))
    monkeypatch.setattr(
        publish, "probe",
        lambda _: {"duration": 18.0, "video_duration": 18.0, "audio_duration": 17.0,
                   "width": 720, "height": 1280, "size_bytes": 1000},
    )
    monkeypatch.setattr(
        publish.subprocess, "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stderr=""),
    )
    with pytest.raises(RuntimeError, match="Clip QA failed"):
        publish.render_clips(project, lambda _: None)
    assert any(not item["ok"] for item in project.saved["clip_qa"]["checks"])



def test_cli_workflow_presets_apply_content_type_and_clip_factory_mode():
    class Project:
        def __init__(self):
            self.options = {"type": "board"}

        def load(self, name, default=None):
            return self.options if name == "options" else default

        def save(self, name, value):
            if name == "options":
                self.options = value

    project = Project()
    apply_workflow(project, "lecture")
    assert project.options["workflow"] == "lecture"
    assert project.options["type"] == "slides"
    apply_workflow(project, "clip-factory", "hybrid")
    assert project.options["workflow"] == "clip_factory"
    assert project.options["type"] == "hybrid"


def test_options_review_preserves_workflow_and_accepts_hybrid_and_talking_head():
    class Project:
        def load(self, name, default=None):
            return {"duration": 60.0, "items": []} if name == "source" else default

    lecture = clean(Project(), "options", {"type": "slides", "workflow": "lecture", "output_ratio": "auto"})
    hybrid = clean(Project(), "options", {"type": "hybrid", "workflow": "hybrid_event", "output_ratio": "auto"})
    assert lecture["workflow"] == "lecture" and lecture["type"] == "slides"
    assert hybrid["workflow"] == "hybrid_event" and hybrid["type"] == "hybrid"
    with pytest.raises(ValueError, match="Workflow"):
        clean(Project(), "options", {"type": "slides", "workflow": "invalid"})



def test_publish_review_keeps_thumbnail_fallback_reason_and_pending_state():
    class Project:
        def load(self, name, default=None):
            if name == "source":
                return {"duration": 60.0}
            if name == "report":
                return {"duration": 60.0}
            return default

    result = clean(Project(), "publish", {
        "title": "Bài học", "description": "Mô tả", "hashtags": [],
        "chapters": [{"time": 0, "title": "Mở đầu"}],
        "thumbnail_time": 12.0,
        "thumbnail_candidates": [{
            "time": 12.0, "score": 0.0, "fallback": True,
            "reason": "Không có frame vượt ngưỡng.", "review_status": "pending",
        }],
    })
    candidate = result["thumbnail_candidates"][0]
    assert candidate["fallback"] is True
    assert candidate["reason"] == "Không có frame vượt ngưỡng."
    assert candidate["review_status"] == "pending"
    assert candidate["approved"] is False



def test_auto_profile_uses_image_orientation_when_no_video_sources_exist():
    images = [{"kind": "image", "orientation": "portrait", "seconds": 5.0}]
    assert output_size(images, "auto") == (1080, 1920)
