from simulation import Scenario, timeline, evaluation, DemoEnvelope
import pytest


@pytest.mark.parametrize(
    "field,value,expected",
    [
        ("tested", "2020-01-01", False),
        ("value", 5.7, False),
        ("diagnosis", None, False),
        ("born", "2002-01-02", False),
        ("drug", "ABC / Metformin", True),
        ("drug", "aspirin", False),
        ("diagnosis", "2024-01-01", True),
    ],
)
def test_examples(field, value, expected):
    x = dict(
        born="2002-01-01",
        start="2020-01-01",
        tested="2020-01-02",
        diagnosis="2021-02-01",
        value=7,
        drug="metformin",
    )
    x[field] = value
    assert timeline(Scenario(**x))["included"] == expected


def test_prediction():
    data = evaluation()
    assert data["hours"] == len(data["series"]) == 48 and data["mae"] > 0


def test_limit():
    with pytest.raises(ValueError):
        DemoEnvelope(simulation="real", patient="X")
