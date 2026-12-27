import pytest, duckdb
from assurance import plant
from pipeline import build, baseline
from test_pipeline import append


@pytest.mark.parametrize(
    "when,code,expected",
    [
        ("1999-01-01", "", 20),
        ("1979-01-01", "123", 21),
        ("1999-02-30", "123", 21),
        ("1999-12-31", "123", 20),
    ],
)
def test_earliest(tmp_path, when, code, expected):
    plant(tmp_path)
    append(tmp_path, "medications", ["test1", when, code, "Novel / MeTfOrMiN XR", ""])
    build(tmp_path, tmp_path)
    with duckdb.connect(str(tmp_path / "clinical.duckdb"), read_only=True) as c:
        assert len(baseline(c)) == expected
