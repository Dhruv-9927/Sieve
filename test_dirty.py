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


def test_operator_only(tmp_path):
    import json
    from fastapi.testclient import TestClient
    from api import create

    plant(tmp_path)
    f = tmp_path / "patients.csv"
    with f.open("a") as s:
        s.write("invalid,2020-02-31,secretmarker,x,x,x\n")
    m = build(tmp_path, tmp_path)
    report = tmp_path / "operator" / (m["version"] + ".json")
    assert "secretmarker" not in report.read_text()
    stats = json.loads(report.read_text())["files"]["patients"]
    assert (
        stats["total"] == 42
        and stats["rejected"] == stats["rules"]["invalid date"] == 1
    )
    with TestClient(create(tmp_path)) as api:
        assert api.get("/api/overview").json()["files"]["patients"]["rejected"] is None
        assert (
            api.get("/api/overview").json()["files"]["patients"]["profile"][
                "Dates standardized"
            ]
            is None
        )
        assert api.get("/operator/" + report.name).status_code == 404


def test_cli_diagnostics(tmp_path):
    import sys, subprocess

    plant(tmp_path)
    (tmp_path / "observations.csv").write_text("not,valid,secretmarker\n")
    r = subprocess.run(
        [
            sys.executable,
            "sieve.py",
            "run",
            "--home",
            str(tmp_path),
            "--data-dir",
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
    )
    assert (
        r.returncode
        and "observations.csv" in r.stderr
        and "header" in r.stderr
        and "secretmarker" not in r.stderr
    )
