"""FastAPI app for the MediaLab hub. Listens on 127.0.0.1 only."""
from __future__ import annotations

import socket
import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from medialab import VERSION
from medialab.assistant import answer as assistant_answer
from medialab.jobs import REPO_ROOT, Runner, Store, build_argv, default_home, read_log

HERE = Path(__file__).resolve().parent
LOGO = REPO_ROOT / "assets" / "branding" / "ban-hoc-tap-httt" / "logo.png"


class AskMediaLab(BaseModel):
    message: str
    history: list[dict[str, str]] = Field(default_factory=list)


class NewProject(BaseModel):
    name: str
    kind: str
    source: str = ""
    workflow: str = ""
    prompt: str = ""
    inputs: list[str] = Field(default_factory=list)
    profile: str = "vertical_9_16"
    voice_mode: str = "local_tts"
    ocr: bool = False
    use_ollama: bool = False
    ollama_model: str = "qwen3:4b"


def _clean_path(raw: str) -> str:
    # "Copy as path" in Windows Explorer wraps the path in quotes.
    return raw.strip().strip('"').strip()


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def create_app(home: Path | None = None, start_runner: bool = True) -> FastAPI:
    store = Store(home or default_home())
    runner = Runner(store)
    reviews: dict[str, tuple[subprocess.Popen[bytes], int]] = {}

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        if start_runner:
            runner.start()
        yield
        for proc, _port in reviews.values():
            proc.terminate()
        if start_runner:
            runner.stop()

    app = FastAPI(title="MediaLab", lifespan=lifespan)
    app.state.store, app.state.runner = store, runner

    def project_or_404(pid: str) -> dict[str, Any]:
        try:
            return store.get_project(pid)
        except KeyError:
            raise HTTPException(404, "Không tìm thấy project") from None

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return (HERE / "hub.html").read_text(encoding="utf-8")

    @app.get("/brand/logo.png")
    def logo() -> FileResponse:
        return FileResponse(LOGO)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"app": "medialab", "version": VERSION}

    @app.post("/api/assistant")
    def assistant(body: AskMediaLab) -> dict[str, Any]:
        return assistant_answer(body.message, body.history)

    @app.get("/api/projects")
    def list_projects() -> list[dict[str, Any]]:
        return store.list_projects()

    @app.post("/api/projects")
    def create_project(body: NewProject) -> dict[str, Any]:
        params = body.model_dump(exclude={"name", "kind"})
        params["source"] = _clean_path(params["source"])
        params["inputs"] = [_clean_path(x) for x in params["inputs"] if _clean_path(x)]
        if body.kind == "lecture" and params["source"] and not Path(params["source"]).exists():
            raise HTTPException(400, "Không thấy video ở đường dẫn này trên máy")
        missing = [x for x in params["inputs"] if not Path(x).exists()]
        if missing:
            raise HTTPException(400, "Không thấy tệp: " + ", ".join(missing))
        try:
            return store.create_project(body.name, body.kind, params)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None

    @app.post("/api/projects/{pid}/files")
    async def upload(pid: str, name: str, request: Request) -> dict[str, Any]:
        """Save one dropped file into the project's input folder (raw body, no multipart)."""
        project_or_404(pid)
        safe = Path(name.replace("\\", "/")).name.strip()
        if not safe or safe.startswith("."):
            raise HTTPException(400, "Tên tệp không hợp lệ")
        dest = store.project_dir(pid) / "input" / safe
        dest.parent.mkdir(parents=True, exist_ok=True)
        size = 0
        with open(dest, "wb") as fh:
            async for chunk in request.stream():
                fh.write(chunk)
                size += len(chunk)
        return {"name": safe, "size": size}

    @app.get("/api/projects/{pid}")
    def get_project(pid: str) -> dict[str, Any]:
        project = project_or_404(pid)
        inp = store.project_dir(pid) / "input"
        project["files"] = sorted(f.name for f in inp.iterdir() if f.is_file()) if inp.is_dir() else []
        port = reviews.get(pid, (None, None))[1]
        project["review_url"] = f"http://127.0.0.1:{port}/" if port else None
        return project

    @app.post("/api/projects/{pid}/run")
    def run_project(pid: str) -> dict[str, Any]:
        project = project_or_404(pid)
        if any(j["status"] in ("queued", "running") for j in project["jobs"]):
            raise HTTPException(409, "Project này đang có việc chạy hoặc chờ chạy")
        try:
            argv = build_argv(store, project)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None
        return runner.submit(pid, argv)

    @app.post("/api/jobs/{jid}/cancel")
    def cancel_job(jid: str) -> dict[str, bool]:
        return {"cancelled": runner.cancel(jid)}

    @app.get("/api/jobs/{jid}/log")
    def job_log(jid: str) -> dict[str, Any]:
        try:
            job = store.get_job(jid)
        except KeyError:
            raise HTTPException(404, "Không tìm thấy việc") from None
        return {"status": job["status"], "log": read_log(job["log_path"])}

    @app.get("/api/projects/{pid}/script")
    def download_script(pid: str) -> FileResponse:
        project_or_404(pid)
        lesson = store.project_dir(pid) / "artifacts" / "lesson.json"
        if not lesson.is_file():
            raise HTTPException(404, "Project này chưa có kịch bản. Bấm Chạy trước.")
        # Another member opens this file with "Chèn kịch bản" and gets the same video, no AI needed.
        return FileResponse(lesson, media_type="application/json", filename=f"{pid}.lesson.json")

    @app.post("/api/projects/{pid}/review")
    def open_review(pid: str) -> dict[str, str]:
        project = project_or_404(pid)
        old = reviews.get(pid)
        if old and old[0].poll() is None:
            return {"url": f"http://127.0.0.1:{old[1]}/"}
        port = _free_port()
        if project["kind"] == "lecture":
            source = project["params"].get("source") or str(store.project_dir(pid) / "input")
            argv = [sys.executable, "-m", "lecture", "edit", source,
                    "--name", pid, "--no-browser", "--port", str(port)]
        else:
            art = store.project_dir(pid) / "artifacts"
            if not (art / "lesson.json").exists():
                raise HTTPException(409, "Chưa có bản nháp bài học. Bấm Chạy trước.")
            argv = [sys.executable, "-m", "tools.video.bht_review_server",
                    "--lesson", str(art / "lesson.json"), "--artifacts-dir", str(art),
                    "--port", str(port)]
        log = open(store.project_dir(pid) / "review.log", "ab")  # noqa: SIM115 - owned by child
        proc = subprocess.Popen(argv, cwd=REPO_ROOT, stdout=log, stderr=subprocess.STDOUT)
        reviews[pid] = (proc, port)
        return {"url": f"http://127.0.0.1:{port}/"}

    return app
