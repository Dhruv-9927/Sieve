import pytest
from research import Query, steps


@pytest.mark.parametrize(
    "lab,value", [("39156-5", 27.5), ("13457-7", 135), ("18262-6", 135)]
)
def test_scoped_choices(lab, value):
    assert Query(lab=lab, threshold=value, age=42, window=60)
    assert value not in steps("4548-4")
    with pytest.raises(ValueError):
        Query(lab="8480-6", threshold=value)


@pytest.mark.parametrize(
    "args",
    [
        dict(age=43),
        dict(window=61),
        dict(window=True),
        dict(lab="39156-5", threshold=27.51),
    ],
)
def test_no_interpolation(args):
    with pytest.raises(ValueError):
        Query(**args)
