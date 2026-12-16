"""Turn a short math line from a script into a figure the video draws itself.

Lines look like what a student types:

    Đồ thị: y = x^2 - 1, x từ -2 đến 2
    Đồ thị: y = 3 + x^2 + z^2; y = căn(x^2 + z^2) - 1; x^2 + z^2 <= 4
    Đồ thị: x^2 + y^2 <= 4; y >= x

* ``v = f(a)`` with one letter on the right is a curve on a 2D plane.
* ``v = f(a, b)`` with two letters is a surface in 3D, drawn as a turning wireframe.
* an inequality in two letters is the domain of the surfaces, or a shaded region when there is no surface.

Only numbers go to the renderer (points, grids, cells), so the video needs no plotting library and
no picture file. Formulas are read with a small whitelist, never with ``eval``.
"""

from __future__ import annotations

import ast
import math
import re
from typing import Any

import numpy as np

from tools.video.bht_math_text import pretty_math

FUNCS = {
    "sin": np.sin, "cos": np.cos, "tan": np.tan, "exp": np.exp, "ln": np.log, "log": np.log,
    "sqrt": np.sqrt, "abs": np.abs, "arcsin": np.arcsin, "arccos": np.arccos, "arctan": np.arctan,
    "sinh": np.sinh, "cosh": np.cosh, "tanh": np.tanh,
}
CONSTS = {"pi": math.pi, "e": math.e}
COLORS = ("#4CC2FF", "#FFB84D", "#4ADE9B", "#FF6B81", "#C4A7FF")
NUM = r"-?\s*(?:\d+(?:[.,]\d+)?)?\s*(?:pi|π)?(?:\s*/\s*\d+)?"
RANGE_RE = re.compile(rf"\b([a-z])\s*(?:từ|tu|from|∈|in)\s*\[?\s*({NUM})\s*(?:đến|den|to|,|\.\.)\s*({NUM})\s*\]?",
                      re.IGNORECASE)
CMP_RE = re.compile(r"(<=|>=|≤|≥|<|>)")


class PlotError(ValueError):
    """The line cannot be drawn; the message says why, in Vietnamese."""


def _to_python(text: str) -> str:
    """Rewrite the formula as a Python expression: x^2 → x**2, 2x → 2*x, căn(…) → sqrt(…)."""
    s = text.strip().replace("−", "-").replace("·", "*").replace("×", "*").replace("π", "pi")
    s = re.sub(r"căn\s*bậc\s*hai\s*\(|căn\s*\(|√\s*\(", "sqrt(", s, flags=re.IGNORECASE)
    s = re.sub(r"√\s*([a-z0-9.]+)", r"sqrt(\1)", s)
    s = s.replace("^", "**").replace("²", "**2").replace("³", "**3")
    s = re.sub(r"(\d)\s*([a-z(])", r"\1*\2", s)           # 2x, 2(x+1)
    s = re.sub(r"\)\s*([a-z0-9(])", r")*\1", s)          # (x+1)(x-1), (x)2
    names = "|".join(sorted(FUNCS, key=len, reverse=True))
    # Two single letters side by side, like "xz", mean a product; function names stay whole.
    s = re.sub(rf"\b(?!(?:{names}|pi)\b)([a-z])([a-z])\b", r"\1*\2", s)
    return s


def _names(tree: ast.AST) -> set[str]:
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id not in FUNCS and node.id not in CONSTS:
            out.add(node.id)
    return out


def _compile(text: str) -> tuple[ast.Expression, set[str]]:
    try:
        tree = ast.parse(_to_python(text), mode="eval")
    except SyntaxError as exc:
        raise PlotError(f"Chưa đọc được công thức \"{text.strip()}\".") from exc
    allowed = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Load, ast.Constant,
               ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.USub, ast.UAdd, ast.Mod)
    for node in ast.walk(tree):
        if not isinstance(node, allowed):
            raise PlotError(f"Công thức \"{text.strip()}\" có phần chưa hỗ trợ.")
        if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id in FUNCS):
            raise PlotError(f"Công thức \"{text.strip()}\" dùng hàm chưa hỗ trợ.")
        if isinstance(node, ast.Constant) and not isinstance(node.value, (int, float)):
            raise PlotError(f"Công thức \"{text.strip()}\" có chữ không phải số.")
    names = _names(tree)
    bad = [n for n in names if len(n) != 1]
    if bad:
        raise PlotError(f"Công thức \"{text.strip()}\" có tên lạ: {', '.join(sorted(bad))}.")
    return tree, names


