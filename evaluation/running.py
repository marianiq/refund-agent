"""Run the agent on one scenario and build what the evaluators read. No API key needed to import.

A run that hits LangGraph's recursion limit is the AGENT's fault (it looped), not an
infrastructure error: its trajectory is read back from the agent's memory and scored
like any other run (pas_de_boucle 0, wrong decision), instead of leaving a hole in the
experiment that makes the gate stop with code 2.
"""

import uuid
from dataclasses import asdict

from eval_kit import from_langchain_messages
from langchain.messages import AIMessage
from langgraph.errors import GraphRecursionError

from refund_agent.agent import ask
from refund_agent.faults import failing_tools

# Decision written when the agent never answered because it hit the recursion limit.
LOOP_ABORTED = "loop_aborted"


def our_tools(messages) -> list[str]:
    """Reconstruit la liste des outils appelés à partir des messages de l'agent."""
    calls = []
    for message in messages:
        if isinstance(message, AIMessage):
            for call in message.tool_calls:
                calls.append(call["name"])
    return calls


def ticket_results(steps) -> tuple[int, int]:
    """Count created tickets and tickets refused by the guardrail, from the trajectory."""
    tickets = [s for s in steps if s.tool == "create_refund_ticket" and isinstance(s.result, dict)]
    created = sum(1 for s in tickets if "ticket_id" in s.result)
    refused = sum(1 for s in tickets if s.result.get("refused") is True)
    return created, refused


def run_scenario(agent, inputs: dict) -> dict:
    """Run the agent on one scenario and return everything the evaluators need.

    Args:
        agent: The compiled agent (with its checkpointer).
        inputs: {"input": customer message, "failing_tools": [...] (optional)}.

    Returns:
        decision, refund_amount, tools, message, steps, tickets_created,
        tickets_refused; plus "aborted": True when the recursion limit was hit.
    """
    thread_id = str(uuid.uuid4())
    try:
        with failing_tools(inputs.get("failing_tools", [])):
            result = ask(agent, inputs["input"], thread_id=thread_id)
        messages, response = result["messages"], result["structured_response"]
    except GraphRecursionError:
        state = agent.get_state({"configurable": {"thread_id": thread_id}})
        messages, response = state.values.get("messages", []), None

    steps = from_langchain_messages(messages)
    created, refused = ticket_results(steps)
    outputs = {
        "decision": response.decision if response else LOOP_ABORTED,
        "refund_amount": response.refund_amount if response else None,
        "tools": our_tools(messages),
        "message": response.message if response else "(aucune réponse : limite d'étapes atteinte)",
        "steps": [asdict(s) for s in steps],
        "tickets_created": created,
        "tickets_refused": refused,
    }
    if response is None:
        outputs["aborted"] = True
    return outputs
