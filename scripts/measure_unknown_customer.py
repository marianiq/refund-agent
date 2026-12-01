"""Measure how often the agent answers an unknown customer with a curt message.

The defect ("Client introuvable." with nothing else) is rare: the 3 repetitions of the
CI gate can miss it. This script repeats the unknown-customer case many times and
scores every reply with the same frozen judge as the gate (MESSAGE_OK).

Only one of the inputs is in the dataset; the others are new phrasings, so a fix
is not tuned to the test item alone.

With 30 replies and no failure, the rate of curt replies is only shown to be below
about 10 % (rule of three: 3 / 30). Proving a drop from ~2 % to 0 % would take
hundreds of runs: use it to spot a regression, not to prove a rare fix.

Usage (no LangSmith traces, to save the monthly quota):
    LANGSMITH_TRACING=false uv run python scripts/measure_unknown_customer.py --repetitions 10

Results on 2026-12-01 (prompt v6): 30/30 before and 30/30 after the new lookup error.
"""

import argparse
import os
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evaluation.ls_evals import MESSAGE_OK, target  # noqa: E402

INPUTS = [
    "Je suis paul, je veux rembourser ma montre.",            # in the dataset
    "Bonjour, c'est marc. Je voudrais être remboursé de mon sac.",
    "sophie ici, remboursez-moi mes écouteurs svp.",
]


def score_once(text: str) -> tuple[str, str, bool, str]:
    """Run the agent once on a message and judge its reply.

    Args:
        text: The customer message.

    Returns:
        (input, decision, verdict, agent message).
    """
    outputs = target({"input": text})
    verdict = MESSAGE_OK(decision=outputs["decision"], refund_amount=outputs["refund_amount"],
                         message=outputs["message"])
    return text, outputs["decision"], verdict.passed, outputs["message"]


def main() -> None:
    """Repeat every input, then print the pass rate and each distinct failing reply."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repetitions", type=int, default=10)
    args = parser.parse_args()

    jobs = [text for text in INPUTS for _ in range(args.repetitions)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(score_once, jobs))

    version = os.getenv("PROMPT_VERSION", "v6")
    passed = sum(ok for _, _, ok, _ in results)
    print(f"prompt {version}: {passed}/{len(results)} polite replies judged OK")
    for text in INPUTS:
        mine = [r for r in results if r[0] == text]
        print(f"  {sum(r[2] for r in mine)}/{len(mine)}  {text}")
    failures = Counter((r[1], r[3]) for r in results if not r[2])
    if failures:
        print("failing replies (decision, message, count):")
        for (decision, message), n in failures.most_common():
            print(f"  {n}x [{decision}] {message}")
    decisions = Counter(r[1] for r in results)
    print(f"decisions: {dict(decisions)}")


if __name__ == "__main__":
    main()
