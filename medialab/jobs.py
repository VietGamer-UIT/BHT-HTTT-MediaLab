"""Project and job store (SQLite) plus a one-at-a-time job runner.

Heavy work (Whisper, Remotion, FFmpeg) runs one job at a time so a 16 GB RAM /
8 GB VRAM laptop is not asked to hold two models at once. Each job is a
subprocess of an existing CLI; the CLIs keep their own stage manifests, so a
job that was interrupted can be run again and continues where it stopped.
"""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
KINDS = ("lecture", "explainer")
# queued -> running -> done | failed | cancelled ; running -> interrupted (app closed)
FINAL = {"done", "failed", "cancelled", "interrupted"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL,
  created REAL NOT NULL, params TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
  status TEXT NOT NULL, created REAL NOT NULL, started REAL, finished REAL,
  exit_code INTEGER, argv TEXT NOT NULL, log_path TEXT NOT NULL
);
"""


def default_home() -> Path:
    return Path(os.environ.get("MEDIALAB_HOME") or Path.home() / "MediaLab")


class Store:
    def __init__(self, home: Path) -> None:
        self.home = home
        home.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(home / "medialab.db", check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(SCHEMA)
        # Jobs left "running" by a closed app are marked so the user can rerun them.
        self._db.execute("UPDATE jobs SET status='interrupted' WHERE status='running'")
        self._db.commit()

    def _q(self, sql: str, args: tuple = ()) -> list[dict[str, Any]]:
        with self._lock:
            cur = self._db.execute(sql, args)
            self._db.commit()
            return [dict(r) for r in cur.fetchall()]

    def project_dir(self, pid: str) -> Path:
        return self.home / "projects" / pid

    def create_project(self, name: str, kind: str, params: dict[str, Any]) -> dict[str, Any]:
        if kind not in KINDS:
            raise ValueError(f"unknown kind {kind!r}")
        name = name.strip()
        if not name:
            raise ValueError("project name is empty")
        pid = uuid.uuid4().hex[:12]
        self.project_dir(pid).mkdir(parents=True, exist_ok=True)
        self._q("INSERT INTO projects VALUES (?,?,?,?,?)",
                (pid, name, kind, time.time(), json.dumps(params, ensure_ascii=False)))
        return self.get_project(pid)

    def get_project(self, pid: str) -> dict[str, Any]:
        rows = self._q("SELECT * FROM projects WHERE id=?", (pid,))
        if not rows:
            raise KeyError(pid)
        p = rows[0]
        p["params"] = json.loads(p["params"])
        p["jobs"] = self._q("SELECT * FROM jobs WHERE project_id=? ORDER BY created DESC", (pid,))
        return p

    def list_projects(self) -> list[dict[str, Any]]:
        out = []
        for row in self._q("SELECT id FROM projects ORDER BY created DESC"):
            p = self.get_project(row["id"])
            p["last_job"] = p["jobs"][0] if p["jobs"] else None
            del p["jobs"]
            out.append(p)
        return out

    def add_job(self, pid: str, argv: list[str]) -> dict[str, Any]:
        jid = uuid.uuid4().hex[:12]
        log = self.project_dir(pid) / f"job-{jid}.log"
        self._q("INSERT INTO jobs (id,project_id,status,created,argv,log_path) VALUES (?,?,?,?,?,?)",
                (jid, pid, "queued", time.time(), json.dumps(argv), str(log)))
        return self.get_job(jid)

    def get_job(self, jid: str) -> dict[str, Any]:
        rows = self._q("SELECT * FROM jobs WHERE id=?", (jid,))
        if not rows:
            raise KeyError(jid)
        return rows[0]

    def update_job(self, jid: str, **fields: Any) -> None:
        cols = ",".join(f"{k}=?" for k in fields)
        self._q(f"UPDATE jobs SET {cols} WHERE id=?", (*fields.values(), jid))

    def next_queued(self) -> dict[str, Any] | None:
        rows = self._q("SELECT * FROM jobs WHERE status='queued' ORDER BY created LIMIT 1")
        return rows[0] if rows else None


def build_argv(store: Store, project: dict[str, Any]) -> list[str]:
    """Turn a project's saved parameters into the CLI call for its workflow."""
    p, py = project["params"], sys.executable
    uploads = store.project_dir(project["id"]) / "input"
    uploaded = sorted(str(f) for f in uploads.iterdir() if f.is_file()) if uploads.is_dir() else []
    if project["kind"] == "lecture":
        source = str(p.get("source", "")).strip() or (str(uploads) if uploaded else "")
        if not source:
            raise ValueError("lecture project needs a video file or folder")
        argv = [py, "-m", "lecture", "run", source, "--name", project["id"]]
        if p.get("workflow"):
            argv += ["--workflow", str(p["workflow"])]
        return argv
    prompt = str(p.get("prompt", "")).strip()
    inputs = [str(x) for x in p.get("inputs", []) if str(x).strip()] + uploaded
    if not prompt and not inputs:
        raise ValueError("explainer project needs a prompt or at least one document")
    pdir = store.project_dir(project["id"])
    argv = [py, "-m", "tools.video.bht_prompt_to_video", "--prompt", prompt,
            "--output", str(pdir / "video.mp4"), "--artifacts-dir", str(pdir / "artifacts"),
            "--profile", str(p.get("profile") or "vertical_9_16"),
            "--voice-mode", str(p.get("voice_mode") or "local_tts"), "--render"]
    for item in inputs:
        argv += ["--input", item]
    if p.get("ocr"):
        argv.append("--ocr")
    if p.get("use_ollama"):
        argv += ["--use-ollama", "--ollama-model", str(p.get("ollama_model") or "qwen3:4b")]
    return argv


