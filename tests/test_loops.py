"""Model-free tests of pas_de_boucle on refund trajectories (eval-kit step 7)."""

from dataclasses import asdict

from eval_kit import Step

from evaluation.ls_evals import pas_de_boucle

LOOKUP = Step("lookup_customer_purchases", {"username": "lina"}, {"found": True})
CHECK = Step("check_refund_eligibility", {"purchase_date": "2026-10-28"}, {"eligible": True})


def score(*steps):
    return pas_de_boucle({"steps": [asdict(s) for s in steps]})


def test_lina_checks_the_same_date_twice_for_two_items():
    assert score(LOOKUP, CHECK, CHECK)["score"] == 1


def test_three_identical_lookups_are_a_loop():
    result = score(LOOKUP, LOOKUP, LOOKUP, CHECK)
    assert result["score"] == 0 and "3 times" in result["comment"]


def test_thirteen_steps_are_too_many():
    steps = [Step("check_refund_eligibility", {"purchase_date": f"2026-10-{d:02d}"}, {}) for d in range(1, 14)]
    assert score(*steps)["score"] == 0
