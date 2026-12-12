from __future__ import annotations

import json
from pathlib import Path
import hashlib
import zipfile

import pytest
from jsonschema import Draft202012Validator

from tools.video.bht_algorithms import calculate_bankers, calculate_paging
from tools.video.bht_alignment import write_aligned_srt
from tools.video.bht_explainer_pipeline import (
    _branding_padding_seconds,
    build_scene_plan,
    validate_lesson_contract,
)
from tools.video.bht_export import create_export_bundle, REQUIRED_MACHINE_QA_CHECKS
from tools.video.bht_intake import (
    _local_ollama_url,
    _NoRemoteRedirect,
    build_intake_scaffold,
    collect_intake,
    draft_lesson_with_ollama,
)
from tools.video.bht_lesson import build_render_inputs
from tools.video.bht_review_server import FINAL_CHECKS, create_review_app


def test_brand_duration_accounting_includes_intro_outro_and_remotion_tail() -> None:
    profile = "assets/branding/ban-hoc-tap-httt/brand.yaml"
    padding = _branding_padding_seconds({"metadata": {"branding": profile}})
    assert padding == 8.0
    assert _branding_padding_seconds({"metadata": {"branding": False}}) == 0.0
    content_duration = 15.0
    remotion_tail = 1.0
    expected_final_duration = content_duration + padding + remotion_tail
    assert expected_final_duration == 24.0


def test_fifo_opt_lru_reference_trace_and_accounting() -> None:
    inputs = {
        "reference_string": [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2],
        "frame_count": 3,
    }
    result = calculate_paging(inputs)
    assert result["results"]["algorithms"]["FIFO"]["page_faults"] == 10
    assert result["results"]["algorithms"]["OPT"]["page_faults"] == 7
    assert result["results"]["algorithms"]["LRU"]["page_faults"] == 9
    for value in result["results"]["algorithms"].values():
        assert value["hits"] + value["page_faults"] == len(inputs["reference_string"])
        assert all(step["fault"] != step["hit"] for step in value["steps"])
    assert all(result["reverse_checks"].values())


def test_fifo_hit_does_not_advance_queue() -> None:
    result = calculate_paging({"reference_string": [1, 2, 3, 1, 4], "frame_count": 3})
    last = result["results"]["algorithms"]["FIFO"]["steps"][-1]
    assert last["evicted"] == 1
    assert last["frames"] == [4, 2, 3]


@pytest.mark.parametrize(
    "inputs",
    [
        {"reference_string": [], "frame_count": 3},
        {"reference_string": [1, 2], "frame_count": True},
        {"reference_string": [1], "frame_count": 0},
        {"reference_string": [1], "frame_count": 2, "algorithms": ["FIFO", "FIFO"]},
        {"reference_string": [object()], "frame_count": 2},
    ],
)
def test_paging_rejects_invalid_inputs(inputs: dict) -> None:
    with pytest.raises((ValueError, TypeError)):
        calculate_paging(inputs)


def _banker_fixture() -> dict:
    return {
        "available": [3, 3, 2],
        "allocation": [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]],
        "maximum": [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]],
    }


def test_bankers_safe_sequence_and_need_matrix() -> None:
    result = calculate_bankers(_banker_fixture())
    assert result["results"]["safe"] is True
    sequence = result["results"]["safe_sequence"]
    assert len(sequence) == 5
    assert set(sequence) == {"P0", "P1", "P2", "P3", "P4"}
    assert result["results"]["need_matrix"][0] == [7, 4, 3]
    assert all(result["reverse_checks"].values())


def test_bankers_request_is_granted_only_if_safe() -> None:
    inputs = _banker_fixture()
    inputs.update({"process_index": 1, "request": [1, 0, 2]})
    result = calculate_bankers(inputs)
    assert result["results"]["request_result"]["status"] == "granted_safe"
    unsafe_request = _banker_fixture()
    unsafe_request.update({"process_index": 4, "request": [3, 3, 0]})
    result = calculate_bankers(unsafe_request)
    assert result["results"]["request_result"]["status"] == "denied_unsafe_state"
    over_need = _banker_fixture()
    over_need.update({"process_index": 0, "request": [8, 0, 0]})
    result = calculate_bankers(over_need)
    assert result["results"]["request_result"]["status"] == "denied_exceeds_need"


