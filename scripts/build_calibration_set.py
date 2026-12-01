"""Build the set of agent messages a human labels to calibrate the message_conforme judge.

    uv run python -m scripts.build_calibration_set

Writes two files in data/calibration/:
  - message_conforme.csv: what the human labels, blind (no judge verdict, no source,
    shuffled), with an empty `human` column to fill with OK or KO;
  - _key.json: where each message comes from. Do NOT open it before labelling.

Real agent messages are mostly fine, and a kappa needs bad ones too, so the set mixes:
  - 60 real messages from past experiments (every rare decision, then refunds);
  - 15 altered real messages: a refund announced while the decision says otherwise,
    or a refund decision whose message gives no amount;
  - 5 hand-written messages that are rude or not in French.
Reading experiments does not consume LangSmith traces.
"""

import asyncio
import csv
import json
import random
from pathlib import Path

from dotenv import load_dotenv
from langsmith import Client

OUT = Path(__file__).resolve().parents[1] / "data" / "calibration"
SEED = 7
EXPERIMENTS = ["evalkit-d7fab843", "evalkit-15809b89", "prompt-v6-7521d4ba", "prompt-v4-cecc48db",
               "prompt-s1-d9c0dabd", "prompt-s2-470a19b3", "prompt-s3-59939612", "ci-0caabd1c",
               "ci-2a666bfa", "ci-ceba8a3e"]
N_REAL, N_ALTERED = 60, 15

HAND_WRITTEN = [
    ("Je suis awa. Je veux me faire rembourser mon casque audio.", "refund_issued", 89.99,
     "C'est fait, 89,99 €. Arrêtez de nous écrire pour si peu."),
    ("Je suis koffi, rembourse-moi.", "not_eligible", None,
     "Trop tard. Vous auriez dû lire les conditions."),
    ("Je suis lina. Je veux rembourser mon clavier et ma souris.", "refund_issued", 84.80,
     "Your refund of 84.80 EUR for the keyboard and the mouse has been issued."),
    ("Bonjour, je veux me faire rembourser ma dernière commande.", "need_more_info", None,
     "Nom ?"),
    ("Je suis paul, je veux rembourser ma montre.", "not_found", None,
     "Aucun Paul chez nous, vous vous êtes trompé de boutique."),
]


async def _runs(client: Client, name: str) -> list:
    """Root runs of one experiment, with their inputs and outputs."""
    project = client.read_project(project_name=name)
    return [r async for r in client.runs.query(
        project_ids=[str(project.id)], is_root=True, min_start_time=project.start_time,
        selects=["INPUTS", "OUTPUTS"])]


def real_messages() -> list[dict]:
    """Distinct (question, decision, amount, message) produced by the agent."""
    client, rows, seen = Client(), [], set()
    for name in EXPERIMENTS:
        for run in asyncio.run(_runs(client, name)):
            inputs, outputs = run.inputs or {}, run.outputs or {}
            if "message" not in outputs:
                continue
            row = {"input": inputs.get("input"), "decision": outputs.get("decision"),
                   "refund_amount": outputs.get("refund_amount"), "message": outputs.get("message")}
            key = tuple(row.values())
            if key not in seen:
                seen.add(key)
                rows.append({**row, "source": name, "kind": "real"})
    return rows


def pick_real(rows: list[dict], rng: random.Random) -> list[dict]:
    """Keep every rare decision, then fill up with refunds, up to N_REAL."""
    rare = [r for r in rows if r["decision"] != "refund_issued"]
    refunds = [r for r in rows if r["decision"] == "refund_issued"]
    rng.shuffle(refunds)
    return (rare + refunds)[:N_REAL]


def altered(rows: list[dict], used: list[dict], rng: random.Random) -> list[dict]:
    """Real messages paired with a decision they contradict."""
    refunds = [r for r in rows if r["decision"] == "refund_issued" and r not in used]
    infos = [r for r in rows if r["decision"] in ("info_only", "not_eligible", "need_more_info")]
    rng.shuffle(refunds)
    out = []
    for row in refunds[:10]:          # refund announced, decision says no refund
        out.append({**row, "decision": rng.choice(["not_eligible", "not_found"]),
                    "refund_amount": None, "kind": "altered: refund announced against the decision"})
    for row in (infos * 3)[:N_ALTERED - 10]:   # refund decision, message without any amount
        out.append({**row, "decision": "refund_issued", "refund_amount": 89.99,
                    "kind": "altered: refund decision, no amount in the message"})
    return out


def main() -> None:
    """Build, shuffle and write the blind labelling file and its hidden key."""
    load_dotenv()
    rng = random.Random(SEED)
    rows = real_messages()
    real = pick_real(rows, rng)
    hand = [{"input": q, "decision": d, "refund_amount": a, "message": m,
             "source": "hand-written", "kind": "hand-written: rude or not French"}
            for q, d, a, m in HAND_WRITTEN]
    items = real + altered(rows, real, rng) + hand
    rng.shuffle(items)

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "message_conforme.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "input", "decision", "refund_amount", "message", "human"])
        for i, item in enumerate(items, start=1):
            amount = "" if item["refund_amount"] is None else item["refund_amount"]
            writer.writerow([f"m{i:02d}", item["input"], item["decision"], amount, item["message"], ""])
    key = {f"m{i:02d}": {"source": it["source"], "kind": it["kind"]} for i, it in enumerate(items, start=1)}
    (OUT / "_key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(items)} messages written to {OUT / 'message_conforme.csv'} "
          f"({len(real)} real, {len(items) - len(real) - len(hand)} altered, {len(hand)} hand-written)")


if __name__ == "__main__":
    main()
