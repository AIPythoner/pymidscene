import pytest

from pymidscene.benchmark_grounding import score_prediction


@pytest.mark.parametrize(
    "truth,prediction,correct",
    [
        ([10, 40, 30, 20], {"type": "POINT", "center": [20, 10]}, True),
        ([10, 40, 30, 20], {"type": "POINT", "center": [40, 30]}, True),
        ([10, 40, 30, 20], {"type": "POINT", "center": [40.01, 30]}, False),
        ([10, 40, 30, 20], {"type": "REFUSAL"}, False),
        ("REFUSAL", {"type": "REFUSAL"}, True),
        ("REFUSAL", {"type": "POINT", "center": [0, 0]}, False),
        ("REFUSAL", {"type": "ERROR", "error": "timeout"}, False),
    ],
)
def test_fixed_grounding_prediction(truth, prediction, correct):
    assert score_prediction(truth, prediction)["correct"] is correct
