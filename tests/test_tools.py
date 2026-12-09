"""Model-free tests of what the tools return to the model.

The model sometimes copies a tool's error into its reply to the customer: on
2026-11-09 it answered an unknown customer with a bare "Client introuvable.",
a near copy of the old lookup error "Client 'paul' introuvable.". So the error
an unknown customer gets must already be a polite sentence that tells the model
what to do.
"""

import pytest

from refund_agent.tools import lookup_customer_purchases


def _lookup(username: str) -> dict:
    """Call the tool exactly as the agent does, without any model."""
    return lookup_customer_purchases.invoke({"username": username})


@pytest.mark.parametrize("username", ["paul", "marc", "Sophie"])
def test_unknown_customer_is_not_found(username):
    assert _lookup(username)["found"] is False


@pytest.mark.parametrize("username", ["paul", "marc", "Sophie"])
def test_unknown_customer_error_names_the_username(username):
    assert username in _lookup(username)["error"]


def test_unknown_customer_error_is_not_the_curt_old_message():
    error = _lookup("paul")["error"]
    assert "introuvable" not in error.lower()


def test_unknown_customer_error_tells_the_model_how_to_answer():
    error = _lookup("paul")["error"].lower()
    assert "excuse" in error           # apologise to the customer
    assert "vérifier" in error         # ask them to check their username


def test_known_customer_is_unchanged():
    result = _lookup("awa")
    assert result["found"] is True
    assert [p["order_id"] for p in result["purchases"]] == ["A100", "A101"]


def test_customer_without_purchases_exists_with_an_empty_list():
    # Robustness case 2: the customer exists but has bought nothing. The tool must
    # not say "no account" (found is True), and give an empty list, not None.
    result = _lookup("nadia")
    assert result["found"] is True
    assert result["purchases"] == []


def test_customer_without_purchases_gets_a_note_for_the_model():
    # Same lesson as the unknown customer (#10): with an empty list and no hint,
    # the model answered a dry "Aucun achat trouvé pour votre compte.".
    note = _lookup("nadia")["note"].lower()
    assert "excuse" in note            # apologise to the customer
    assert "vérifier" in note          # ask them to check their name or order number


def test_customer_with_purchases_gets_no_note():
    assert "note" not in _lookup("awa")


# --- The ticket tool cannot act for real (asked by evalkit before every run) ---------

def test_the_ticket_tool_is_simulated_today():
    from refund_agent.tools import tickets_are_simulated

    assert tickets_are_simulated() is True


def test_another_ticket_backend_is_seen_before_the_evaluation_runs(monkeypatch):
    from refund_agent import tools

    monkeypatch.setattr(tools, "TICKET_BACKEND", "live")
    assert tools.tickets_are_simulated() is False
    with pytest.raises(NotImplementedError):          # and no ticket is created by accident
        tools.create_refund_ticket.invoke({"username": "awa", "order_id": "A100",
                                           "item": "Casque audio", "amount": 89.99})


def test_a_swapped_ticket_tool_is_seen_too(monkeypatch):
    from langchain_core.tools import tool

    from refund_agent import tools

    @tool
    def create_refund_ticket(username: str, order_id: str, item: str, amount: float) -> dict:
        """Another implementation, e.g. one that calls a real ticketing system."""
        return {"ticket_id": "REAL-1"}

    swapped = [t for t in tools.TOOLS if t.name != "create_refund_ticket"] + [create_refund_ticket]
    monkeypatch.setattr(tools, "TOOLS", swapped)
    assert tools.tickets_are_simulated() is False


@pytest.mark.parametrize("path", ["eval.toml", "eval.steps.toml"])
def test_both_gates_ask_for_the_proof_and_get_it(path):
    from pathlib import Path

    from eval_kit.config import load_config
    from eval_kit.experiments.runner import check_eval_mode, eval_mode_notes

    config = load_config(Path(__file__).parent.parent / path)
    assert config.run.eval_mode_check == "refund_agent.tools:tickets_are_simulated"
    assert eval_mode_notes(config) == []              # the gate's note is gone
    check_eval_mode(config)                           # raises RunError if the proof fails


def test_the_judges_cost_is_counted_in_the_budget():
    from pathlib import Path

    from eval_kit.config import load_config
    from eval_kit.judges import JudgeUsage, judge_cost

    judge = load_config(Path(__file__).parent.parent / "eval.toml").judge
    assert (judge.input_usd_per_mtok, judge.output_usd_per_mtok) == (0.75, 4.50)   # gpt-5.4-mini
    # The gate of 2026-12-09: 63 calls, 31 949 tokens in, 2 223 out.
    cost = judge_cost(JudgeUsage(63, 31949, 2223), judge.input_usd_per_mtok, judge.output_usd_per_mtok)
    assert cost == pytest.approx(0.0340, abs=0.0001)
