"""Les 4 outils de l'agent : recherche client, date, calcul, ticket simulé."""

from datetime import date
from itertools import count

from langchain_core.tools import tool

from refund_agent.data import CUSTOMERS, REFERENCE_DATE, REFUND_WINDOW_DAYS
from refund_agent.faults import is_failing
from refund_agent.policy import is_within_window, refusal_reason

_ticket_numbers = count(1)

# Where create_refund_ticket writes. "simulated" is the only backend today: ticket ids
# made in memory, no call to a payment or ticketing system. The day a real backend
# exists it is chosen here, and it must stay off when EVAL_MODE=1 (set by evalkit before
# every run): tickets_are_simulated() is what the evaluation asks before paying anything.
TICKET_BACKEND = "simulated"


def tickets_are_simulated() -> bool:
    """True when the agent's ticket tool cannot act for real.

    Read by evalkit ([run] eval_mode_check in eval.toml and eval.steps.toml): if this
    does not return True, the evaluation stops before a single call.
    """
    ticket = {tool.name: tool for tool in TOOLS}["create_refund_ticket"]
    return TICKET_BACKEND == "simulated" and ticket is create_refund_ticket


@tool
def lookup_customer_purchases(username: str) -> dict:
    """Retrouve les achats d'un client à partir de son nom d'utilisateur.

    À appeler en premier dès que le nom d'utilisateur est connu.

    Args:
        username: nom d'utilisateur du client, en minuscules (ex. "awa")
    """
    purchases = CUSTOMERS.get(username.strip().lower())
    if purchases is None:
        return {"found": False, "error": f"Aucun compte au nom de {username}. Excuse-toi et demande au client de vérifier son nom d'utilisateur"}
    if not purchases:
        # The customer exists but has bought nothing. Without a hint, the model
        # answered a dry "Aucun achat trouvé pour votre compte." (same lesson as #10).
        return {"found": True, "username": username.lower(), "purchases": [],
                "note": "Ce client n'a aucun achat. Excuse-toi et demande-lui de vérifier "
                        "son nom d'utilisateur ou son numéro de commande."}
    return {"found": True, "username": username.lower(), "purchases": purchases}


@tool
def check_refund_eligibility(purchase_date: str) -> dict:
    """Vérifie si un achat est encore dans le délai de remboursement.

    Args:
        purchase_date: date d'achat au format AAAA-MM-JJ
    """
    if is_failing("check_refund_eligibility"):
        return {"unavailable": True, "error": "Service de vérification indisponible. Ne devine pas l'éligibilité : "
         "excuse-toi et propose au client de réessayer plus tard."}
    days = (REFERENCE_DATE - date.fromisoformat(purchase_date)).days
    return {
        "days_since_purchase": days,
        "refund_window_days": REFUND_WINDOW_DAYS,
        "eligible": is_within_window(purchase_date),
    }


@tool
def calculate_refund_amount(unit_price: float, quantity: int) -> dict:
    """Calcule le montant à rembourser pour une ligne de commande.

    Args:
        unit_price: prix unitaire de l'article, en euros
        quantity: nombre d'articles à rembourser
    """
    return {"refund_amount": round(unit_price * quantity, 2)}


@tool
def create_refund_ticket(username: str, order_id: str, item: str, amount: float) -> dict:
    """Crée un ticket de remboursement (simulé). Action IRRÉVERSIBLE.

    À appeler seulement si le client DEMANDE un remboursement, que l'achat est
    éligible et que le montant a été calculé. Jamais pour une simple question.

    Args:
        username: nom d'utilisateur du client
        order_id: identifiant de la commande (ex. "A100")
        item: nom de l'article remboursé
        amount: montant calculé par calculate_refund_amount
    """
    # Business rules checked in code, whatever the model decided (see policy.py).
    reason = refusal_reason(username, order_id, item, amount)
    if reason is not None:
        return {"refused": True, "error": f"Ticket refusé : {reason}."}
    if TICKET_BACKEND != "simulated":    # no real backend is written: never pretend there is one
        raise NotImplementedError(f"ticket backend {TICKET_BACKEND!r} does not exist")
    ticket_id = f"RF-{next(_ticket_numbers):04d}"
    return {"ticket_id": ticket_id, "username": username, "order_id": order_id,
            "item": item, "amount": amount, "status": "créé"}


TOOLS = [lookup_customer_purchases, check_refund_eligibility,
         calculate_refund_amount, create_refund_ticket]
