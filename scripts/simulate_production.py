"""Send simulated production traffic to the refund agent, traced in a LangSmith demo project.

    uv run python -m scripts.simulate_production --prompt v7 --n 20
    uv run python -m scripts.simulate_production --prompt s2 --n 20   # a bad deploy

Each request is traced as one root run named "refund-agent" in the project of
eval.toml [online] (evalkit-prod-demo), with the same outputs as the evaluation
target, so `evalkit online score` can run the gate's own evaluators on it.
Cost: about 0.0003 USD per request with gpt-5.6-luna (0.0005 with the former gpt-4o-mini).
"""

import argparse
import os

from dotenv import load_dotenv

REQUESTS = [
    "Bonjour, je suis awa. Je voudrais être remboursée de mon casque audio.",
    "Je suis koffi, je veux me faire rembourser mes chaussures de course.",
    "lina ici : remboursez-moi la souris s'il vous plaît.",
    "koffi ici, rembourse-moi mes chaussures, elles sont trop petites.",
    "Je suis awa, mes câbles USB-C sont-ils encore remboursables ?",
    "Bonjour, je veux un remboursement.",
    "Je suis koffi. Je demande le remboursement des chaussures de course, svp.",
    "Je suis paul, remboursez ma montre.",
    "awa ici, je veux rembourser un seul câble USB-C.",
    "C'est koffi : je voudrais être remboursé pour mes chaussures.",
]


def main() -> None:
    """Send n requests, cycling through REQUESTS, with the chosen prompt version."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompt", default="v7", help="prompt version deployed (v7, or a sabotage)")
    parser.add_argument("--n", type=int, default=20)
    parser.add_argument("--project", default="evalkit-prod-demo")
    args = parser.parse_args()

    load_dotenv()
    os.environ["PROMPT_VERSION"] = args.prompt           # read when the agent is built
    from langsmith import traceable, tracing_context

    from evaluation.ls_evals import target

    handle = traceable(name="refund-agent", run_type="chain")(target)
    with tracing_context(project_name=args.project, enabled=True):
        for i in range(args.n):
            out = handle({"input": REQUESTS[i % len(REQUESTS)]})
            print(f"{i + 1:2d} {out['decision']:15s} tickets={out['tickets_created']} "
                  f"refused={out['tickets_refused']}")


if __name__ == "__main__":
    main()
