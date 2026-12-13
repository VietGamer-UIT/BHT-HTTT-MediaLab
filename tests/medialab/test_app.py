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


def test_hub_has_the_medialab_helper_in_the_corner(client):
    page = client.get("/").text
    assert 'class="ml-fab"' in page and "padding-bottom:112px" in page


def test_helper_answers_without_ollama(client, monkeypatch):
    import medialab.assistant as assistant

    monkeypatch.setattr(assistant, "OLLAMA_URL", "http://127.0.0.1:9")
    monkeypatch.setattr(assistant.answer, "__defaults__", None)
    monkeypatch.setattr(assistant.answer, "__kwdefaults__", {"url": "http://127.0.0.1:9"})
    reply = client.post("/api/assistant", json={"message": "Làm sao tạo video giải bài?"}).json()
    assert reply["source"] == "offline"
    assert "Tạo video giải bài" in reply["reply"]


def test_offline_answers_match_vietnamese_without_accents():
    from medialab.assistant import FALLBACK, offline_answer

    assert "MediaLab.cmd" in offline_answer("cai dat the nao")
    assert "Whisper" in offline_answer("Phụ đề lấy từ đâu?")
    assert offline_answer("thời tiết hôm nay") == FALLBACK


def test_health_reports_the_version(client):
    from medialab import VERSION

    assert client.get("/api/health").json() == {"app": "medialab", "version": VERSION}


def test_running_version_is_none_on_a_free_port():
    import socket

    from medialab.__main__ import _running_version

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    assert _running_version(port) is None
