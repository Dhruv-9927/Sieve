from assurance import plant
from pipeline import build, baseline
from raw import rows
import duckdb, pytest


@pytest.mark.parametrize(
    "name", ["patients", "medications", "conditions", "observations"]
)
def test_blank_and_short(tmp_path, name):
    plant(tmp_path)
    file = tmp_path / (name + ".csv")
    n = sum(1 for _ in rows(tmp_path, name))
    with file.open("a", newline="") as f:
        f.write("\r\nshort,marker\r\n\r\nextra," + "x," * 30 + "x\r\n\n")
    meta = build(tmp_path, tmp_path)
    report = meta["files"][name]
    assert report["total"] == n + 2
    assert report["rules"]["truncated row"] == report["rules"]["extra fields"] == 1
    assert report["profile"]["Blank lines ignored"] == 3
    with duckdb.connect(str(tmp_path / "clinical.duckdb"), read_only=True) as c:
        assert len(baseline(c)) == 21
        assert (
            c.execute(
                "select ordinal from ledger where src=? and reason='truncated row'",
                [name],
            ).fetchone()[0]
            == n + 2
        )
