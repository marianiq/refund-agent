"""Model-free checks of the single-step scenarios (data/steps.json, eval.steps.toml)."""

import json
from pathlib import Path

import pytest
from eval_kit import END, START

from evaluation.config_trajectoire import TRANSITIONS
from refund_agent.tools import TOOLS
from scripts.build_steps import scenarios

SCENARIOS = json.loads((Path(__file__).resolve().parents[1] / "data" / "steps.json").read_text())
TOOL_NAMES = {t.name for t in TOOLS}
IDS = [s["metadata"]["scenario_id"] for s in SCENARIOS]


def test_the_file_is_what_the_real_tools_return():
    """A tool that changes its answer changes the prepared states: rebuild, do not edit by hand."""
    assert SCENARIOS == scenarios(), "run: uv run python -m scripts.build_steps"


def test_the_eight_decisions_are_there_once_each():
    assert len(SCENARIOS) == 8 and len(set(IDS)) == 8


@pytest.mark.parametrize("scenario", SCENARIOS, ids=IDS)
def test_the_prepared_state_and_the_expected_decision_follow_the_dag(scenario):
    messages, reference = scenario["inputs"]["messages"], scenario["outputs"]
    assert messages[0]["role"] == "user"
    called = [call["name"] for m in messages for call in m.get("tool_calls", [])]
    results = [m for m in messages if m["role"] == "tool"]
    assert len(called) == len(results) and set(called) <= TOOL_NAMES
    assert all(json.loads(m["content"]) for m in results)            # a tool result is JSON text
    path = [START, *called]
    assert all(b in TRANSITIONS[a] for a, b in zip(path, path[1:]))  # the state is reachable
    expected = reference["expected_tool"]
    assert (expected or END) in TRANSITIONS[path[-1]]          # and so is the expected decision
    assert "create_refund_ticket" not in called                      # no prepared state holds a ticket
