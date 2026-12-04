"""Model-free checks of the scenarios that come from production (data/production_scenarios.json).

A production failure enters the dataset only once a human has set its reference
(docs/PRODUCTION.md). These tests check each reference is consistent, and that the
guard lets through the requests that once failed.
"""

import json
from pathlib import Path
from typing import get_args

import pytest

from refund_agent.guards import is_explicit_refund_request
from refund_agent.schemas import Decision
from refund_agent.tools import TOOLS

SCENARIOS = json.loads((Path(__file__).resolve().parents[1] / "data" / "production_scenarios.json").read_text())
TOOL_NAMES = {t.name for t in TOOLS}


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s["metadata"]["scenario_id"] for s in SCENARIOS])
def test_reference_is_consistent(scenario):
    ref = scenario["outputs"]
    assert ref["decision"] in get_args(Decision)
    assert set(ref["expected_tools"].split("|")) <= TOOL_NAMES
    refunds = ref["decision"] == "refund_issued"
    assert (ref["refund_amount"] is not None) == refunds
    assert ("create_refund_ticket" in ref["expected_tools"]) == refunds


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s["metadata"]["scenario_id"] for s in SCENARIOS])
def test_the_guard_recognises_the_request(scenario):
    assert is_explicit_refund_request(scenario["inputs"]["input"])
