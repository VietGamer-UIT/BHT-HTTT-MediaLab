"""The script line 'Đồ thị:' that makes MediaLab draw a graph itself."""

from __future__ import annotations

import json

import pytest

from tools.video.bht_lesson import _cue_cut
from tools.video.bht_plot import PlotError, plot_figure
from tools.video.bht_script import parse_script


def test_curve_in_two_dimensions():
    fig = plot_figure("y = x^2 - 1, x từ -2 đến 2")
    assert fig["kind"] == "2d"
    assert len(fig["curves"]) == 1
    xs, ys = fig["x"], fig["curves"][0]["y"]
    assert xs[0] == pytest.approx(-2) and xs[-1] == pytest.approx(2)
    middle = len(xs) // 2
    assert ys[middle] == pytest.approx(-1, abs=1e-6)


def test_two_curves_and_pi_range():
    fig = plot_figure("y = sin(x); y = cos(x); x từ 0 đến 2pi")
    assert [c["label"] for c in fig["curves"]] == ["y = sin(x)", "y = cos(x)"]
    assert fig["xRange"][1] == pytest.approx(6.283, abs=1e-3)


def test_pole_does_not_blow_up_the_axis():
    fig = plot_figure("y = 1/x, x từ -3 đến 3")
    assert abs(fig["yRange"][0]) < 20 and abs(fig["yRange"][1]) < 20


def test_surfaces_over_a_disc():
    fig = plot_figure("y = 3 + x^2 + z^2; y = căn(x^2 + z^2) - 1; x^2 + z^2 <= 4")
    assert fig["kind"] == "3d"
    assert len(fig["surfaces"]) == 2
    top = fig["surfaces"][0]
    assert top["rows"] * top["cols"] == len(top["v"])
    assert max(v for v in top["v"] if v is not None) == pytest.approx(7, abs=0.05)
    assert len(json.dumps(fig)) < 80_000


def test_shaded_region():
    fig = plot_figure("x^2 + y^2 <= 4; y >= x")
    assert fig["kind"] == "2d"
    assert fig["regions"] and fig["regions"][0]["runs"]


@pytest.mark.parametrize("bad", [
    "y = __import__('os').system('echo hi')",
    "y = foo(x)",
    "y = x.real",
    "y = ",
    "trời đẹp quá",
])
def test_rejects_what_is_not_maths(bad):
    with pytest.raises(PlotError):
        plot_figure(bad)


SCRIPT = """# Thể tích vật thể
Môn: Giải tích
## Mở đầu
Hôm nay mình tính thể tích.
## Hai mặt cong
Vật thể nằm giữa hai mặt cong.
Đồ thị: y = 3 + x^2 + z^2; y = căn(x^2 + z^2) - 1; x^2 + z^2 <= 4
## Các bước
Ta làm ba bước.
- Tìm miền D
- Đổi sang tọa độ cực
- Tính tích phân
Đồ thị: x^2 + y^2 <= 4
## Tóm lại
Vậy là xong.
"""


def test_script_line_reaches_the_cut():
    lesson, _ = parse_script(SCRIPT)
    cues = [s["visual_cues"][0] for s in lesson["sections"]]
    assert cues[0]["type"] == "title"
    assert cues[1] == {"type": "diagram", "description": "Hai mặt cong",
                       "plot": "y = 3 + x^2 + z^2; y = căn(x^2 + z^2) - 1; x^2 + z^2 <= 4"}
    assert cues[2]["type"] == "flow" and cues[2]["plot"] == "x^2 + y^2 <= 4"
    assert all("Đồ thị" not in s["narration"] for s in lesson["sections"])

    section = lesson["sections"][1]
    cut = _cue_cut(cues[1], section, 0, 5, {}, {}, {}, {})
    assert cut["type"] == "bht_scene" and cut["bhtKind"] == "figure"
    assert cut["figure"]["plot"]["kind"] == "3d"

    cut = _cue_cut(cues[2], lesson["sections"][2], 0, 5, {}, {}, {}, {})
    assert cut["type"] == "flow_scene" and cut["figure"]["plot"]["kind"] == "2d"


def test_bad_plot_line_names_the_part():
    with pytest.raises(ValueError, match="Hai mặt cong"):
        parse_script(SCRIPT.replace("căn(x^2 + z^2)", "hello(x)"))
