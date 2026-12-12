"""Loopback-only human review UI for BHT Explainer artifacts."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from tools.video.bht_export import REQUIRED_MACHINE_QA_CHECKS


FINAL_CHECKS = (
    "script_accuracy",
    "calculation_accuracy",
    "technical_terms",
    "narration_listening",
    "subtitle_sync_and_proofreading",
    "visual_watch_through",
    "source_and_permissions_review",
)


class ApprovalRequest(BaseModel):
    reviewer_name: str = Field(min_length=2, max_length=120)
    script_approved: bool
    calculation_approved: bool | None = None
    notes: str = Field(default="", max_length=2000)


class FinalReviewRequest(BaseModel):
    reviewer_name: str = Field(min_length=2, max_length=120)
    checks: dict[str, bool]
    accept_machine_warnings: bool = False
    notes: str = Field(default="", max_length=2000)


def _read_json(path: Path, default: Any = None) -> Any:
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _atomic_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, path)


def create_review_app(lesson_path: Path, artifacts_dir: Path | None = None) -> FastAPI:
    lesson_file = Path(lesson_path).expanduser().resolve()
    root = Path(artifacts_dir).expanduser().resolve() if artifacts_dir else lesson_file.parent
    if not lesson_file.is_file():
        raise FileNotFoundError("Không tìm thấy lesson JSON: " + str(lesson_file))
    app = FastAPI(title="BHT Explainer Review", docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        # Blocks DNS rebinding and cross-site posts: the page shows lesson content and local paths.
        if request.url.hostname not in ("127.0.0.1", "localhost"):
            return JSONResponse({"detail": "Chỉ dùng trên máy này."}, 403)
        origin = request.headers.get("origin")
        if request.method == "POST":
            if origin and urlsplit(origin).hostname not in ("127.0.0.1", "localhost"):
                return JSONResponse({"detail": "Yêu cầu không hợp lệ."}, 403)
            if request.headers.get("content-type", "").split(";")[0].strip() != "application/json":
                return JSONResponse({"detail": "Yêu cầu không hợp lệ."}, 415)
        return await call_next(request)

    def reviewed_lesson() -> Path:
        # Export checks the artifacts copy, so the approval must hash that same file.
        copy = root / "lesson.json"
        return copy if copy.is_file() else lesson_file

    @app.get("/", response_class=HTMLResponse)
    async def index() -> str:
        return REVIEW_HTML

    @app.get("/api/state")
    async def state() -> JSONResponse:
        lesson = _read_json(lesson_file, {})
        final_review = _read_json(root / "final_review.json", {"status": "pending"})
        output_path = _read_json(root / "manifest.json", {}).get("rendering", {}).get("output_path")
        if final_review.get("status") == "approved" and output_path and Path(output_path).is_file():
            if (final_review.get("video_sha256") != _sha256(Path(output_path))
                    or final_review.get("lesson_sha256") != _sha256(reviewed_lesson())):
                final_review = {**final_review, "status": "stale"}
        return JSONResponse({
            "lesson": lesson,
            "sources": _read_json(root / "sources.json", {}),
            "calculations": _read_json(root / "calculations.json", {}),
            "scene_plan": _read_json(root / "scene-plan.json", []),
            "qa_report": _read_json(root / "qa-report.json", {}),
            "final_review": final_review,
            "lesson_path": str(lesson_file),
            "artifacts_dir": str(root),
            "render_output": output_path,
        })

    @app.get("/api/video")
    async def video_preview() -> FileResponse:
        output_path = _read_json(root / "manifest.json", {}).get("rendering", {}).get("output_path")
        if not output_path or not Path(output_path).is_file():
            raise HTTPException(status_code=404, detail="Chưa có video render.")
        return FileResponse(Path(output_path), media_type="video/mp4", filename=Path(output_path).name)

    @app.get("/api/subtitles")
    async def subtitle_download() -> FileResponse:
        subtitle = root / "subtitles.vi.srt"
        if not subtitle.is_file():
            raise HTTPException(status_code=404, detail="Chưa có file SRT.")
        return FileResponse(subtitle, media_type="application/x-subrip", filename=subtitle.name)

    @app.post("/api/approve")
    async def approve(request: ApprovalRequest) -> JSONResponse:
        lesson = _read_json(lesson_file)
        if not isinstance(lesson, dict):
            raise HTTPException(status_code=400, detail="Lesson JSON không hợp lệ.")
        timestamp = datetime.now(timezone.utc).isoformat()
        lesson["script_review"] = {
            "status": "approved" if request.script_approved else "changes_requested",
            "reviewed_by": request.reviewer_name.strip(),
            "reviewed_at": timestamp,
            "notes": request.notes.strip() or None,
        }
        if lesson.get("worked_examples"):
            if request.calculation_approved is None:
                raise HTTPException(status_code=400, detail="Lesson có worked examples; phải duyệt phép tính riêng.")
            lesson["calculation_review"] = {
                "status": "approved" if request.calculation_approved else "changes_requested",
                "reviewed_by": request.reviewer_name.strip(),
                "reviewed_at": timestamp,
                "notes": request.notes.strip() or None,
            }
        _atomic_json(lesson_file, lesson)
        if (root / "lesson.json").resolve() != lesson_file:
            _atomic_json(root / "lesson.json", lesson)
        return JSONResponse({"status": "saved", "script_review": lesson["script_review"],
                             "calculation_review": lesson.get("calculation_review")})

    @app.post("/api/final-review")
    async def final_review(request: FinalReviewRequest) -> JSONResponse:
        lesson = _read_json(lesson_file, {})
        required_checks = list(FINAL_CHECKS)
        if lesson.get("voice_mode", "supplied_audio") == "silent":
            required_checks.remove("narration_listening")
        if not lesson.get("worked_examples"):
            required_checks.remove("calculation_accuracy")
        missing = [name for name in required_checks if request.checks.get(name) is not True]
        if missing:
            raise HTTPException(status_code=400, detail={"message": "Còn mục chưa được xác nhận.",
                                                         "missing": missing})
        script = lesson.get("script_review", {}).get("status")
        if script != "approved":
            raise HTTPException(status_code=409, detail="Script phải được duyệt trước.")
        if lesson.get("worked_examples") and lesson.get("calculation_review", {}).get("status") != "approved":
            raise HTTPException(status_code=409, detail="Phép tính phải được duyệt trước.")
        video = _read_json(root / "manifest.json", {}).get("rendering", {}).get("output_path")
        if not video or not Path(video).is_file():
            raise HTTPException(status_code=409, detail="Chưa có video render để xem duyệt.")
        qa = _read_json(root / "qa-report.json", {})
        if qa.get("output_sha256") != _sha256(Path(video)):
            raise HTTPException(status_code=409, detail="Video đã thay đổi sau lần kiểm tra máy. Chạy lại kiểm tra rồi mới duyệt.")
        qa_checks = qa.get("checks", [])
        check_names = {item.get("name") for item in qa_checks if isinstance(item, dict)}
        missing_machine_checks = sorted(REQUIRED_MACHINE_QA_CHECKS - check_names)
        if missing_machine_checks:
            raise HTTPException(status_code=409, detail={
                "message": "Chưa đủ machine QA evidence để duyệt final.",
                "missing": missing_machine_checks,
            })
        if qa.get("status") == "failed" or any(
            item.get("status") == "failed" for item in qa_checks if isinstance(item, dict)
        ):
            raise HTTPException(status_code=409, detail="Machine QA đang failed; không thể duyệt final.")
        machine_warnings = [item.get("name") for item in qa_checks
                            if isinstance(item, dict) and item.get("status") == "needs_review"]
        if machine_warnings and not request.accept_machine_warnings:
            raise HTTPException(status_code=400, detail={
                "message": "Cần xác nhận đã kiểm tra và chấp nhận từng warning machine QA.",
                "warnings": machine_warnings,
            })
        resolved_checks = {name: bool(request.checks.get(name)) for name in FINAL_CHECKS}
        if lesson.get("voice_mode", "supplied_audio") == "silent":
            resolved_checks["narration_listening"] = "not_applicable"
        if not lesson.get("worked_examples"):
            resolved_checks["calculation_accuracy"] = "not_applicable"
        result = {
            "schema_version": "1.0",
            "status": "approved",
            "reviewed_by": request.reviewer_name.strip(),
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "notes": request.notes.strip() or None,
            "video_sha256": _sha256(Path(video)),
            "lesson_sha256": _sha256(reviewed_lesson()),
            "checks": resolved_checks,
        }
        _atomic_json(root / "final_review.json", result)
        human_review = qa.setdefault("human_review", {})
        for name, value in resolved_checks.items():
            human_review[name] = value if value == "not_applicable" else "approved"
        human_review["final_review"] = "approved"
        for item in qa.get("checks", []):
            if item.get("status") == "needs_review":
                item["status_before_human_review"] = "needs_review"
                item["status"] = "accepted_by_human"
                item["reviewed_by"] = request.reviewer_name.strip()
        _atomic_json(root / "qa-report.json", qa)
        return JSONResponse(result)

    return app


REVIEW_HTML = """<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BHT Explainer · Duyệt bài</title>
<style>
body{font:16px/1.5 system-ui,sans-serif;max-width:980px;margin:32px auto;padding:0 18px;color:#142033;background:#fbf8f2}
h1,h2{color:#0b1b33}section{background:white;border:1px solid #d9e8f2;border-radius:14px;padding:18px;margin:16px 0}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f4f7fa;padding:12px;border-radius:8px;max-height:380px;overflow:auto}
label{display:block;margin:9px 0}input,textarea{font:inherit;padding:8px;max-width:100%}button{padding:10px 16px;border:0;border-radius:9px;background:#0b1b33;color:white;cursor:pointer;margin:8px 0}
.warning{color:#9a4b00}small{color:#536174}
</style></head><body>
<h1>BHT Explainer · Human Review</h1>
<p class="warning">Giao diện chỉ bind loopback. Đọc lesson, nguồn, phép tính và video; việc nhấn duyệt là hành động của người dùng.</p>
<section><h2>Video render</h2><video id="preview" controls playsinline style="width:100%;max-height:70vh;background:#111"></video><p><a href="/api/subtitles">Mở file phụ đề SRT</a></p></section>
<section><h2>Lesson và provenance</h2><pre id="lesson">Đang tải…</pre></section>
<section><h2>Sources và calculations</h2><pre id="sources"></pre><pre id="calculations"></pre></section>
<section><h2>Scene plan và machine QA</h2><pre id="scenes"></pre><pre id="qa"></pre></section>
<section><h2>Duyệt script / phép tính trước render</h2>
<label>Tên người duyệt <input id="reviewer" maxlength="120" required></label>
<label><input type="checkbox" id="script"> Tôi đã kiểm tra lời giảng, fact và nguồn.</label>
<label id="calcrow"><input type="checkbox" id="calculation"> Tôi đã kiểm tra công thức, đơn vị và phép tính.</label>
<label>Ghi chú <textarea id="notes" rows="3"></textarea></label>
<button id="approve">Lưu trạng thái duyệt nội dung</button><p id="approval-result"></p></section>
<section><h2>Duyệt bản render cuối</h2>
<p>Chỉ đánh dấu sau khi đã xem toàn bộ video, nghe narration và so khớp phụ đề.</p>
<div id="checks"></div>
<label><input type="checkbox" id="accept-warnings"> Tôi đã kiểm tra trực tiếp và chấp nhận các cảnh báo machine QA được liệt kê.</label>
<label>Tên người duyệt cuối <input id="final-reviewer" maxlength="120"></label>
<label>Ghi chú cuối <textarea id="final-notes" rows="3"></textarea></label>
<button id="final-approve">Xác nhận final review</button><p id="final-result"></p></section>
<script>
const names=["script_accuracy","calculation_accuracy","technical_terms","narration_listening","subtitle_sync_and_proofreading","visual_watch_through","source_and_permissions_review"];
const labels=["Độ chính xác nội dung","Độ chính xác phép tính","Thuật ngữ chuyên môn","Đã nghe narration","Đã so khớp và sửa phụ đề","Đã xem toàn bộ hình ảnh/video","Nguồn và quyền sử dụng"];
const checks=document.getElementById("checks");
names.forEach((name,i)=>{const label=document.createElement("label");const input=document.createElement("input");input.type="checkbox";input.dataset.check=name;label.append(input,document.createTextNode(" "+labels[i]));checks.append(label);});
async function refresh(){const r=await fetch("/api/state");const s=await r.json();
document.getElementById("lesson").textContent=JSON.stringify(s.lesson,null,2);
document.getElementById("sources").textContent=JSON.stringify(s.sources,null,2);
document.getElementById("calculations").textContent=JSON.stringify(s.calculations,null,2);
document.getElementById("scenes").textContent=JSON.stringify(s.scene_plan,null,2);
document.getElementById("qa").textContent=JSON.stringify(s.qa_report,null,2);
document.getElementById("calcrow").hidden=!((s.lesson.worked_examples||[]).length);
const video=document.getElementById("preview");if(s.render_output){if(!video.src.endsWith("/api/video"))video.src="/api/video";}else{video.removeAttribute("src");}
}
document.getElementById("approve").onclick=async()=>{const body={reviewer_name:document.getElementById("reviewer").value,script_approved:document.getElementById("script").checked,calculation_approved:document.getElementById("calculation").checked,notes:document.getElementById("notes").value};
const r=await fetch("/api/approve",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});document.getElementById("approval-result").textContent=JSON.stringify(await r.json());await refresh();};
document.getElementById("final-approve").onclick=async()=>{const body={reviewer_name:document.getElementById("final-reviewer").value,checks:Object.fromEntries([...checks.querySelectorAll("input")].map(x=>[x.dataset.check,x.checked])),accept_machine_warnings:document.getElementById("accept-warnings").checked,notes:document.getElementById("final-notes").value};
const r=await fetch("/api/final-review",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});document.getElementById("final-result").textContent=JSON.stringify(await r.json());await refresh();};
refresh();
</script></body></html>"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Open the local BHT human-review page.")
    parser.add_argument("--lesson", type=Path, required=True)
    parser.add_argument("--artifacts-dir", type=Path)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        raise ValueError("Port phải nằm trong 1024..65535.")
    import uvicorn
    uvicorn.run(create_review_app(args.lesson, args.artifacts_dir), host="127.0.0.1", port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
