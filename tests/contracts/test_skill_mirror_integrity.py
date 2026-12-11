"""Shared .agents and Claude technology-skill mirrors must not drift."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AGENTS_SKILLS = ROOT / ".agents" / "skills"
CLAUDE_SKILLS = ROOT / ".claude" / "skills"


def test_shared_skill_mirrors_are_byte_identical() -> None:
    agents = {
        path.parent.name: path
        for path in AGENTS_SKILLS.glob("*/SKILL.md")
    }
    claude = {
        path.parent.name: path
        for path in CLAUDE_SKILLS.glob("*/SKILL.md")
    }
    shared = sorted(set(agents) & set(claude))
    assert shared, "no shared .agents/.claude skills found"

    drift = [
        name for name in shared
        if agents[name].read_bytes() != claude[name].read_bytes()
    ]
    assert not drift, (
        "Update .agents/skills/<name>/SKILL.md and mirror the canonical file "
        "to .claude/skills/<name>/SKILL.md. Drift: " + ", ".join(drift)
    )
