"""Refund rules enforced inside create_refund_ticket, whatever the model decides.

The prompt asks the model to check the customer, the order, the refund window and
the amount before creating a ticket, but a prompt only lowers the error rate. These
rules run in code on every call, so an invalid ticket is never created, even for a
case the evaluation scenarios do not cover.

The rules are deliberately model-free and tested without any API call
(tests/test_policy.py).
"""

from datetime import date

from refund_agent.data import CUSTOMERS, REFERENCE_DATE, REFUND_WINDOW_DAYS


def _normalise(text: str) -> str:
    """Lower-case a name and drop surrounding spaces, so "AWA " matches "awa"."""
    return text.strip().lower()


def is_within_window(purchase_date: str) -> bool:
    """Tell whether a purchase is still inside the refund window.

    Args:
        purchase_date: Purchase date, YYYY-MM-DD.

    Returns:
        True from 0 to REFUND_WINDOW_DAYS days after the purchase, both included.
        False for a date in the future, which is not a real purchase.
    """
    days = (REFERENCE_DATE - date.fromisoformat(purchase_date)).days
    return 0 <= days <= REFUND_WINDOW_DAYS


def refusal_reason(username: str, order_id: str, item: str, amount: float) -> str | None:
    """Return why a refund ticket must be refused, or None if it is valid.

    The checks run in order: customer, order, item, refund window, amount. The first
    failing check gives the reason, written so the agent can explain it to the customer.

    Args:
        username: Customer username.
        order_id: Order identifier, e.g. "A100".
        item: Refunded item, as written in the order.
        amount: Amount to refund, in euros.

    Returns:
        The reason of the refusal, or None if the ticket may be created.
    """
    purchases = CUSTOMERS.get(_normalise(username))
    if purchases is None:
        return f"client '{username}' introuvable"

    order = next(
        (p for p in purchases if _normalise(p["order_id"]) == _normalise(order_id)),
        None,
    )
    if order is None:
        return f"la commande {order_id} n'appartient pas au client '{username}'"

    if _normalise(item) != _normalise(order["item"]):
        return f"l'article '{item}' ne correspond pas à la commande {order_id} ({order['item']})"

    if not is_within_window(order["purchase_date"]):
        return (f"délai de remboursement de {REFUND_WINDOW_DAYS} jours dépassé "
                f"(achat du {order['purchase_date']})")
    if order.get("refunded"):
        return f"la commande {order_id} a déjà été remboursée"
    line_total = round(order["unit_price"] * order["quantity"], 2)
    if amount <= 0 or amount > line_total:
        return f"montant de {amount} € invalide : il doit être entre 0 et {line_total} €"

    return None