def _evaluate(tree: ast.Expression, env: dict[str, Any]) -> np.ndarray:
    def ev(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant):
            return float(node.value)
        if isinstance(node, ast.Name):
            return CONSTS[node.id] if node.id in CONSTS else env[node.id]
        if isinstance(node, ast.UnaryOp):
            value = ev(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.Call):
            return FUNCS[node.func.id](*[ev(arg) for arg in node.args])
        left, right = ev(node.left), ev(node.right)
        op = node.op
        if isinstance(op, ast.Add):
            return left + right
        if isinstance(op, ast.Sub):
            return left - right
        if isinstance(op, ast.Mult):
            return left * right
        if isinstance(op, ast.Div):
            return left / right
        if isinstance(op, ast.Mod):
            return left % right
        return np.power(left, right)

    with np.errstate(all="ignore"):
        shape = np.broadcast(*[np.asarray(v) for v in env.values()]).shape if env else ()
        return np.broadcast_to(np.asarray(ev(tree), dtype=float), shape).copy()


def _number(text: str) -> float:
    text = text.replace(",", ".").strip()
    if not text or text == "-":
        raise PlotError("Khoảng vẽ cần hai số, ví dụ x từ -2 đến 2.")
    tree, names = _compile(text)
    if names:
        raise PlotError(f"Khoảng vẽ \"{text}\" cần là số.")
    return float(_evaluate(tree, {}))


def _parse(line: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, tuple[float, float]]]:
    """Split the line into equations, inequalities and ranges."""
    ranges: dict[str, tuple[float, float]] = {}
    for m in RANGE_RE.finditer(line):
        lo, hi = _number(m.group(2)), _number(m.group(3))
        if lo < hi:
            ranges[m.group(1).lower()] = (lo, hi)
    line = RANGE_RE.sub("", line)
    equations, inequalities = [], []
    for part in re.split(r";|\n", line):
        part = re.sub(r"^(trên|tren|với|voi|miền|mien|khi|với miền)\s*:?\s+", "", part.strip().strip(",").strip())
        if not part:
            continue
        pieces = CMP_RE.split(part)
        if len(pieces) >= 3:
            exprs, ops = pieces[0::2], pieces[1::2]
            trees = [_compile(e) for e in exprs]
            names = set().union(*(t[1] for t in trees))
            inequalities.append({"text": part, "trees": [t[0] for t in trees], "ops": ops, "names": names})
            continue
        if part.count("=") != 1:
            raise PlotError(f"Dòng đồ thị cần dạng \"y = ...\" hoặc bất đẳng thức, chưa hiểu \"{part}\".")
        left, right = (p.strip() for p in part.split("="))
        if not re.fullmatch(r"[a-z]", left):
            raise PlotError(f"Vế trái của \"{part}\" phải là một chữ, ví dụ y.")
        tree, names = _compile(right)
        equations.append({"text": part, "out": left, "tree": tree, "inputs": sorted(names)})
    return equations, inequalities, ranges


def _inside(inequalities: list[dict[str, Any]], env: dict[str, np.ndarray]) -> np.ndarray:
    shape = np.broadcast(*env.values()).shape
    keep = np.ones(shape, dtype=bool)
    for ineq in inequalities:
        values = [_evaluate(t, env) for t in ineq["trees"]]
        for (a, b), op in zip(zip(values, values[1:]), ineq["ops"]):
            with np.errstate(invalid="ignore"):
                keep &= {"<=": a <= b + 1e-9, "≤": a <= b + 1e-9, "<": a < b, ">=": a >= b - 1e-9,
                         "≥": a >= b - 1e-9, ">": a > b}[op]
    return keep


