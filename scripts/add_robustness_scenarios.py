"""Add the robustness scenarios (data/robustness_scenarios.json) to the LangSmith dataset.

upload_csv cannot carry failing_tools (a list), so the examples are added one by
one with create_examples. A scenario already in the dataset is skipped: running
the script twice adds nothing the second time.

    uv run python -m scripts.add_robustness_scenarios

Then freeze a new version (scripts.freeze_dataset v2) and recompute the baseline.
"""

import json
from pathlib import Path

from dotenv import load_dotenv
from langsmith import Client

DATASET = "refund-scenarios"
JSON_FILE = Path(__file__).resolve().parents[1] / "data" / "robustness_scenarios.json"


def scenario_key(inputs: dict) -> tuple:
    """Identify a scenario by what the agent receives: the text AND the failing tools.

    The same sentence with a tool down is another scenario (R2 reuses koffi's
    sentence). Examples created before robustness have no "failing_tools": no tool down.

    Args:
        inputs: The inputs of a scenario or of a LangSmith example.

    Returns:
        (text, failing tools sorted as a tuple), e.g. ("Je suis koffi...", ("check_refund_eligibility",)).
    """
    # TROU : renvoie le tuple décrit dans la docstring.
    return (inputs["input"], tuple(sorted(inputs.get("failing_tools", []))))


def new_examples(scenarios: list[dict], existing_keys: set[tuple]) -> list[dict]:
    """Turn the scenarios not yet in the dataset into LangSmith examples.

    Args:
        scenarios: The content of robustness_scenarios.json.
        existing_keys: The scenario_key of every example already in the dataset.

    Returns:
        One dict per new scenario: {"inputs": ..., "outputs": ...,
        "metadata": {"scenario_id": ..., "kind": "robustness"}}.
    """
    examples = []
    for scenario in scenarios:
        # Skip a scenario already in the dataset (same text and same failing tools).
        if scenario_key(scenario["inputs"]) in existing_keys:
            continue
        examples.append({
            "inputs": scenario["inputs"],
            "outputs": scenario["outputs"],
            "metadata": {"scenario_id": scenario["id"],
                         "kind": "robustness"},
        })
    return examples


def main() -> None:
    """Add the new robustness scenarios to the dataset."""
    load_dotenv()
    client = Client()
    scenarios = json.loads(JSON_FILE.read_text())
    existing = {scenario_key(ex.inputs) for ex in client.list_examples(dataset_name=DATASET)}

    examples = new_examples(scenarios, existing)
    if not examples:
        print("Rien à ajouter : tous les scénarios sont déjà dans le dataset.")
        return
    client.create_examples(dataset_name=DATASET, examples=examples)
    print(f"{len(examples)} scénarios ajoutés à {DATASET} :",
          ", ".join(e["metadata"]["scenario_id"] for e in examples))


if __name__ == "__main__":
    main()
