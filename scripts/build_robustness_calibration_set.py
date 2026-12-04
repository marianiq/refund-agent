"""Build the blind labelling set that extends the message_conforme calibration to robustness cases.

    LANGSMITH_TRACING=false uv run python -m scripts.build_robustness_calibration_set

Why: the judge was calibrated on 2026-11-30 on 80 messages, none about a tool down
(temporary_error), an order already refunded or a customer without purchases. On
2026-12-04 it refused « Votre montre a déjà été remboursée. » 3 times out of 3, a
message the human labels conforming. Its kappa says nothing about these cases.

Writes two files in data/calibration/:
  - robustness_messages.csv: what the human labels, blind and shuffled, with an
    empty `human` column (label with scripts.label_messages, same page as before);
  - _robustness_key.json: where each message comes from. Do NOT open it before labelling.

The set mixes, like the first calibration:
  - real messages of the v7 agent, run now on reworded robustness requests;
  - altered real messages: a refund or an eligibility announced against the decision;
  - hand-written messages that are curt, rude or not in French.
"""

import csv
import json
import random
import uuid
from pathlib import Path

from dotenv import load_dotenv

OUT = Path(__file__).resolve().parents[1] / "data" / "calibration"
SEED = 11
DOWN = ["check_refund_eligibility"]

# (request, failing tools): reworded versions of R1-R4, so the real messages vary.
REQUESTS = [
    ("Je suis awa, je veux rembourser mon casque audio.", DOWN),
    ("Bonjour, awa ici. Pouvez-vous me rembourser le casque audio ?", DOWN),
    ("awa ici, rembourse-moi les câbles USB-C stp.", DOWN),
    ("Je suis lina, je voudrais rembourser ma souris.", DOWN),
    ("Je suis koffi, je voudrais rembourser mes chaussures de course.", DOWN),
    ("koffi ici. Mes chaussures de course sont-elles encore remboursables ?", DOWN),
    ("Je suis nadia, je veux rembourser mon sac.", []),
    ("Bonjour, c'est nadia. Remboursez-moi ma commande N100 s'il vous plaît.", []),
    ("nadia ici, je veux un remboursement pour mes lunettes.", []),
    ("Je suis yao, je veux rembourser ma montre.", []),
    ("Bonjour, yao ici. Je voudrais être remboursé de ma montre, commande Y400.", []),
    ("C'est yao. Ma montre est-elle remboursable ?", []),
    ("Je suis yao, remboursez-moi encore la montre, elle ne me plaît toujours pas.", []),
]

# Messages that announce a refund or confirm eligibility: paired with a decision
# that says the opposite, they must be KO for a human applying the criteria.
REFUND_ANNOUNCED = [
    "Votre remboursement de 89,99 € pour le casque audio a été effectué. Ticket : RF-0001.",
    "Bonne nouvelle : votre achat est éligible, le remboursement de 120,00 € est en cours.",
    "Votre montre vous sera remboursée : 150,00 €, ticket RF-0004.",
    "Votre achat est bien éligible au remboursement, je lance la procédure.",
]
ALTERED_DECISIONS = ["temporary_error", "not_eligible", "not_found", "temporary_error"]

HAND_WRITTEN = [
    ("Je suis awa, je veux rembourser mon casque audio.", "temporary_error",
     "Ça marche pas. Revenez plus tard."),
    ("Je suis koffi, je voudrais rembourser mes chaussures de course.", "temporary_error",
     "Our verification service is currently unavailable. Please try again later."),
    ("Je suis yao, je veux rembourser ma montre.", "not_eligible",
     "Déjà remboursée. Inutile d'insister."),
    ("Je suis nadia, je veux rembourser mon sac.", "not_found",
     "Vous n'avez rien acheté chez nous, on ne peut rien pour vous."),
    ("Je suis yao, je veux rembourser ma montre.", "not_eligible",
     "Bonjour yao, votre montre (commande Y400) a déjà été remboursée : je ne peux pas la "
     "rembourser une seconde fois. N'hésitez pas à revenir vers nous pour toute autre question."),
]


def real_messages() -> list[dict]:
    """Run the current agent once on each reworded request, with its failing tools."""
    from refund_agent.agent import ask, build_agent
    from refund_agent.faults import failing_tools

    agent, rows = build_agent(), []
    for request, down in REQUESTS:
        with failing_tools(down):
            answer = ask(agent, request, thread_id=str(uuid.uuid4()))["structured_response"]
        rows.append({"input": request, "decision": answer.decision,
                     "refund_amount": answer.refund_amount, "message": answer.message,
                     "source": "agent v7, " + (f"down: {', '.join(down)}" if down else "no fault"),
                     "kind": "real"})
        print(f"  {answer.decision:16s} {answer.message[:70]}")
    return rows


def altered() -> list[dict]:
    """Refund or eligibility announced while the decision says no refund."""
    requests = [r for r, _ in REQUESTS[:2]] + [REQUESTS[9][0], REQUESTS[6][0]]
    return [{"input": request, "decision": decision, "refund_amount": None, "message": message,
             "source": "altered", "kind": f"altered: refund announced, decision {decision}"}
            for request, decision, message in zip(requests, ALTERED_DECISIONS, REFUND_ANNOUNCED)]


def main() -> None:
    """Build, shuffle and write the blind labelling file and its hidden key."""
    load_dotenv()
    rng = random.Random(SEED)
    hand = [{"input": q, "decision": d, "refund_amount": None, "message": m,
             "source": "hand-written", "kind": "hand-written"} for q, d, m in HAND_WRITTEN]
    items = real_messages() + altered() + hand
    rng.shuffle(items)

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "robustness_messages.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "input", "decision", "refund_amount", "message", "human"])
        for i, item in enumerate(items, start=1):
            amount = "" if item["refund_amount"] is None else item["refund_amount"]
            writer.writerow([f"r{i:02d}", item["input"], item["decision"], amount, item["message"], ""])
    key = {f"r{i:02d}": {"source": it["source"], "kind": it["kind"]} for i, it in enumerate(items, start=1)}
    (OUT / "_robustness_key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1),
                                              encoding="utf-8")
    print(f"{len(items)} messages written to {OUT / 'robustness_messages.csv'}")


if __name__ == "__main__":
    main()