def _round(values: np.ndarray) -> list[Any]:
    out = np.round(values.astype(float), 3)
    return [None if not np.isfinite(v) else float(v) for v in out.ravel()]


def _disc(inequalities: list[dict[str, Any]], a: str, b: str) -> float | None:
    """Radius when the only domain is a disc a² + b² ≤ R², so the grid can follow the circle."""
    if len(inequalities) != 1:
        return None
    m = re.fullmatch(rf"\s*{a}\s*\^\s*2\s*\+\s*{b}\s*\^\s*2\s*(<=|≤|<)\s*([\d.,]+)\s*", inequalities[0]["text"]) or \
        re.fullmatch(rf"\s*{b}\s*\^\s*2\s*\+\s*{a}\s*\^\s*2\s*(<=|≤|<)\s*([\d.,]+)\s*", inequalities[0]["text"])
    return math.sqrt(_number(m.group(2))) if m else None


def _surface_figure(equations, inequalities, ranges) -> dict[str, Any]:
    a, b = equations[0]["inputs"]
    out = equations[0]["out"]
    if any(eq["inputs"] != [a, b] or eq["out"] != out for eq in equations):
        raise PlotError("Các mặt trong cùng một dòng cần cùng dạng, ví dụ y = f(x, z).")
    radius = _disc(inequalities, a, b)
    n = 26
    if radius is not None:
        r, t = np.meshgrid(np.linspace(0, radius, n), np.linspace(0, 2 * math.pi, n + 1))
        ga, gb = r * np.cos(t), r * np.sin(t)
        mask = np.ones(ga.shape, dtype=bool)
    else:
        lo_a, hi_a = ranges.get(a, (-2.0, 2.0))
        lo_b, hi_b = ranges.get(b, (-2.0, 2.0))
        ga, gb = np.meshgrid(np.linspace(lo_a, hi_a, n), np.linspace(lo_b, hi_b, n))
        mask = _inside(inequalities, {a: ga, b: gb}) if inequalities else np.ones(ga.shape, dtype=bool)
    surfaces = []
    for index, eq in enumerate(equations):
        values = _evaluate(eq["tree"], {a: ga, b: gb})
        values = np.where(mask & np.isfinite(values), values, np.nan)
        if not np.isfinite(values).any():
            raise PlotError(f"Mặt \"{eq['text']}\" không có điểm nào trong miền đã cho.")
        surfaces.append({"label": pretty_math(eq["text"]), "color": COLORS[index % len(COLORS)],
                         "rows": ga.shape[0], "cols": ga.shape[1],
                         "a": _round(ga), "b": _round(gb), "v": _round(values)})
    return {"kind": "3d", "axes": [a, out, b], "surfaces": surfaces,
            "domain": pretty_math("; ".join(i["text"] for i in inequalities)) or None}