def test_bankers_rejects_inconsistent_matrix_and_bool() -> None:
    invalid = _banker_fixture()
    invalid["allocation"][0][0] = True
    with pytest.raises(ValueError):
        calculate_bankers(invalid)
    invalid = _banker_fixture()
    invalid["allocation"][0][0] = 1
    invalid["maximum"][0][0] = 0
    with pytest.raises(ValueError, match="vượt Maximum"):
        calculate_bankers(invalid)


def _algorithm_lesson_fixture() -> dict:
    root = Path(__file__).resolve().parents[2]
    schema = json.loads((root / "schemas/artifacts/bht-lesson.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    lesson = {
        "title": "Paging và tránh deadlock",
        "language": "vi",
        "audience": "Sinh viên UIT đã học hệ điều hành cơ bản.",
        "learning_objectives": ["So sánh FIFO, OPT và LRU bằng một chuỗi tham chiếu."],
        "target_duration_seconds": 30,
        "output_profile": "vertical_9_16",
        "voice_mode": "silent",
        "brand_profile": "ban-hoc-tap-httt",
        "worked_examples": [
            {"id": "paging-1", "type": "paging",
             "inputs": {"reference_string": [7, 0, 1, 2], "frame_count": 3}},
            {"id": "banker-1", "type": "bankers", "inputs": _banker_fixture()},
        ],
        "script_review": {"status": "draft"},
        "calculation_review": {"status": "draft"},
        "sections": [
            {"id": "paging", "label": "Paging", "narration": "Ta xét chuỗi tham chiếu trang.",
             "visual_cues": [{"type": "paging", "description": "Mô phỏng FIFO, OPT và LRU.",
                              "source_id": "paging-1"}]},
            {"id": "banker", "label": "Banker", "narration": "Ta kiểm tra trạng thái an toàn.",
             "visual_cues": [{"type": "bankers", "description": "Mô phỏng Need và safe sequence.",
                              "source_id": "banker-1"}]},
        ],
    }
    Draft202012Validator(schema).validate(lesson)
    validate_lesson_contract(lesson)
    return lesson


def test_bht_lesson_schema_accepts_both_algorithm_types() -> None:
    assert len(_algorithm_lesson_fixture()["worked_examples"]) == 2


def test_algorithm_examples_flow_into_bht_remotion_cuts(tmp_path: Path) -> None:
    lesson = _algorithm_lesson_fixture()
    payload = build_render_inputs(
        lesson, tmp_path, tmp_path / "preview.mp4", render_runtime="remotion"
    )
    assert [cut["type"] for cut in payload["edit_decisions"]["cuts"]] == [
        "algorithm_simulator_scene", "algorithm_simulator_scene"
    ]
    assert payload["edit_decisions"]["cuts"][0]["algorithmMode"] == "paging"
    assert payload["edit_decisions"]["cuts"][1]["algorithmMode"] == "bankers"
    assert len(payload["derived_calculations"]) == 2
    sources = validate_lesson_contract(lesson)
    scenes = build_scene_plan(lesson, payload, sources)
    assert scenes[0]["calculation_id"] == "paging-1"
    assert scenes[1]["calculation_id"] == "banker-1"
    assert all(scene["calculation_provenance"] == "derived_calculation" for scene in scenes)


def test_document_intake_preserves_source_and_locator(tmp_path: Path) -> None:
    document = tmp_path / "lesson.md"
    document.write_text("# Mạng máy tính\n\nTransmission delay phụ thuộc packet length và bitrate.", encoding="utf-8")
    intake = collect_intake("Giải thích khái niệm này.", [document])
    assert intake["privacy"]["processing"] == "local_only"
    assert intake["privacy"]["raw_source_files_copied"] is False
    assert len(intake["sources"]) == 2
    assert intake["excerpts"][1]["locator"] == "document-level"
    lesson = build_intake_scaffold(intake)
    assert lesson["script_review"]["status"] == "draft"
    assert lesson["target_duration_seconds"] >= 15
    assert lesson["facts"][0]["provenance_type"] == "user_supplied"
    assert lesson["voice_mode"] == "local_piper"
    assert build_intake_scaffold(intake, voice_mode="silent")["voice_mode"] == "silent"
    root = Path(__file__).resolve().parents[2]
    schema = json.loads((root / "schemas/artifacts/bht-lesson.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(lesson)


def test_ollama_endpoint_is_loopback_only() -> None:
    assert _local_ollama_url("http://127.0.0.1:11434").endswith("11434")
    for value in ("https://127.0.0.1:11434", "http://example.com:11434",
                  "http://127.0.0.1:11434?token=secret", "http://127.0.0.1:11434/redirect"):
        with pytest.raises(ValueError):
            _local_ollama_url(value)


def test_aligned_words_write_valid_vietnamese_srt(tmp_path: Path) -> None:
    output = tmp_path / "subtitles.vi.srt"
    write_aligned_srt([
        {"word": "Xin", "startMs": 100, "endMs": 300, "pageBreakAfter": False},
        {"word": "chào.", "startMs": 350, "endMs": 700, "pageBreakAfter": True},
        {"word": "các", "startMs": 850, "endMs": 1000, "pageBreakAfter": False},
        {"word": "bạn.", "startMs": 1050, "endMs": 1400, "pageBreakAfter": True},
    ], output)
    content = output.read_text(encoding="utf-8")
    assert "00:00:00,100 --> 00:00:00,700" in content
    assert "Xin chào." in content and "các bạn." in content
    with pytest.raises(ValueError):
        write_aligned_srt([], output)


def test_review_ui_requires_named_human_approval(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    lesson_path = tmp_path / "lesson.json"
    lesson_path.write_text(json.dumps({
        "title": "Demo", "worked_examples": [{"id": "x"}],
        "script_review": {"status": "draft"},
        "calculation_review": {"status": "draft"},
    }), encoding="utf-8")
    (tmp_path / "manifest.json").write_text(json.dumps({
        "rendering": {"output_path": str(tmp_path / "demo.mp4")}
    }), encoding="utf-8")
    (tmp_path / "demo.mp4").write_bytes(b"synthetic mp4 placeholder")
    (tmp_path / "qa-report.json").write_text(json.dumps({
        "status": "needs_human_review",
        "output_sha256": hashlib.sha256(b"synthetic mp4 placeholder").hexdigest(),
        "checks": [{"name": name, "status": "passed"} for name in REQUIRED_MACHINE_QA_CHECKS],
        "human_review": {},
    }), encoding="utf-8")
    client = TestClient(create_review_app(lesson_path, tmp_path), base_url="http://127.0.0.1:8765")
    response = client.post("/api/approve", json={
        "reviewer_name": "Reviewer", "script_approved": True, "calculation_approved": True,
    })
    assert response.status_code == 200
    review = json.loads(lesson_path.read_text(encoding="utf-8"))
    assert review["script_review"]["status"] == "approved"
    assert review["calculation_review"]["status"] == "approved"

    response = client.post("/api/final-review", json={
        "reviewer_name": "Reviewer", "checks": {name: True for name in FINAL_CHECKS},
    })
    assert response.status_code == 200
    assert json.loads((tmp_path / "final_review.json").read_text(encoding="utf-8"))["status"] == "approved"

    # A video changed after machine QA cannot be approved.
    (tmp_path / "demo.mp4").write_bytes(b"re-rendered without QA")
    response = client.post("/api/final-review", json={
        "reviewer_name": "Reviewer", "checks": {name: True for name in FINAL_CHECKS},
    })
    assert response.status_code == 409


def test_review_server_only_answers_this_machine(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    lesson_path = tmp_path / "lesson.json"
    lesson_path.write_text(json.dumps({"script_review": {"status": "draft"}}), encoding="utf-8")
    client = TestClient(create_review_app(lesson_path, tmp_path), base_url="http://127.0.0.1:8765")
    assert client.get("/api/state").status_code == 200
    assert client.get("/api/state", headers={"host": "attacker.example"}).status_code == 403
    body = {"reviewer_name": "Reviewer", "script_approved": True}
    assert client.post("/api/approve", json=body, headers={"origin": "http://attacker.example"}).status_code == 403
    assert client.post("/api/approve", content=json.dumps(body), headers={"content-type": "text/plain"}).status_code == 415


def test_final_review_cannot_skip_required_checks(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    lesson_path = tmp_path / "lesson.json"
    lesson_path.write_text(json.dumps({"script_review": {"status": "draft"}}), encoding="utf-8")
    client = TestClient(create_review_app(lesson_path, tmp_path), base_url="http://127.0.0.1:8765")
    response = client.post("/api/final-review", json={"reviewer_name": "Reviewer", "checks": {}})
    assert response.status_code == 400


def test_export_bundle_is_hashed_and_not_publishable_without_final_review(tmp_path: Path) -> None:
    root = tmp_path / "artifacts"
    root.mkdir()
    video = tmp_path / "render.mp4"
    video.write_bytes(b"fake-mp4-for-bundle-test")
    thumbnail = tmp_path / "thumbnail.png"
    thumbnail.write_bytes(b"fake-png")
    artifacts = {
        "lesson.json": {"title": "Demo", "language": "vi", "output_profile": "square_1_1"},
        "sources.json": {"sources": [], "facts": []},
        "calculations.json": {"calculations": []},
        "scene-plan.json": [],
        "captions.json": {"cues": []},
        "qa-report.json": {"status": "needs_human_review", "output_sha256": hashlib.sha256(video.read_bytes()).hexdigest(), "media": {"duration_seconds": 15},
                           "checks": [{"name": name, "status": "passed"} for name in REQUIRED_MACHINE_QA_CHECKS]},
        "manifest.json": {"rendering": {"output_path": str(video)}},
    }
    for name, value in artifacts.items():
        (root / name).write_text(json.dumps(value), encoding="utf-8")
    (root / "subtitles.vi.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nXin chào\n", encoding="utf-8")
    result = create_export_bundle(root, video, thumbnail_path=thumbnail)
    assert result["bundle"]["status"] == "awaiting_human_review"
    assert result["bundle"]["ready_for_publication"] is False
    assert all(row["sha256"] for row in result["bundle"]["files"])
    assert (Path(result["export_dir"]) / "export-manifest.json").is_file()




def test_pptx_intake_records_slide_locator(tmp_path: Path) -> None:
    path = tmp_path / "slides.pptx"
    slide = (
        '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:t>Network delay example</a:t></p:sld>'
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("ppt/slides/slide1.xml", slide)
    intake = collect_intake("", [path])
    assert intake["excerpts"][0]["locator"] == "slide 1"
    assert "Network delay example" in intake["excerpts"][0]["text"]


def test_ollama_redirect_is_rejected_even_from_loopback() -> None:
    import urllib.request

    handler = _NoRemoteRedirect()
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat")
    with pytest.raises(ValueError, match="redirect"):
        handler.redirect_request(request, None, 302, "Found", {}, "https://example.com/api/chat")


def test_local_llm_cannot_self_certify_user_documents(monkeypatch: pytest.MonkeyPatch) -> None:
    import tools.video.bht_intake as intake_module

    intake = collect_intake("Explain a simple network concept.")
    source_id = intake["sources"][0]["id"]
    fake = {
        "title": "Bài giảng mạng máy tính",
        "language": "vi",
        "audience": "Sinh viên năm nhất ngành hệ thống thông tin.",
        "learning_objectives": ["Hiểu được khái niệm truyền dữ liệu cơ bản."],
        "target_duration_seconds": 15,
        "output_profile": "vertical_9_16",
        "voice_mode": "silent",
        "brand_profile": "ban-hoc-tap-httt",
        "facts": [{
            "id": "claim-1", "claim": "Một fact có nguồn đầu vào.",
            "provenance_type": "verified_source", "source_ids": [source_id],
            "source_title": "Fake source", "source_url": "https://fake.invalid/source",
        }, {
            "id": "claim-2", "claim": "Explain a simple network concept.",
            "provenance_type": "ai_inference", "source_ids": [source_id],
        }],
        "worked_examples": [{
            "id": "banker-1", "type": "bankers",
            "inputs": {"available": [1], "allocation": [[0]], "maximum": [[1]]},
            "fact_refs": ["claim-1"], "source_refs": [source_id],
        }],
        "calculation_review": {"status": "approved"},
        "sections": [{
            "id": "intro", "label": "Giới thiệu", "narration": "Ta bắt đầu với khái niệm mạng máy tính.",
            "estimated_duration_seconds": 15, "fact_refs": ["claim-1"],
            "source_refs": [source_id],
            "visual_cues": [{"type": "step", "description": "Giới thiệu nội dung từ tài liệu.",
                             "fact_refs": ["claim-1"], "source_refs": [source_id]}],
        }],
        "script_review": {"status": "draft"},
    }
    monkeypatch.setattr(intake_module, "_ollama_json", lambda *args, **kwargs: fake)
    lesson = draft_lesson_with_ollama(intake, model="qwen3:4b")
    assert lesson["facts"][0]["provenance_type"] == "ai_inference"
    assert "đối chiếu trực tiếp" in lesson["facts"][0]["note"]
    assert lesson["facts"][1]["provenance_type"] == "user_supplied"
    assert "source_url" not in lesson["facts"][0]
    assert lesson["script_review"]["status"] == "draft"
    assert lesson["voice_mode"] == "local_piper"
    assert lesson["calculation_review"]["status"] == "draft"


def test_export_bundle_ready_only_for_matching_final_review_hashes(tmp_path: Path) -> None:
    root = tmp_path / "ready-artifacts"
    root.mkdir()
    video = tmp_path / "render.mp4"
    video.write_bytes(b"final-video")
    thumbnail = tmp_path / "thumbnail.png"
    thumbnail.write_bytes(b"thumbnail")
    values = {
        "lesson.json": {"title": "Reviewed demo", "language": "vi", "output_profile": "square_1_1"},
        "sources.json": {"sources": [], "facts": []},
        "calculations.json": {"calculations": []},
        "scene-plan.json": [],
        "captions.json": {"cues": []},
        "qa-report.json": {"status": "needs_human_review", "output_sha256": hashlib.sha256(video.read_bytes()).hexdigest(), "media": {"duration_seconds": 15},
                           "checks": [{"name": name, "status": "passed"} for name in REQUIRED_MACHINE_QA_CHECKS]},
        "manifest.json": {"rendering": {"output_path": str(video)}},
    }
    for name, value in values.items():
        (root / name).write_text(json.dumps(value), encoding="utf-8")
    (root / "subtitles.vi.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nReviewed\n", encoding="utf-8")
    def digest(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    (root / "final_review.json").write_text(json.dumps({
        "status": "approved", "video_sha256": digest(video),
        "lesson_sha256": digest(root / "lesson.json"),
    }), encoding="utf-8")
    result = create_export_bundle(root, video, thumbnail_path=thumbnail)
    assert result["bundle"]["ready_for_publication"] is True
    assert result["bundle"]["status"] == "ready_for_manual_handoff"

    video.write_bytes(b"new render")
    # A newly rendered file must first pass its own machine QA. Refresh the
    # machine digest while deliberately retaining the old human-review hashes.
    qa_path = root / "qa-report.json"
    qa = json.loads(qa_path.read_text(encoding="utf-8"))
    qa["output_sha256"] = digest(video)
    qa_path.write_text(json.dumps(qa), encoding="utf-8")
    stale = create_export_bundle(root, video, export_dir=tmp_path / "stale-export",
                                 thumbnail_path=thumbnail)
    assert stale["bundle"]["ready_for_publication"] is False
    assert stale["bundle"]["human_final_review"] == "stale"


def test_export_bundle_rejects_video_changed_after_machine_qa(tmp_path: Path) -> None:
    root = tmp_path / "artifacts"
    root.mkdir()
    video = tmp_path / "render.mp4"
    video.write_bytes(b"rendered and checked")
    (root / "qa-report.json").write_text(json.dumps({
        "status": "needs_human_review",
        "output_sha256": hashlib.sha256(video.read_bytes()).hexdigest(),
        "media": {"duration_seconds": 10},
        "checks": [{"name": name, "status": "passed"} for name in REQUIRED_MACHINE_QA_CHECKS],
    }), encoding="utf-8")
    (root / "manifest.json").write_text(json.dumps({
        "rendering": {"output_path": str(video)},
    }), encoding="utf-8")
    video.write_bytes(b"modified after QA")
    with pytest.raises(ValueError, match="SHA-256"):
        create_export_bundle(root, video)


def test_export_bundle_rejects_failed_machine_qa(tmp_path: Path) -> None:
    root = tmp_path / "artifacts"
    root.mkdir()
    (root / "qa-report.json").write_text(json.dumps({"status": "failed", "checks": []}), encoding="utf-8")
    video = tmp_path / "empty.mp4"
    video.write_bytes(b"fake")
    with pytest.raises(ValueError):
        create_export_bundle(root, video)
