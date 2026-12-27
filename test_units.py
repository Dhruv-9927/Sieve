"""Rejected observations must never influence the unit of valid records."""

import csv
import duckdb
import pytest
from assurance import plant
from pipeline import build


def measure(root, rows):
    with (root / "observations.csv").open("a", newline="") as stream:
        csv.writer(stream).writerows(rows)
    meta = build(root, root)
    with duckdb.connect(str(root / "clinical.duckdb"), read_only=True) as c:
        retained = c.execute(
            "select p,day_at,result,unit from observations where code='111-1' and is_numeric order by p,day_at"
        ).fetchall()
    return retained, meta["files"]["observations"]["rules"]


def event(i, unit="kg"):
    return [f"test{i}", "2012-01-01", "111-1", "30", unit, "numeric"]


@pytest.mark.parametrize(
    "index,invalid,reason",
    [
        (0, "absent", "unknown patient"),
        (1, "2012-02-31", "invalid date"),
        (1, "1950-01-01", "invalid date"),
        (3, "bad", "invalid number"),
        (3, "NaN", "invalid number"),
        (3, "", "missing result"),
    ],
)
def test_invalid_majority(tmp_path, index, invalid, reason):
    plant(tmp_path)
    before, base = measure(tmp_path, [event(i) for i in range(1, 12)])
    noise = [event(i, "cm") for i in range(1, 15)]
    for i, row in enumerate(noise):
        row[index] = invalid + str(i) if index == 0 else invalid
    after, rules = measure(tmp_path, noise)
    assert len(before) == 11 and before == after
    assert rules[reason] == base.get(reason, 0) + 14


def test_repeats_cannot_change_canonical_unit(tmp_path):
    plant(tmp_path)
    before, base = measure(
        tmp_path, [event(i) for i in range(1, 12)] + [event(12, "cm")]
    )
    after, rules = measure(tmp_path, [event(12, "cm")] * 14)
    assert len(before) == 11 and before == after
    assert rules["duplicate"] == base["duplicate"] + 14


@pytest.mark.parametrize("reverse", [False, True])
def test_lexical_tie(tmp_path, reverse):
    plant(tmp_path)
    rows = [event(1), event(2, "cm")]
    retained, _ = measure(tmp_path, rows[::-1] if reverse else rows)
    assert [r[-1] for r in retained] == ["cm"]
