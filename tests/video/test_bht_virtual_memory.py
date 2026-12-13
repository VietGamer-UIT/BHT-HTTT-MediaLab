"""Bộ nhớ ảo: kiểm tra đáp án của ba bài mẫu và đường đi tới cảnh Remotion."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.video.bht_algorithms import calculate_paging, calculate_working_set
from tools.video.bht_lesson import build_render_inputs

ROOT = Path(__file__).resolve().parents[2]
LESSONS = sorted((ROOT / "tests" / "fixtures" / "lessons").glob("virtual-memory-*.lesson.json"))
REFS = [1, 2, 3, 4, 2, 1, 5, 6, 2, 1, 2, 3, 7, 6, 3, 2, 1]


def test_fifo_lru_opt_page_faults_match_the_script() -> None:
    result = calculate_paging({"reference_string": REFS, "frame_count": 4})["results"]["algorithms"]
    assert {name: r["page_faults"] for name, r in result.items()} == {"FIFO": 13, "OPT": 8, "LRU": 10}
    # Trang 5 (lần truy xuất thứ 7) là lúc ba thuật toán chọn khác nhau.
    assert {name: r["steps"][6]["evicted"] for name, r in result.items()} == {"FIFO": 1, "LRU": 3, "OPT": 4}


def test_demand_paging_example_evicts_page_2() -> None:
    steps = calculate_paging({"reference_string": [2, 5, 2, 7], "frame_count": 2, "algorithms": ["FIFO"]})[
        "results"]["algorithms"]["FIFO"]["steps"]
    assert [s["hit"] for s in steps] == [False, False, True, False]
    assert steps[-1]["evicted"] == 2


def test_working_set_and_thrashing_risk() -> None:
    r = calculate_working_set({"reference_string": [9, 1, 3, 2, 6, 3], "delta": 4,
                               "process_wss": {"P1": 3, "P2": 4, "P3": 3}, "total_frames": 8})
    res = r["results"]
    assert res["window"] == [3, 2, 6, 3]
    assert res["working_set"] == [2, 3, 6] and res["wss"] == 3
    assert res["total_demand"] == 10 and res["thrashing_risk"] is True
    assert all(r["reverse_checks"].values())


@pytest.mark.parametrize("bad", [
    {"reference_string": [1], "delta": 0},
    {"reference_string": [1], "delta": 2, "total_frames": 4},
    {"reference_string": [1], "delta": 2, "extra": 1},
])
def test_working_set_rejects_bad_inputs(bad: dict) -> None:
    with pytest.raises(ValueError):
        calculate_working_set(bad)


def test_three_os_lessons_exist_and_build_cuts(tmp_path: Path) -> None:
    assert len(LESSONS) == 3
    kinds = set()
    for path in LESSONS:
        lesson = json.loads(path.read_text(encoding="utf-8"))
        lesson["voice_mode"] = "silent"
        payload = build_render_inputs(lesson, path.parent, tmp_path / (path.stem + ".mp4"), render_runtime="remotion")
        cuts = payload["edit_decisions"]["cuts"]
        assert cuts and all(c["out_seconds"] > c["in_seconds"] for c in cuts)
        kinds.update(c["type"] for c in cuts)
        assert 150 <= payload["edit_decisions"]["metadata"]["estimated_duration_seconds"] <= 330
    assert {"algorithm_simulator_scene", "flow_scene"} <= kinds
