"""Model-free, network-free tests of the experiment comparison."""

from evaluation.comparer import comparer

TEN = [f"ex{i}" for i in range(10)]


def scores(values):
    return {"decision_correcte": {ex: [v, v, v] for ex, v in zip(TEN, values)}}


def test_a_clear_improvement_is_significant():
    line = comparer("A", "B", "decision_correcte", scores([0] * 10), scores([1] * 10))
    assert "+100.0 points" in line and "B est meilleur" in line


def test_a_small_difference_is_not_significant():
    line = comparer("A", "B", "decision_correcte", scores([1] * 10), scores([1] * 9 + [0]))
    assert "pas significatif" in line


def test_a_missing_evaluator_is_reported_not_compared():
    line = comparer("A", "B", "outils_corrects", scores([1] * 10), scores([1] * 10))
    assert "comparaison impossible" in line


def test_no_common_scenario_is_reported():
    other = {"decision_correcte": {"zz": [1.0]}}
    assert "comparaison impossible" in comparer("A", "B", "decision_correcte", scores([1] * 10), other)
