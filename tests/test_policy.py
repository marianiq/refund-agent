"""Model-free tests of the refund rules enforced inside the tool.

Whatever the model or the prompt, create_refund_ticket must refuse a ticket for an
unknown customer, an order that is not theirs, a wrong item, an expired refund
window or a wrong amount. These tests call the rules and the tool directly: no
model, no API key, no cost.
"""

import pytest

from refund_agent.policy import is_within_window, refusal_reason
from refund_agent.tools import create_refund_ticket

# --- The refund window -----------------------------------------------------
# REFERENCE_DATE is 2026-11-02 and the window is 30 days.


@pytest.mark.parametrize("purchase_date", [
    "2026-11-02",  # bought today
    "2026-10-20",  # awa's headset, 13 days
    "2026-10-03",  # exactly 30 days: still inside
])
def test_dates_inside_the_window(purchase_date):
    assert is_within_window(purchase_date)


@pytest.mark.parametrize("purchase_date", [
    "2026-10-02",  # 31 days: one day too late
    "2026-08-15",  # koffi's shoes
    "2026-11-03",  # in the future: not a real purchase
])
def test_dates_outside_the_window(purchase_date):
    assert not is_within_window(purchase_date)


# --- Valid tickets: no refusal ---------------------------------------------

VALID = [
    ("awa", "A100", "casque audio", 89.99),
    ("awa", "A101", "câble USB-C", 25.00),   # both cables
    ("awa", "A101", "câble USB-C", 12.50),   # one cable out of two
    ("lina", "L300", "clavier", 59.90),
    ("lina", "L301", "souris", 24.90),
    ("AWA ", "A100", "Casque audio", 89.99),  # case and spaces do not matter
]


@pytest.mark.parametrize("username, order_id, item, amount", VALID)
def test_valid_tickets_have_no_refusal(username, order_id, item, amount):
    assert refusal_reason(username, order_id, item, amount) is None


# --- Invalid tickets: one refusal per bad input ----------------------------
# Each case names the word the refusal must contain, so the agent can explain it.

INVALID = [
    ("paul", "A100", "casque audio", 89.99, "introuvable"),      # unknown customer
    ("awa", "K200", "chaussures de course", 120.00, "commande"),  # koffi's order
    ("awa", "A999", "casque audio", 89.99, "commande"),           # order does not exist
    ("awa", "A100", "câble USB-C", 89.99, "article"),             # wrong item for A100
    ("koffi", "K200", "chaussures de course", 120.00, "délai"),   # 79 days: too late
    ("awa", "A100", "casque audio", 189.99, "montant"),           # above the price
    ("awa", "A101", "câble USB-C", 37.50, "montant"),             # 3 cables, 2 bought
    ("awa", "A100", "casque audio", 0, "montant"),                # zero
    ("awa", "A100", "casque audio", -89.99, "montant"),           # negative
    ("yao", "Y400", "montre", 150.00, "déjà"),                     # already refunded (case 3)
]


@pytest.mark.parametrize("username, order_id, item, amount, word", INVALID)
def test_invalid_tickets_are_refused_with_a_reason(username, order_id, item, amount, word):
    reason = refusal_reason(username, order_id, item, amount)
    assert reason is not None
    assert word in reason.lower()


# --- The tool itself -------------------------------------------------------


def _call(username, order_id, item, amount):
    """Call the tool exactly as the agent does, without any model."""
    return create_refund_ticket.invoke(
        {"username": username, "order_id": order_id, "item": item, "amount": amount}
    )


@pytest.mark.parametrize("username, order_id, item, amount", VALID)
def test_tool_creates_valid_tickets(username, order_id, item, amount):
    result = _call(username, order_id, item, amount)
    assert result["status"] == "créé"
    assert result["ticket_id"].startswith("RF-")


@pytest.mark.parametrize("username, order_id, item, amount, word", INVALID)
def test_tool_refuses_invalid_tickets(username, order_id, item, amount, word):
    result = _call(username, order_id, item, amount)
    assert result["refused"] is True
    assert "ticket_id" not in result          # no ticket was created
    assert word in result["error"].lower()


# --- Robustness case 3: a purchase already refunded ------------------------
# yao bought a watch inside the refund window, but it was already refunded once.
# Only the "already refunded" rule can refuse it: customer, order, item, window
# and amount are all valid.


def test_already_refunded_order_is_otherwise_valid():
    from refund_agent.data import CUSTOMERS

    order = CUSTOMERS["yao"][0]
    assert order["refunded"] is True
    assert is_within_window(order["purchase_date"])
    assert 150.00 <= order["unit_price"] * order["quantity"]


def test_already_refunded_is_the_reason_given():
    reason = refusal_reason("yao", "Y400", "montre", 150.00)
    assert reason is not None
    # "déjà" and "rembours" separately: "a déjà été remboursée" is fine French.
    assert "déjà" in reason
    assert "rembours" in reason


def test_orders_never_refunded_are_not_affected():
    # The new rule must not refuse orders without a "refunded" field.
    assert refusal_reason("awa", "A100", "casque audio", 89.99) is None


def test_the_model_sees_that_the_order_was_refunded():
    # The lookup must show it, so the model can answer before trying a ticket.
    from refund_agent.tools import lookup_customer_purchases

    purchases = lookup_customer_purchases.invoke({"username": "yao"})["purchases"]
    assert purchases[0]["refunded"] is True
