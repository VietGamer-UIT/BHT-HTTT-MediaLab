import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

from medialab.app import create_app  # noqa: E402


@pytest.fixture()
def client(tmp_path):
    with TestClient(create_app(tmp_path / "home", start_runner=False)) as c:
        yield c


def test_index_and_logo(client):
    r = client.get("/")
    assert r.status_code == 200 and "MediaLab" in r.text and r.text.count("<script>") == 1
    assert client.get("/brand/logo.png").status_code == 200


def test_create_and_queue(client, tmp_path):
    video = tmp_path / "bai.mp4"
    video.write_bytes(b"x")
    r = client.post("/api/projects", json={"name": "Buổi 3", "kind": "lecture", "source": f'"{video}"'})
    assert r.status_code == 200, r.text
    pid = r.json()["id"]
    assert r.json()["params"]["source"] == str(video)  # quotes from "Copy as path" removed
    job = client.post(f"/api/projects/{pid}/run", json={}).json()
    assert job["status"] == "queued"
    assert client.post(f"/api/projects/{pid}/run", json={}).status_code == 409
    assert client.post(f"/api/jobs/{job['id']}/cancel", json={}).json() == {"cancelled": True}
    assert client.get(f"/api/projects/{pid}").json()["jobs"][0]["status"] == "cancelled"
    assert [p["id"] for p in client.get("/api/projects").json()] == [pid]


def test_validation(client):
    assert client.post("/api/projects", json={"name": "x", "kind": "lecture", "source": "Z:/khong-co.mp4"}).status_code == 400
    assert client.post("/api/projects", json={"name": "x", "kind": "explainer", "prompt": "đề", "inputs": ["Z:/khong-co.pdf"]}).status_code == 400
    pid = client.post("/api/projects", json={"name": "x", "kind": "explainer", "prompt": "đề"}).json()["id"]
    assert client.post(f"/api/projects/{pid}/review", json={}).status_code == 409  # no lesson yet
    assert client.get("/api/projects/khong-co").status_code == 404


def test_upload_then_run_uses_input_folder(client):
    pid = client.post("/api/projects", json={"name": "Kéo thả", "kind": "lecture"}).json()["id"]
    assert client.post(f"/api/projects/{pid}/run", json={}).status_code == 400  # nothing uploaded yet
    r = client.post(f"/api/projects/{pid}/files", params={"name": "..\\bai 1.mp4"}, content=b"abc")
    assert r.json() == {"name": "bai 1.mp4", "size": 3}
    assert client.get(f"/api/projects/{pid}").json()["files"] == ["bai 1.mp4"]
    job = client.post(f"/api/projects/{pid}/run", json={}).json()
    assert job["argv"].endswith("input\"]") or "input" in job["argv"]
