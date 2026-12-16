"""Show formulas typed as plain text (x^2 + z^2 <= 4, căn(x), \\le) the way a textbook prints them.

Students paste scripts with the formulas they can type. The video draws text, not LaTeX, so
on-screen text is turned into Unicode math: x² + z² ≤ 4, √(x). Narration is left alone.
"""
from __future__ import annotations

import re
from typing import Any

SUPER = dict(zip("0123456789+-=()nixyzkmabcdefghjloprstuvw",
                 "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱˣʸᶻᵏᵐᵃᵇᶜᵈᵉᶠᵍʰʲˡᵒᵖʳˢᵗᵘᵛʷ", strict=True))
SUB = dict(zip("0123456789+-=()aeoxijnkmpst", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓᵢⱼₙₖₘₚₛₜ"))

WORDS = [
    (r"\\Leftrightarrow|<=>|\\iff\b", "⇔"), (r"\\Rightarrow|=>|\\implies\b", "⇒"),
    (r"\\leqslant|\\leq|\\le\b|<=", "≤"), (r"\\geqslant|\\geq|\\ge\b|>=", "≥"),
    (r"\\neq|\\ne\b|!=", "≠"), (r"\\approx|~=", "≈"), (r"\\to\b|\\rightarrow|->", "→"),
    (r"\\pm|\+-", "±"), (r"\\times", "×"), (r"\\cdot", "·"), (r"\\infty", "∞"),
    (r"\\iiint", "∭"), (r"\\iint", "∬"), (r"\\int", "∫"), (r"\\sum", "Σ"), (r"\\prod", "∏"),
    (r"\\partial", "∂"), (r"\\in\b", "∈"), (r"\\forall", "∀"), (r"\\exists", "∃"),
    (r"\\left|\\right|\\,|\\;|\\!", ""),
]
GREEK = {"alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "theta": "θ",
         "lambda": "λ", "mu": "μ", "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ", "phi": "φ",
         "varphi": "φ", "omega": "ω", "Omega": "Ω", "Delta": "Δ", "Sigma": "Σ", "Phi": "Φ"}


def _script(text: str, marker: str, table: dict[str, str]) -> str:
    def swap(match: re.Match[str]) -> str:
        body = match.group(1) or match.group(2) or match.group(3)
        if all(ch in table for ch in body):
            return "".join(table[ch] for ch in body)
        return match.group(0)
    pattern = re.escape(marker) + r"(?:\{([^{}]+)\}|\(([^()]+)\)|(-?[0-9]+|[A-Za-z]))"
    return re.sub(pattern, swap, text)


def pretty_math(text: str) -> str:
    if not text or not re.search(r"[\\^_<>=!~*$]|căn\s*\(|sqrt", text):
        return text
    out = text.replace("$", "")
    out = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", lambda m: "/".join(
        part if re.fullmatch(r"[\w.]+", part) else "(" + part + ")" for part in m.groups()), out)
    out = re.sub(r"\\sqrt\{([^{}]+)\}", r"√(\1)", out)
    out = re.sub(r"(?i)\b(căn|sqrt)\s*\(", "√(", out)
    out = re.sub(r"\\begin\{cases\}(.*?)\\end\{cases\}", lambda m: "{ " + "; ".join(
        part.strip() for part in m.group(1).split("\\\\") if part.strip()) + " }", out, flags=re.S)
    for pattern, symbol in WORDS:
        out = re.sub(pattern, symbol, out)
    out = re.sub(r"\\(" + "|".join(sorted(GREEK, key=len, reverse=True)) + r")\b", lambda m: GREEK[m.group(1)], out)
    out = _script(out, "^", SUPER)
    out = _script(out, "_", SUB)
    out = re.sub(r"([∫∬∭Σ∏])_(?:\{([^{}]+)\}|(\S))", lambda m: m.group(1) + (m.group(2) or m.group(3)), out)
    out = re.sub(r"(?<=[\w)²³])\s*\*\s*(?=[\w(√])", "·", out)
    out = re.sub(r"√\(([A-Za-z0-9])\)", r"√\1", out)
    return re.sub(r"[ \t]{2,}", " ", out).strip()


SCREEN_KEYS = ("title", "subtitle", "text", "caption", "kicker", "stamp")
SCREEN_LISTS = ("items", "flowSteps")


def pretty_cut(cut: dict[str, Any]) -> dict[str, Any]:
    for key in SCREEN_KEYS:
        if isinstance(cut.get(key), str):
            cut[key] = pretty_math(cut[key])
    for key in SCREEN_LISTS:
        if isinstance(cut.get(key), list):
            cut[key] = [pretty_math(item) if isinstance(item, str) else item for item in cut[key]]
    return cut
