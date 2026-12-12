"""Local review page: shows each gate, saves edits, runs the next stage."""

from __future__ import annotations

import threading
import webbrowser
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from lecture.project import Project, ffmpeg, stages
from lecture.stages import REVIEWED, advance, approve, clean, current
from lib.branding import load_brand

PAGE = Path(__file__).with_name("review.html")


def create_app(project: Project) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    state: dict[str, Any] = {"busy": False, "log": "", "error": ""}
    lock = threading.Lock()
    frames = threading.Semaphore(3)  # a page of thumbnails must not start dozens of ffmpeg

    def work() -> None:
        try:
            advance(project, lambda line: state.update(log=line))
        except Exception as exc:
            state["error"] = str(exc)
        finally:
            state["busy"] = False

    def start() -> None:
        with lock:
            if state["busy"]:
                raise HTTPException(409, "Đang chạy, chờ xong bước này.")
            state.update(busy=True, log="", error="")
        threading.Thread(target=work, daemon=True).start()

    def idle() -> None:
        if state["busy"]:
            raise HTTPException(409, "Đang chạy, chờ xong bước này.")

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        # Blocks DNS rebinding and cross-site posts: the page can read private recordings.
        if request.url.hostname not in ("127.0.0.1", "localhost"):
            return JSONResponse({"detail": "Chỉ dùng trên máy này."}, 403)
        if request.method == "POST" and request.headers.get("content-type") != "application/json":
            return JSONResponse({"detail": "Yêu cầu không hợp lệ."}, 415)
        return await call_next(request)

    @app.exception_handler(ValueError)
    @app.exception_handler(KeyError)
    async def bad_input(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, 400)

    @app.get("/", response_class=HTMLResponse)
    def page() -> str:
        return PAGE.read_text(encoding="utf-8")

    @app.get("/brand/logo.png")
    def logo() -> FileResponse:
        # The page header shows the official BHT logo from the active brand profile.
        try:
            path = (load_brand() or {}).get("logo_path")
        except Exception:
            path = None
        if not path or not Path(path).is_file():
            raise HTTPException(404)
        return FileResponse(path, headers={"Cache-Control": "max-age=3600"})

    @app.get("/api/state")
    def read_state() -> dict[str, Any]:
        return {
            **state, "slug": project.slug, "folder": str(project.renders / "package"),
            "stages": [{"name": s, "status": project.status(s)} for s in stages()],
            "current": current(project), "source": project.load("source"),
        }

    @app.get("/api/data/{name}")
    def read_data(name: str) -> Any:
        if name not in {*REVIEWED.values(), "report", "transcript", "script"}:
            raise HTTPException(404)
        return project.load(name, {})

    @app.post("/api/data/{name}")
    def save_data(name: str, data: dict[str, Any]) -> Any:
        idle()
        stage = current(project)
        # Only the gate that is open can change, otherwise an approval would cover unseen edits.
        if REVIEWED.get(stage or "") != name or project.status(stage) != "awaiting_human":
            raise HTTPException(409, "Bước này đã duyệt. Bấm 'Mở lại' để sửa.")
        project.save(name, clean(project, name, data))
        return project.load(name)

    @app.post("/api/approve/{stage}")
    def do_approve(stage: str) -> dict[str, bool]:
        idle()
        approve(project, stage, lambda line: state.update(log=line))
        start()
        return {"ok": True}

    @app.post("/api/reopen/{stage}")
    def do_reopen(stage: str) -> dict[str, bool]:
        idle()
        if stage not in stages():
            raise HTTPException(404)
        project.reopen(stage)
        start()
        return {"ok": True}

    @app.post("/api/retry")
    def retry() -> dict[str, bool]:
        start()
        return {"ok": True}

    @app.get("/api/frame/{which}")
    def frame(which: str, t: float) -> FileResponse:
        video = {"source": project.source, "final": project.renders / "final.mp4"}.get(which)
        if not video or not video.is_file():
            raise HTTPException(404)
        stamp = video.stat().st_mtime_ns % 10**10
        path = project.work / "frames" / f"{which}-{stamp}-{round(t * 10)}.jpg"
        if not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            # Unique name: the browser may ask for the same frame twice at once.
            partial = path.with_name(f"{path.stem}-{threading.get_ident()}.part.jpg")
            with frames:
                ffmpeg("-ss", max(0.0, t), "-i", video, "-frames:v", "1", "-vf", "scale=960:-2", "-q:v", "4", partial)
            partial.replace(path)
        return FileResponse(path)

    @app.get("/api/item/{item_id}")
    def item_frame(item_id: str) -> FileResponse:
        item = next((i for i in project.load("source").get("items", []) if i["id"] == item_id), None)
        if not item:
            raise HTTPException(404)
        path = project.work / "frames" / f"item-{item_id}-{item['bytes']}-{int(item['mtime'])}.jpg"
        if not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            seek = ("-ss", item["seconds"] / 3) if item["kind"] == "video" else ()
            partial = path.with_name(f"{path.stem}-{threading.get_ident()}.part.jpg")
            with frames:
                ffmpeg(*seek, "-i", item["path"], "-frames:v", "1", "-vf", "scale=320:-2", "-q:v", "5", partial)
            partial.replace(path)
        return FileResponse(path)

    @app.get("/media/{which}")
    def media(which: str) -> FileResponse:
        files = {"source": project.source, "final.mp4": project.renders / "final.mp4",
                 "thumbnail.jpg": project.renders / "package" / "thumbnail.jpg",
                 **{p.name: p for p in (project.renders / "clips").glob("*.mp4")}}
        if which not in files or not files[which].is_file():
            raise HTTPException(404)
        return FileResponse(files[which], headers={"Cache-Control": "no-cache"})

    start()
    return app


def serve(project: Project, port: int, browser: bool = True) -> None:
    url = f"http://127.0.0.1:{port}"
    print(f"Trang duyệt: {url}\nĐể cửa sổ này mở. Bấm Ctrl+C để dừng; lần sau chạy tiếp được.", flush=True)
    if browser:
        threading.Timer(1.5, webbrowser.open, [url]).start()
    uvicorn.run(create_app(project), host="127.0.0.1", port=port, log_level="warning")
