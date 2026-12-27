import csv
from decimal import Decimal
import duckdb
import pytest
from assurance import plant
from pipeline import build, baseline
from research import Query, cohorts


@pytest.mark.parametrize(
    "value,sign",
    [
        ("5.6999999999999999", -1),
        ("5.7000000000000000", 0),
        ("5.7000000000000001", 1),
        ("5.700000000000000000000001", 1),
    ],
)
def test_exact_threshold(tmp_path, value, sign):
    plant(tmp_path)
    f = tmp_path / "observations.csv"
    f.write_text(f.read_text().replace(",5.7,", f",{value},"))
    assert build(tmp_path, tmp_path)["verified"]
    with duckdb.connect(str(tmp_path / "clinical.duckdb"), read_only=True) as c:
        assert len(baseline(c)) == (41 if sign > 0 else 21)
        for op, expected in {
            ">": sign > 0,
            ">=": sign >= 0,
            "<": sign < 0,
            "<=": sign <= 0,
        }.items():
            patients = cohorts(c, Query(operator=op))[-1][1]
            assert len(patients) == (21 if op.startswith(">") else 0) + (
                20 if expected else 0
            )


def test_decimal_conversion(tmp_path):
    plant(tmp_path)
    with (tmp_path / "observations.csv").open("a", newline="") as f:
        csv.writer(f).writerow(
            ["test1", "2020-01-01", "10834-0", "50.000000000000001", "g/L", "numeric"]
        )
    build(tmp_path, tmp_path)
    with duckdb.connect(str(tmp_path / "clinical.duckdb"), read_only=True) as c:
        assert c.execute(
            "select result from observations where code='10834-0'"
        ).fetchone()[0] == Decimal("5.0000000000000001")
        assert len(cohorts(c, Query(lab="10834-0", threshold=5))[-1][1]) == 1
