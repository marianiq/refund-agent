"""Model-free tests of run_scenario: a looping agent is scored, not lost."""

from types import SimpleNamespace as NS

from langchain.messages import AIMessage, ToolMessage
from langgraph.errors import GraphRecursionError

from evaluation.checks import pas_de_boucle
from evaluation.running import LOOP_ABORTED, run_scenario


def check(call_id, date):
    return [AIMessage(content="", tool_calls=[{"name": "check_refund_eligibility",
                                               "args": {"purchase_date": date}, "id": call_id}]),
            ToolMessage(content='{"eligible": true}', tool_call_id=call_id)]


class LoopingAgent:
    """Checks the same date again and again, then LangGraph stops it."""

    def invoke(self, payload, config):
        raise GraphRecursionError("Recursion limit of 25 reached")

    def get_state(self, config):
        messages = [m for i in range(5) for m in check(f"c{i}", "2026-10-20")]
        return NS(values={"messages": messages})


class AnsweringAgent:
    def invoke(self, payload, config):
        response = NS(decision="not_found", refund_amount=None, message="Désolé, introuvable.")
        return {"messages": [], "structured_response": response}


def test_a_loop_cut_by_the_recursion_limit_is_scored_as_the_agents_failure():
    outputs = run_scenario(LoopingAgent(), {"input": "Je suis awa, je veux rembourser ma tablette."})
    assert outputs["aborted"] is True
    assert outputs["decision"] == LOOP_ABORTED                 # decision_correcte will be 0
    assert len(outputs["steps"]) == 5                          # the trajectory is kept
    assert pas_de_boucle(outputs)["score"] == 0                # and the loop is caught


def test_a_normal_run_is_unchanged():
    outputs = run_scenario(AnsweringAgent(), {"input": "Je suis paul."})
    assert outputs["decision"] == "not_found" and "aborted" not in outputs
    assert outputs["steps"] == [] and outputs["tickets_created"] == 0
