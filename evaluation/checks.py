"""Code-only evaluators that need no agent and no API key (unit-testable for free)."""

from eval_kit import Step, check_loops


def pas_de_boucle(outputs) -> dict:
    """Code: no call repeated with the same arguments more than twice, at most 12 steps.

    Twice is legitimate: lina's two items share one purchase date, so the agent may
    check that date twice. A third identical call, or a 13th step, is a loop.
    """
    steps = [Step(**d) for d in outputs["steps"]]
    faults = [v["reason"] for v in check_loops(steps, max_identical=2, max_steps=12) if not v["valid"]]
    return {"key": "pas_de_boucle", "score": 0 if faults else 1,
            "comment": " ; ".join(faults) if faults else "no loop"}
