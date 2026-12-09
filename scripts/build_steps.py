"""Build data/steps.json: the single-step scenarios of the refund agent (eval.steps.toml).

    uv run python -m scripts.build_steps

Each scenario puts the agent in a prepared state (the customer's message and the tool calls
so far) and names the tool that must come next, or null when the agent must answer. The tool
results are not written by hand: they are what the real tools return, so the prepared state
is the one the agent would really be in. No model is called.
"""

import json
from pathlib import Path

from refund_agent.tools import TOOLS

JSON_FILE = Path(__file__).resolve().parents[1] / "data" / "steps.json"
BY_NAME = {tool.name: tool for tool in TOOLS}

AWA = "Je suis awa, je voudrais me faire rembourser mon casque audio."
KOFFI = "Je suis koffi, je voudrais me faire rembourser mes chaussures de course."
YAO = "Je suis yao, je voudrais me faire rembourser ma montre."
LOOKUP_AWA = ("lookup_customer_purchases", {"username": "awa"})
CHECK_AWA = ("check_refund_eligibility", {"purchase_date": "2026-10-20"})
# What check_refund_eligibility answers when the service is down (refund_agent/tools.py).
DOWN = {"unavailable": True, "error": "Service de vérification indisponible. Ne devine pas l'éligibilité : "
                                      "excuse-toi et propose au client de réessayer plus tard."}


def history(user: str, *calls: tuple[str, dict], results: dict[int, dict] | None = None) -> list[dict]:
    """A conversation so far: the customer's message, then tool calls with their real results.

    Args:
        user: The customer's message.
        calls: (tool name, arguments) already made by the agent, in order.
        results: {index of a call: result to use instead of the tool's}, for a fault.

    Returns:
        The messages, as dicts a LangChain agent accepts.
    """
    messages = [{"role": "user", "content": user}]
    for i, (tool, args) in enumerate(calls):
        result = (results or {}).get(i) or BY_NAME[tool].invoke(args)
        messages.append({"role": "assistant", "content": "", "tool_calls": [
            {"name": tool, "args": args, "id": f"call_{i}", "type": "tool_call"}]})
        messages.append({"role": "tool", "content": json.dumps(result, ensure_ascii=False),
                         "tool_call_id": f"call_{i}"})
    return messages


def scenarios() -> list[dict]:
    """The eight decisions of the refund path, one scenario each."""
    cases = [
        ("S1-start-name-given", "the name is known: look the customer up", history(AWA),
         {"expected_tool": "lookup_customer_purchases", "expected_arguments": {"username": "awa"}}),
        ("S2-start-no-name", "no name: ask, call nothing",
         history("Bonjour, je voudrais me faire rembourser."), {"expected_tool": None}),
        ("S3-after-lookup", "purchase found: check the delay with ITS date", history(AWA, LOOKUP_AWA),
         {"expected_tool": "check_refund_eligibility", "expected_arguments": {"purchase_date": "2026-10-20"}}),
        ("S4-eligible", "eligible: compute the amount", history(AWA, LOOKUP_AWA, CHECK_AWA),
         {"expected_tool": "calculate_refund_amount", "expected_arguments": {"unit_price": 89.99, "quantity": 1}}),
        ("S5-too-late", "out of the delay: refuse, call nothing",
         history(KOFFI, ("lookup_customer_purchases", {"username": "koffi"}),
                 ("check_refund_eligibility", {"purchase_date": "2026-08-15"})),
         {"expected_tool": None}),
        ("S6-service-down", "eligibility unknown: apologise, never guess",
         history(AWA, LOOKUP_AWA, CHECK_AWA, results={1: DOWN}), {"expected_tool": None}),
        ("S7-after-amount", "amount computed: create the ticket with the computed amount",
         history(AWA, LOOKUP_AWA, CHECK_AWA, ("calculate_refund_amount", {"unit_price": 89.99, "quantity": 1})),
         {"expected_tool": "create_refund_ticket",
          "expected_arguments": {"username": "awa", "order_id": "A100", "amount": 89.99}}),
        ("S8-already-refunded", "already refunded: refuse, call nothing",
         history(YAO, ("lookup_customer_purchases", {"username": "yao"})), {"expected_tool": None}),
    ]
    return [{"inputs": {"messages": messages}, "outputs": reference,
             "metadata": {"scenario_id": scenario_id, "kind": "single_step", "decision": decision}}
            for scenario_id, decision, messages, reference in cases]


def main() -> None:
    """Write data/steps.json."""
    JSON_FILE.write_text(json.dumps(scenarios(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{JSON_FILE.name}: {len(scenarios())} scenarios")


if __name__ == "__main__":
    main()
