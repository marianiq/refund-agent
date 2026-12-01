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
