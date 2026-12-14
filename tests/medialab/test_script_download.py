import json

from fastapi.testclient import TestClient

from medialab.app import create_app
from medialab.jobs import KINDS

KIND = next(k for k in KINDS if k != "lecture")


def test_a_finished_lesson_can_be_downloaded_for_another_machine(tmp_path):
    app = create_app(home=tmp_path, start_runner=False)
    client = TestClient(app)
    pid = client.post("/api/projects", json={"name": "Bài 7", "kind": KIND, "prompt": "x"}).json()["id"]
    assert client.get(f"/api/projects/{pid}/script").status_code == 404
    art = app.state.store.project_dir(pid) / "artifacts" if hasattr(app.state, "store") else next(tmp_path.rglob(pid)) / "artifacts"
    art.mkdir(parents=True, exist_ok=True)
    (art / "lesson.json").write_text(json.dumps({"title": "Bài 7"}), encoding="utf-8")
    reply = client.get(f"/api/projects/{pid}/script")
    assert reply.status_code == 200
    assert reply.json()["title"] == "Bài 7"
    assert f"{pid}.lesson.json" in reply.headers["content-disposition"]
