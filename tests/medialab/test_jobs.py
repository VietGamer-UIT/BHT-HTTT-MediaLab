import sys
from pathlib import Path

import pytest

from medialab.jobs import Runner, Store, build_argv, read_log


def _runner(tmp_path: Path) -> tuple[Store, Runner]:
    store = Store(tmp_path / "home")
    runner = Runner(store, cwd=tmp_path)
    runner.start()
    return store, runner


def test_job_runs_and_logs(tmp_path):
    store, runner = _runner(tmp_path)
    p = store.create_project("Thử", "lecture", {"source": "x.mp4"})
    job = runner.submit(p["id"], [sys.executable, "-c", "print('xin chào')"])
    assert runner.wait_idle()
    runner.stop()
    done = store.get_job(job["id"])
    assert done["status"] == "done" and done["exit_code"] == 0
    assert "xin chào" in read_log(done["log_path"])


def test_failed_job_and_one_at_a_time(tmp_path):
    store, runner = _runner(tmp_path)
    p = store.create_project("Thử", "lecture", {"source": "x.mp4"})
    stamp = tmp_path / "order.txt"
    code = f"import time,sys;open(r'{stamp}','a').write(sys.argv[1]);time.sleep(0.3);open(r'{stamp}','a').write(sys.argv[1])"
    a = runner.submit(p["id"], [sys.executable, "-c", code, "a"])
    b = runner.submit(p["id"], [sys.executable, "-c", code + ";sys.exit(3)", "b"])
    assert runner.wait_idle()
    runner.stop()
    assert stamp.read_text() == "aabb"  # never interleaved
    assert store.get_job(a["id"])["status"] == "done"
    assert store.get_job(b["id"])["status"] == "failed"
    assert store.get_job(b["id"])["exit_code"] == 3


def test_cancel_running_and_queued(tmp_path):
    store, runner = _runner(tmp_path)
    p = store.create_project("Thử", "lecture", {"source": "x.mp4"})
    long = runner.submit(p["id"], [sys.executable, "-c", "import time;time.sleep(30)"])
    queued = runner.submit(p["id"], [sys.executable, "-c", "pass"])
    assert runner.cancel(queued["id"])
    for _ in range(100):
        if store.get_job(long["id"])["status"] == "running":
            break
        import time
        time.sleep(0.05)
    assert runner.cancel(long["id"])
    assert runner.wait_idle()
    runner.stop()
    assert store.get_job(long["id"])["status"] == "cancelled"
    assert store.get_job(queued["id"])["status"] == "cancelled"


def test_running_job_marked_interrupted_after_restart(tmp_path):
    store = Store(tmp_path / "home")
    p = store.create_project("Thử", "explainer", {"prompt": "x"})
    job = store.add_job(p["id"], ["python"])
    store.update_job(job["id"], status="running")
    again = Store(tmp_path / "home")
    assert again.get_job(job["id"])["status"] == "interrupted"
    assert again.list_projects()[0]["name"] == "Thử"


def test_build_argv(tmp_path):
    store = Store(tmp_path / "home")
    lec = store.create_project("A", "lecture", {"source": r"D:\v.mp4", "workflow": "lecture"})
    argv = build_argv(store, lec)
    assert argv[1:5] == ["-m", "lecture", "run", r"D:\v.mp4"] and argv[-2:] == ["--workflow", "lecture"]
    exp = store.create_project("B", "explainer", {"prompt": "đề", "inputs": ["a.pdf"], "use_ollama": True, "ocr": True})
    argv = build_argv(store, exp)
    assert "tools.video.bht_prompt_to_video" in argv and argv[argv.index("--input") + 1] == "a.pdf"
    assert "--ocr" in argv and argv[argv.index("--ollama-model") + 1] == "qwen3:4b"
    with pytest.raises(ValueError):
        build_argv(store, store.create_project("C", "explainer", {"prompt": " "}))
    with pytest.raises(ValueError):
        store.create_project("D", "other", {})
