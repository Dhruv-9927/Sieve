from raw import day
from normalize import ingredients, unit
from research import Guard, Query
import pytest
from datetime import date


@pytest.mark.parametrize(
    "text,expected",
    [
        ("2000-02-29", date(2000, 2, 29)),
        ("1900-02-29", None),
        ("2024-02-30", None),
        ("2024-02-29T23:55:01-08:00", date(2024, 2, 29)),
        ("2024-01-01T00:01:00+08:00", date(2024, 1, 1)),
        ("", None),
        ("2024-11-31", None),
        ("2024-01-01T25:00:00Z", None),
    ],
)
def test_calendar(text, expected):
    assert day(text) == expected


@pytest.mark.parametrize(
    "label,eligible",
    [
        ("metformin XR", True),
        ("500 MG METFORMIN", True),
        ("metformin hydrochloride", True),
        ("newbrand / Metformin", True),
        ("nonmetformin", False),
        ("vitamin d", False),
        ("metformination", False),
        ("aspirin + metformin", True),
    ],
)
def test_boundaries(label, eligible):
    assert ("metformin" in ingredients(label)) == eligible


@pytest.mark.parametrize(
    "code,value,factor",
    [
        ("4548-4", " Percent ", 1),
        ("4548-4", "%", 1),
        ("4548-4", "mg/dL", None),
        ("10834-0", "g/L", 0.1),
        ("1742-6", "[iU]/L", 1),
        ("6768-6", "U/L", 1),
        ("33914-3", "mL/min", None),
        ("33914-3", "mL/min/{1.73_m2}", 1),
    ],
)
def test_conversion(code, value, factor):
    assert unit(code, value)[1] == factor


@pytest.mark.parametrize(
    "args",
    [
        dict(age=45, maximum=40),
        dict(window=17),
        dict(timing="any", window=30),
        dict(age=-1),
        dict(diagnosis="", at="diagnosis"),
        dict(lab="", category="never smoker"),
        dict(threshold=float("nan")),
    ],
)
def test_limits(args):
    with pytest.raises(ValueError):
        Query(**args)


@pytest.mark.parametrize(
    "n,ok",
    [
        (0, False),
        (9, False),
        (10, True),
        (11, True),
        (90, True),
        (91, False),
        (99, False),
        (100, True),
    ],
)
def test_policy(n, ok):
    guard = Guard(set(range(100)))
    assert (guard.release(set(range(n))) is not None) == ok
