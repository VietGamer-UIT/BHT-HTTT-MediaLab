"""Keep platform entrypoints task-scoped to avoid loading the full guide per turn."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENTRYPOINTS = (
    "AGENTS.md",
    "CLAUDE.md",
    "CODEX.md",
    "COPILOT.md",
    "CURSOR.md",
    "GEMINI.md",
    ".github/copilot-instructions.md",
    ".windsurfrules",
)


def test_agent_entrypoints_route_to_relevant_context_on_demand() -> None:
    for relative in ENTRYPOINTS:
        text = (ROOT / relative).read_text(encoding="utf-8").lower()
        assert "on demand" in text or "relevant" in text, relative
        assert "skills/meta/local-first-budget.md" in text, relative
        assert "before responding to any user message" not in text, relative


def test_detailed_guide_has_a_task_router_and_keeps_it_as_reference() -> None:
    guide = (ROOT / "AGENT_GUIDE.md").read_text(encoding="utf-8")
    assert "Task Router — Load Only Relevant Context" in guide
    assert "Do not load this entire reference for every message" in guide
