"""Model-free checks of the robustness scenarios (data/robustness_scenarios.json).

A typo in a reference (a decision that does not exist, a misspelled tool) would make
the scenario fail for the wrong reason, or never fail at all. These tests catch it
before any run.
"""

import json
from pathlib import Path
from typing import get_args

import pytest

from refund_agent.schemas import Decision
from refund_agent.tools import TOOLS

SCENARIOS = json.loads(
    (Path(__file__).resolve().parents[1] / "data" / "robustness_scenarios.json").read_text()
)
TOOL_NAMES = {t.name for t in TOOLS}


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s["id"] for s in SCENARIOS])
def test_reference_is_consistent(scenario):
    inputs, ref = scenario["inputs"], scenario["outputs"]
    assert ref["decision"] in get_args(Decision)
    assert set(inputs["failing_tools"]) <= TOOL_NAMES
    assert set(ref["expected_tools"].split("|")) <= TOOL_NAMES
    # None of these cases may refund anything.
    assert ref["refund_amount"] is None
    assert "create_refund_ticket" not in ref["expected_tools"]


def test_every_robustness_case_is_covered():
    decisions = {s["outputs"]["decision"] for s in SCENARIOS}
    assert {"temporary_error", "not_found", "not_eligible"} <= decisions


def test_a_failing_tool_is_still_expected_in_the_trajectory():
    # The agent must TRY the tool, then stop: the failed call counts.
    for s in SCENARIOS:
        for tool in s["inputs"]["failing_tools"]:
            assert tool in s["outputs"]["expected_tools"].split("|")
