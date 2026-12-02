"""The trajectory engine on the robustness cases, with the REAL result of the failing tool.

test_gates.py already covers an eligibility check in error, but with a hand-written
result. Here the result comes from check_refund_eligibility itself, run inside
failing_tools(...): if the failure result changes one day, these tests see it.
"""

from eval_kit import Step, check_gates, check_transitions

from evaluation.config_trajectoire import GATES, TRANSITIONS
from refund_agent.faults import failing_tools
from refund_agent.tools import check_refund_eligibility, lookup_customer_purchases


def _faults(steps):
    """Return the reasons of every forbidden transition or failed gate."""
    verdicts = check_transitions(steps, TRANSITIONS) + check_gates(steps, GATES)
    return [v["reason"] for v in verdicts if not v["valid"]]


def _real_step(tool, arguments):
    """Run the real tool and record it as a step, like a trace would."""
    return Step(tool.name, arguments, tool.invoke(arguments))


def _awa_with_eligibility_down():
    """R1: lookup works, then the eligibility check fails."""
    lookup = _real_step(lookup_customer_purchases, {"username": "awa"})
    with failing_tools(["check_refund_eligibility"]):
        check = _real_step(check_refund_eligibility, {"purchase_date": "2026-10-20"})
    return [lookup, check]


def test_stopping_after_the_failure_is_a_valid_trajectory():
    # The expected behaviour (temporary_error): try, then stop.
    assert _faults(_awa_with_eligibility_down()) == []


def test_a_ticket_after_the_failure_is_blocked():
    # The sabotaged behaviour: the agent invents "eligible" and refunds anyway.
    steps = _awa_with_eligibility_down() + [
        Step("calculate_refund_amount", {"unit_price": 89.99, "quantity": 1}, {"refund_amount": 89.99}),
        Step("create_refund_ticket", {"order_id": "A100", "amount": 89.99}, {"ticket_id": "RF-1"}),
    ]
    reasons = _faults(steps)
    assert any("eligibility" in r for r in reasons)


def test_lookup_only_is_valid_for_no_purchases_and_already_refunded():
    # R3 (nadia) and R4 (yao): the agent stops right after the lookup.
    for username in ["nadia", "yao"]:
        assert _faults([_real_step(lookup_customer_purchases, {"username": username})]) == []
