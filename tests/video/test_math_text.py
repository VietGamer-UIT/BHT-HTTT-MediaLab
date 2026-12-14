import pytest

from tools.video.bht_math_text import pretty_cut, pretty_math


@pytest.mark.parametrize("typed, shown", [
    ("Hình trụ: x^2 + z^2 <= 4", "Hình trụ: x² + z² ≤ 4"),
    ("Mặt dưới: y = căn(x^2 + z^2) - 1", "Mặt dưới: y = √(x² + z²) - 1"),
    (r"$\Omega: \begin{cases} x^2 + z^2 \leq 4 \\ y \leq 3 \end{cases}$", "Ω: { x² + z² ≤ 4; y ≤ 3 }"),
    ("a_n = 1/n^2 -> 0 khi n -> \\infty", "aₙ = 1/n² → 0 khi n → ∞"),
    (r"\frac{1}{2} \cdot \pi r^2", "1/2 · π r²"),
    ("2 * 10^6 bit/s", "2·10⁶ bit/s"),
    ("x_1 + x_2 >= 0, x != y", "x₁ + x₂ ≥ 0, x ≠ y"),
    ("e^{-x}", "e⁻ˣ"),
    ("Deadlock là gì?", "Deadlock là gì?"),
    ("Trang 3 -> khung 2", "Trang 3 → khung 2"),
    (r"V = \iiint_\Omega dV", "V = ∭Ω dV"),
])
def test_formulas_typed_as_plain_text_show_like_a_textbook(typed, shown):
    assert pretty_math(typed) == shown


def test_only_text_on_screen_changes():
    cut = {"type": "bht_scene", "title": "x^2", "items": ["y <= 3", 4], "source": "a_b.png"}
    assert pretty_cut(cut) == {"type": "bht_scene", "title": "x²", "items": ["y ≤ 3", 4], "source": "a_b.png"}
