"""Golden replay scenarios must not embed machine-specific media paths."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "tests" / "eval" / "golden_scenarios"
WINDOWS_ABSOLUTE = re.compile(r"^[A-Za-z]:[\\/]")
POSIX_HOME = re.compile(r"^/(?:Users|home|mnt)/")


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for nested in value.values():
            yield from _strings(nested)
    elif isinstance(value, list):
        for nested in value:
            yield from _strings(nested)


def test_golden_scenarios_do_not_embed_machine_specific_paths():
    scenario_files = sorted(SCENARIOS.glob("*.json"))
    assert scenario_files, "at least one replay scenario is required"

    for path in scenario_files:
        scenario = json.loads(path.read_text(encoding="utf-8"))
        for value in _strings(scenario.get("inputs", {})):
            assert not WINDOWS_ABSOLUTE.match(value), (
                f"{path.name} contains a Windows absolute path: {value}"
            )
            assert not POSIX_HOME.match(value), (
                f"{path.name} contains a machine-specific POSIX path: {value}"
            )


def test_talking_head_scenario_declares_fixture_readiness_explicitly():
    scenario_path = SCENARIOS / "talking_head_basic.json"
    scenario = json.loads(scenario_path.read_text(encoding="utf-8"))

    assert scenario["inputs"]["footage_fixture"] == "synthetic/talking_head_basic_15s_portrait"
    assert scenario["inputs"]["fixture_status"] == "not_provisioned"
    assert scenario["inputs"]["end_to_end_replay_ready"] is False
    assert "no private footage is stored" in scenario["description"]