class Runner:
    """Runs queued jobs one at a time in a background thread."""

    def __init__(self, store: Store, cwd: Path = REPO_ROOT) -> None:
        self.store, self.cwd = store, cwd
        self._proc: subprocess.Popen[bytes] | None = None
        self._current: str | None = None
        self._cancel = threading.Event()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()
        self.cancel(self._current or "")
        self._thread.join(timeout=10)

    def submit(self, pid: str, argv: list[str]) -> dict[str, Any]:
        job = self.store.add_job(pid, argv)
        self._wake.set()
        return job

    def cancel(self, jid: str) -> bool:
        job = self.store._q("SELECT status FROM jobs WHERE id=?", (jid,))
        if not job:
            return False
        if job[0]["status"] == "queued":
            self.store.update_job(jid, status="cancelled", finished=time.time())
            return True
        if jid == self._current:
            # The job may be marked running a moment before its process exists; _run checks this flag.
            self._cancel.set()
            proc = self._proc
            if proc is not None:
                proc.terminate()
            return True
        return False

    def wait_idle(self, timeout: float = 30) -> bool:
        end = time.time() + timeout
        while time.time() < end:
            if self._current is None and self.store.next_queued() is None:
                return True
            time.sleep(0.05)
        return False

    def _loop(self) -> None:
        while not self._stop.is_set():
            job = self.store.next_queued()
            if job is None:
                self._wake.wait(1.0)
                self._wake.clear()
                continue
            self._run(job)

    def _run(self, job: dict[str, Any]) -> None:
        jid = job["id"]
        self._current, self._cancel = jid, threading.Event()
        self.store.update_job(jid, status="running", started=time.time())
        env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
        code = -1
        keep_awake(True)
        try:
            with open(job["log_path"], "ab") as log:
                self._proc = subprocess.Popen(json.loads(job["argv"]), cwd=self.cwd, env=env,
                                              stdout=log, stderr=subprocess.STDOUT)
                if self._cancel.is_set():
                    self._proc.terminate()
                code = self._proc.wait()
        except OSError as exc:
            with open(job["log_path"], "a", encoding="utf-8") as log:
                log.write(f"\nKhông chạy được lệnh: {exc}\n")
        finally:
            keep_awake(False)
        status = "cancelled" if self._cancel.is_set() else ("done" if code == 0 else "failed")
        self.store.update_job(jid, status=status, exit_code=code, finished=time.time())
        self._proc, self._current = None, None


def keep_awake(on: bool) -> bool:
    """Tell Windows not to sleep while this thread runs a job; the screen may still turn off.
    A laptop that sleeps halfway through a 30-minute render loses the job. Returns True when
    Windows accepted the request (always False elsewhere)."""
    if sys.platform != "win32":
        return False
    import ctypes

    es_continuous, es_system_required = 0x80000000, 0x00000001
    try:
        flags = es_continuous | (es_system_required if on else 0)
        return bool(ctypes.windll.kernel32.SetThreadExecutionState(flags))
    except Exception:
        return False


def read_log(path: str, tail_bytes: int = 64_000) -> str:
    p = Path(path)
    if not p.exists():
        return ""
    data = p.read_bytes()[-tail_bytes:]
    return data.decode("utf-8", errors="replace")
