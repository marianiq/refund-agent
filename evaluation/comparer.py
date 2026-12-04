"""Compare two experiments, evaluator by evaluator, with a paired bootstrap.

    uv run python -m evaluation.comparer                                  # v4 vs v6, as before
    uv run python -m evaluation.comparer EXP_A EXP_B                      # every common evaluator
    uv run python -m evaluation.comparer EXP_A EXP_B decision_correcte    # chosen evaluators

Scores are read with eval-kit's experiment_scores: runs.query (client.list_runs is
removed from LangSmith on 2027-01-31) and each run's own feedback, one run at a time
(reading feedback for many runs at once paginated badly on 2026-12-04: one score
repeated, one skipped).
"""

import sys

from dotenv import load_dotenv
from eval_kit.experiments.results import Scores, experiment_scores
from eval_kit.stats import bootstrap_diff_ci

DEFAULT = ("prompt-v4-cecc48db", "prompt-v6-7521d4ba",
           ["decision_correcte", "outils_corrects", "trajectoire_dag"])


def scores_par_scenario(scores: Scores, evaluator: str) -> dict:
    """Map each scenario (example id) to the list of its scores for one evaluator."""
    return scores.get(evaluator, {})


def comparer(exp_a: str, exp_b: str, evaluator: str, scores_a: Scores, scores_b: Scores) -> str:
    """Say whether experiment B significantly differs from experiment A on one evaluator.

    Args:
        exp_a, exp_b: Experiment names, for the message.
        evaluator: The evaluator to compare.
        scores_a, scores_b: Scores of both experiments (see experiment_scores).

    Returns:
        One line: the difference, its 95% interval and the verdict.
    """
    a = scores_par_scenario(scores_a, evaluator)
    b = scores_par_scenario(scores_b, evaluator)

    # Un evaluator absent d'une experiment (ex. ajouté après coup) : on le signale et on passe.
    if not a or not b:
        manque = exp_a if not a else exp_b
        return f"{evaluator:28} : pas de scores dans {manque} → comparaison impossible"

    try:
        diff, low, high = bootstrap_diff_ci(a, b)
    except ValueError as erreur:  # aucun scénario en commun entre les deux experiments
        return f"{evaluator:28} : {erreur} → comparaison impossible"

    if low > 0:
        verdict = f"significatif : {exp_b} est meilleur"
    elif high < 0:
        verdict = f"significatif : {exp_b} est moins bon"
    else:
        verdict = "pas significatif : on ne peut pas conclure"
    return (f"{evaluator:28} : {exp_b} − {exp_a} = {diff * 100:+.1f} points, "
            f"IC 95 % [{low * 100:+.1f} ; {high * 100:+.1f}] → {verdict}")


def main(argv: list[str]) -> None:
    """Read both experiments once, then print one line per evaluator."""
    load_dotenv()
    exp_a, exp_b = (argv[0], argv[1]) if len(argv) >= 2 else DEFAULT[:2]
    scores_a, scores_b = experiment_scores(exp_a), experiment_scores(exp_b)
    if len(argv) > 2:
        evaluators = argv[2:]
    elif len(argv) == 2:
        evaluators = sorted(set(scores_a) & set(scores_b))
    else:
        evaluators = DEFAULT[2]
    for evaluator in evaluators:
        print(comparer(exp_a, exp_b, evaluator, scores_a, scores_b))


if __name__ == "__main__":
    main(sys.argv[1:])