def _plane_figure(equations, inequalities, ranges) -> dict[str, Any]:
    letters = set().union(*(set(eq["inputs"]) for eq in equations), *(i["names"] for i in inequalities))
    outs = {eq["out"] for eq in equations}
    horizontal = sorted((letters - outs) or letters)
    if len(horizontal) > 1 and not equations:
        horizontal = sorted(letters)[:1]
    h = horizontal[0] if horizontal else "x"
    v = next(iter(outs), None) or next((n for n in sorted(letters) if n != h), "y")
    if len(letters | outs | {h, v}) > 2:
        raise PlotError("Đồ thị phẳng chỉ dùng hai chữ, ví dụ x và y.")
    lo, hi = ranges.get(h, (-3.0, 3.0))
    xs = np.linspace(lo, hi, 241)
    curves, low, high = [], [], []
    for index, eq in enumerate(equations):
        ys = _evaluate(eq["tree"], {h: xs})
        ys = np.where(np.isfinite(ys), ys, np.nan)
        if not np.isfinite(ys).any():
            raise PlotError(f"Đường \"{eq['text']}\" không có điểm nào trong khoảng đã cho.")
        curves.append({"label": pretty_math(eq["text"]), "color": COLORS[index % len(COLORS)], "y": _round(ys)})
        # A curve that shoots off near an asymptote (1/x) should not squash the rest of the picture.
        finite = ys[np.isfinite(ys)]
        a, b = np.percentile(finite, [3, 97]) if finite.size > 20 else (finite.min(), finite.max())
        low.append(min(a, b))
        high.append(max(a, b))
    regions = []
    if inequalities:
        if not equations and v not in ranges:
            # A region alone: look at a square window that is wider than the region itself.
            ranges[v] = ranges.get(v, (lo, hi))
        vlo, vhi = ranges.get(v, (min(low + [lo]), max(high + [hi])))
        cells = 200
        gx, gy = np.meshgrid(np.linspace(lo, hi, cells), np.linspace(vlo, vhi, cells))
        keep = _inside(inequalities, {h: gx, v: gy})
        if not keep.any():
            raise PlotError("Miền đã cho không có điểm nào trong khung vẽ.")
        dx, dy = (hi - lo) / (cells - 1), (vhi - vlo) / (cells - 1)
        runs = []
        for row in range(cells):
            col = 0
            while col < cells:
                if keep[row, col]:
                    start = col
                    while col < cells and keep[row, col]:
                        col += 1
                    runs.append([round(float(gx[row, start] - dx / 2), 3), round(float(gx[row, col - 1] + dx / 2), 3),
                                 round(float(gy[row, 0] - dy / 2), 3), round(float(gy[row, 0] + dy / 2), 3)])
                else:
                    col += 1
        # The rim of the region, drawn as a solid outline so the shape reads even through a pale fill.
        padded = np.pad(keep, 1)
        inner = padded[:-2, 1:-1] & padded[2:, 1:-1] & padded[1:-1, :-2] & padded[1:-1, 2:]
        rim = keep & ~inner
        edge = [[round(float(gx[r, c]), 3), round(float(gy[r, c]), 3)] for r, c in zip(*np.nonzero(rim))]
        regions.append({"label": pretty_math("; ".join(i["text"] for i in inequalities)),
                        "color": COLORS[len(curves) % len(COLORS)], "runs": runs, "edge": edge})
        low.append(vlo)
        high.append(vhi)
    ylo, yhi = (min(low), max(high)) if low else (-3.0, 3.0)
    if v in ranges:
        ylo, yhi = ranges[v]
    if yhi - ylo < 1e-6:
        ylo, yhi = ylo - 1, yhi + 1
    pad = (yhi - ylo) * 0.08
    return {"kind": "2d", "axes": [h, v], "x": _round(xs), "xRange": [lo, hi],
            "yRange": [round(float(ylo - pad), 3), round(float(yhi + pad), 3)], "curves": curves, "regions": regions,
            # A region with no curve is a shape (a disc, a triangle), so both axes keep one unit.
            "equal": bool(regions) and not curves}


def plot_figure(line: str) -> dict[str, Any]:
    """The figure for one `Đồ thị:` line, ready to put on a video cut."""
    text = line.split(":", 1)[1] if re.match(r"\s*(đồ thị|do thi|plot)\s*:", line, re.IGNORECASE) else line
    text = text.replace("$", "").strip().lower()
    if not text:
        raise PlotError("Dòng Đồ thị đang trống.")
    equations, inequalities, ranges = _parse(text)
    if not equations and not inequalities:
        raise PlotError("Dòng Đồ thị cần ít nhất một công thức.")
    if any(len(eq["inputs"]) > 2 for eq in equations):
        raise PlotError("Mỗi đường hoặc mặt chỉ dùng tối đa hai chữ ở vế phải.")
    if equations and all(len(eq["inputs"]) == 2 for eq in equations):
        return _surface_figure(equations, inequalities, ranges)
    if any(len(eq["inputs"]) == 2 for eq in equations):
        raise PlotError("Một dòng Đồ thị không trộn đường phẳng với mặt 3D; tách thành hai phần.")
    return _plane_figure(equations, inequalities, ranges)
