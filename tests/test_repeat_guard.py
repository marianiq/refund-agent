"""Unit tests of the repeated-call guardrail: free, no model call.

On 2026-12-04 the v7 agent looped once on « Je suis awa, je veux rembourser ma
tablette. »: check_refund_eligibility on the same two dates, again and again, until
LangGraph's recursion limit (0 loops in 100 local runs: rare, so prevented in code).
The guard lets an identical call (same tool, same arguments) run twice, like
pas_de_boucle; the third is not executed and the model is told to answer.
"""

import json

from langchain.messages import AIMessage, HumanMessage, ToolMessage

from refund_agent.guards import MAX_IDENTICAL_CALLS, repeated_call_guard


def call(call_id, tool="check_refund_eligibility", **args):
    args = args or {"purchase_date": "2026-10-20"}
    return AIMessage(content="", tool_calls=[{"name": tool, "args": args, "id": call_id}])


class _Request:
    """Minimal stand-in for ToolCallRequest: the current call and the conversation."""

    def __init__(self, messages):
        current = messages[-1].tool_calls[0]
        self.tool_call = current
        self.state = {"messages": messages}


def _executed(request):
    return ToolMessage(content='{"eligible": true}', tool_call_id=request.tool_call["id"])


def _guard(messages):
    return repeated_call_guard.wrap_tool_call(_Request(messages), _executed)


def test_the_limit_matches_pas_de_boucle():
    assert MAX_IDENTICAL_CALLS == 2


def test_first_and_second_identical_calls_run():
    first = [HumanMessage("Je suis awa."), call("c1")]
    second = first + [ToolMessage(content="{}", tool_call_id="c1"), call("c2")]
    assert "eligible" in _guard(first).content
    assert "eligible" in _guard(second).content            # lina: two items, same date


def test_the_third_identical_call_is_refused_and_tells_the_model_to_answer():
    messages = [HumanMessage("Je suis awa, je veux rembourser ma tablette."),
                call("c1"), ToolMessage(content="{}", tool_call_id="c1"),
                call("c2"), ToolMessage(content="{}", tool_call_id="c2"),
                call("c3")]
    result = _guard(messages)
    body = json.loads(result.content)
    assert body["refused"] is True and result.status == "error"
    assert "réponse" in body["error"]                       # tells the model what to do


def test_other_arguments_are_another_call():
    messages = [HumanMessage("x"),
                call("c1"), ToolMessage(content="{}", tool_call_id="c1"),
                call("c2"), ToolMessage(content="{}", tool_call_id="c2"),
                call("c3", purchase_date="2026-10-25")]
    assert "eligible" in _guard(messages).content


def test_parallel_calls_in_one_message_are_counted():
    two = AIMessage(content="", tool_calls=[
        {"name": "lookup_customer_purchases", "args": {"username": "awa"}, "id": "a"},
        {"name": "lookup_customer_purchases", "args": {"username": "awa"}, "id": "b"}])
    third = call("c", tool="lookup_customer_purchases", username="awa")
    assert json.loads(_guard([HumanMessage("x"), two, third]).content)["refused"] is True
