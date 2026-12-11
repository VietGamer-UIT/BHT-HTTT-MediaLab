import json
import pytest
import lecture.project as project_module
from lecture.project import Project
from lib.observability import write_project_event


@pytest.mark.parametrize(
    "unsafe_slug",
    ["..", "../outside", "../../tmp/outside", "/tmp/outside", r"C:\\\\temp\\\\outside", "nested/project"],
)
def test_project_rejects_unsafe_project_identifiers(tmp_path, monkeypatch, unsafe_slug):
    monkeypatch.setattr(project_module, "PROJECTS_DIR", tmp_path / "projects")
    with pytest.raises(ValueError, match="Tên project không hợp lệ"):
        Project(unsafe_slug)


def test_project_resolves_to_a_direct_child_of_projects_root(tmp_path, monkeypatch):
    root = tmp_path / "projects"
    monkeypatch.setattr(project_module, "PROJECTS_DIR", root)
    project = Project("lesson-01")
    assert project.dir == root.resolve() / "lesson-01"
    assert project.dir.parent == root.resolve()


def test_project_event_is_structured_and_correlated_by_job(tmp_path):
    ok = write_project_event(
        tmp_path / "project-1", run_id="run-123", project_id="project-1",
        module="lecture.stages", event="stage_failed", stage="analyze", status="failed",
        duration_ms=1250, error_type="RuntimeError",
        next_action="Check the local media dependency and retry.",
        input_summary={"source_extension": ".mp4", "source_bytes": 4096, "source_items": 2},
    )
    assert ok is True
    path = tmp_path / "project-1" / "logs" / "medialab-events.jsonl"
    events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert len(events) == 1
    event = events[0]
    assert event["job_id"] == "run-123"
    assert event["project_id"] == "project-1"
    assert event["module"] == "lecture.stages"
    assert event["stage"] == "analyze"
    assert event["status"] == "failed"
    assert event["error_type"] == "RuntimeError"
    assert event["duration_ms"] == 1250
    assert event["input"]["source_extension"] == ".mp4"


def test_project_event_omits_paths_transcripts_and_credentials(tmp_path):
    write_project_event(
        tmp_path, run_id="run-private", project_id="project", module="lecture.stages",
        event="stage_failed", stage="ingest", status="failed", error_type="ValueError",
        input_summary={
            "source_extension": ".docx",
            "source_path": "/home/student/private/recording.docx",
            "transcript": "private transcript",
            "api_key": "must-not-be-written",
        },
    )
    line = (tmp_path / "logs" / "medialab-events.jsonl").read_text(encoding="utf-8")
    event = json.loads(line)
    assert "source_path" not in event
    assert "transcript" not in line
    assert "api_key" not in line
    assert "/home/student/private" not in line
    assert "private transcript" not in line


def test_project_event_returns_false_when_log_path_is_unwritable(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    (project / "logs").write_text("not a directory", encoding="utf-8")
    assert write_project_event(
        project, run_id="run-io", project_id="project", module="lecture.stages",
        event="stage_started", stage="ingest", status="in_progress",
    ) is False
