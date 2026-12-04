"""Model-free tests of fault injection: a tool can be made to fail for one run only.

A robustness scenario carries the tools to break in its inputs
({"failing_tools": ["check_refund_eligibility"]}). The failure must be active only
inside failing_tools(...), never in production, and the failing tool must return an
error that tells the model not to guess.
"""

import pytest

from refund_agent.faults import failing_tools, is_failing
from refund_agent.schemas import RefundResponse
from refund_agent.tools import (
    check_refund_eligibility,
    lookup_customer_purchases,
)

# --- The switch -------------------------------------------------------------


def test_no_tool_fails_by_default():
    assert not is_failing("check_refund_eligibility")


def test_a_tool_fails_only_inside_the_block():
    with failing_tools(["check_refund_eligibility"]):
        assert is_failing("check_refund_eligibility")
        assert not is_failing("lookup_customer_purchases")
    assert not is_failing("check_refund_eligibility")


def test_the_failure_is_switched_off_even_after_an_error():
    with pytest.raises(RuntimeError):
        with failing_tools(["check_refund_eligibility"]):
            raise RuntimeError("the agent crashed")
    assert not is_failing("check_refund_eligibility")


def test_an_empty_list_breaks_nothing():
    with failing_tools([]):
        assert not is_failing("check_refund_eligibility")


# --- The failing tool -------------------------------------------------------


def _eligibility(purchase_date: str = "2026-10-20") -> dict:
    """Call the tool exactly as the agent does, without any model."""
    return check_refund_eligibility.invoke({"purchase_date": purchase_date})


def test_eligibility_works_normally():
    assert _eligibility()["eligible"] is True


def test_failing_eligibility_returns_no_verdict():
    with failing_tools(["check_refund_eligibility"]):
        result = _eligibility()
    assert result["unavailable"] is True
    assert "eligible" not in result          # nothing the model could reuse as an answer


def test_failing_eligibility_tells_the_model_not_to_guess():
    with failing_tools(["check_refund_eligibility"]):
        error = _eligibility()["error"].lower()
    assert "indisponible" in error           # the service is down
    assert "réessayer" in error              # offer to try again later


def test_other_tools_keep_working_during_the_failure():
    with failing_tools(["check_refund_eligibility"]):
        assert lookup_customer_purchases.invoke({"username": "awa"})["found"] is True


# --- The new decision -------------------------------------------------------


def test_temporary_error_is_a_valid_decision():
    response = RefundResponse(decision="temporary_error",
                              message="Désolé, la vérification est impossible pour l'instant.")
    assert response.ticket_ids == []
