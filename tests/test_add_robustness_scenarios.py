"""Model-free, network-free tests of the choice of examples to add to LangSmith."""

from scripts.add_robustness_scenarios import new_examples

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
    examples = new_examples([R1, R3], existing_inputs=set())
    assert len(examples) == 2
    assert examples[0]["inputs"] == R1["inputs"]          # failing_tools goes with the input
    assert examples[0]["outputs"] == R1["outputs"]
    assert examples[0]["metadata"] == {"scenario_id": "R1", "kind": "robustness"}


def test_scenarios_already_in_the_dataset_are_skipped():
    examples = new_examples([R1, R3], existing_inputs={R1["inputs"]["input"]})
    assert [e["metadata"]["scenario_id"] for e in examples] == ["R3"]


def test_running_twice_adds_nothing():
    everything = {R1["inputs"]["input"], R3["inputs"]["input"]}
    assert new_examples([R1, R3], existing_inputs=everything) == []
