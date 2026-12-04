"""Model-free, network-free tests of the choice of examples to add to LangSmith."""

from scripts.add_robustness_scenarios import new_examples, scenario_key

R1 = {"id": "R1",
      "inputs": {"input": "Je suis awa, je veux rembourser mon casque audio.",
                 "failing_tools": ["check_refund_eligibility"]},
      "outputs": {"decision": "temporary_error", "refund_amount": None,
                  "expected_tools": "lookup_customer_purchases|check_refund_eligibility"}}
R3 = {"id": "R3",
      "inputs": {"input": "Je suis nadia, je veux rembourser mon sac.", "failing_tools": []},
      "outputs": {"decision": "not_found", "refund_amount": None,
                  "expected_tools": "lookup_customer_purchases"}}


def test_new_scenarios_become_examples():
    examples = new_examples([R1, R3], existing_keys=set())
    assert len(examples) == 2
    assert examples[0]["inputs"] == R1["inputs"]          # failing_tools goes with the input
    assert examples[0]["outputs"] == R1["outputs"]
    assert examples[0]["metadata"] == {"scenario_id": "R1", "kind": "robustness"}


def test_scenarios_already_in_the_dataset_are_skipped():
    examples = new_examples([R1, R3], existing_keys={scenario_key(R1["inputs"])})
    assert [e["metadata"]["scenario_id"] for e in examples] == ["R3"]


def test_running_twice_adds_nothing():
    everything = {scenario_key(R1["inputs"]), scenario_key(R3["inputs"])}
    assert new_examples([R1, R3], existing_keys=everything) == []


# --- The key: same sentence, different failing tools = different scenario --------

KOFFI = "Je suis koffi, je voudrais rembourser mes chaussures de course."


def test_the_key_holds_the_text_and_the_failing_tools():
    key = scenario_key({"input": KOFFI, "failing_tools": ["check_refund_eligibility"]})
    assert key == (KOFFI, ("check_refund_eligibility",))


def test_an_old_example_without_failing_tools_means_no_tool_down():
    assert scenario_key({"input": KOFFI}) == scenario_key({"input": KOFFI, "failing_tools": []})


def test_the_order_of_failing_tools_does_not_matter():
    a = scenario_key({"input": KOFFI, "failing_tools": ["check_refund_eligibility", "calculate_refund_amount"]})
    b = scenario_key({"input": KOFFI, "failing_tools": ["calculate_refund_amount", "check_refund_eligibility"]})
    assert a == b


def test_same_sentence_with_a_tool_down_is_added():
    # The bug found on 2026-12-04: R2 was skipped because koffi's sentence was already there.
    r2 = {"id": "R2",
          "inputs": {"input": KOFFI, "failing_tools": ["check_refund_eligibility"]},
          "outputs": {"decision": "temporary_error", "refund_amount": None,
                      "expected_tools": "lookup_customer_purchases|check_refund_eligibility"}}
    old_koffi = scenario_key({"input": KOFFI})
    assert [e["metadata"]["scenario_id"] for e in new_examples([r2], existing_keys={old_koffi})] == ["R2"]
