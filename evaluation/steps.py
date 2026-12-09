"""Single-step tests of the refund agent: one decision at a time (eval.steps.toml).

A whole run (eval.toml) says THAT the agent broke; a single decision says WHERE. A scenario
of data/steps.json puts the agent in a prepared state and names the tool that must come
next, or null when the agent must answer or ask. The model is called once and chooses; the
graph stops before the "tools" node, so no tool runs and no ticket is created.
"""

from eval_kit.profiles.graph import stop_before
from eval_kit.trajectory import decision_evaluator, decision_from_messages, decision_outputs

from evaluation.config_trajectoire import ARGUMENTS
from refund_agent.agent import build_agent

agent = build_agent()


def target(inputs: dict) -> dict:
    """Let the agent decide once from inputs["messages"], and stop before the tool runs."""
    messages = stop_before(agent, {"messages": inputs["messages"]})
    steps, decision = decision_from_messages(messages)
    return decision_outputs(decision, steps)


# Code: the expected tool, expected arguments, and no argument invented (ARGUMENTS says
# where each controlled argument must come from, as in the whole-run check trajectoire_dag).
decision_attendue = decision_evaluator("decision_attendue", arguments=ARGUMENTS)

EVALUATORS = [decision_attendue]
