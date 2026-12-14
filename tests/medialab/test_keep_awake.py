import sys

from medialab import jobs


def test_a_job_keeps_windows_awake_only_while_it_runs(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(jobs, "keep_awake", lambda on: calls.append(on) or True)
    store = jobs.Store(tmp_path)
    project = store.create_project("Thử", "explainer", {"prompt": "x"})
    runner = jobs.Runner(store, cwd=tmp_path)
    runner.start()
    try:
        runner.submit(project["id"], [sys.executable, "-c", "pass"])
        assert runner.wait_idle(30)
    finally:
        runner.stop()
    assert calls == [True, False]


def test_keep_awake_is_a_no_op_off_windows(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    assert jobs.keep_awake(True) is False
