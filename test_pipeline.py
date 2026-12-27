import csv
import duckdb, pytest
from fastapi.testclient import TestClient
from pipeline import build, baseline, token_fn
from assurance import plant, lab
from canary import audit_copy
from api import create
from research import Query, cohorts
from raw import reference


def append(root, name, row):
    with (root / (name + ".csv")).open("a", newline="") as f:
        csv.writer(f).writerow(row)


def test_original_dates(tmp_path):
    plant(tmp_path)
    for suffix, birth in [
        ("adult", "1982-01-01"),
        ("minor", "1982-01-02"),
        ("same", "1982-01-01"),
        ("early", "1982-01-01"),
        ("leap", "1980-02-29"),
    ]:
        append(tmp_path, "patients", [suffix, birth, "", "", "", ""])
        append(tmp_path, "conditions", [suffix, "2024-01-01", "44054006", ""])
        append(
            tmp_path,
            "medications",
            [
                suffix,
                "2000-01-01T23:55:00-08:00",
                "901",
                "Novel / mEtFoRmIn XR",
                "1999-12-31",
            ],
        )
        append(
            tmp_path,
            "observations",
            [
                suffix,
                "2000-01-01T23:59:00-08:00"
                if suffix == "same"
                else "2000-01-02T00:01:00+08:00",
                "4548-4",
                5.71,
                "%",
                "numeric",
            ],
        )
    append(tmp_path, "medications", ["early", "1999-12-31", "902", "metformin", ""])
    append(tmp_path, "medications", ["leap", "1998-02-28", "903", "metformin", ""])
    append(
        tmp_path, "observations", ["adult", "2000-02-01", "4548-4", 6, "%", "numeric"]
    )
    build(tmp_path, tmp_path)
    key = token_fn((tmp_path / "secret.key").read_bytes())
    with duckdb.connect(str(tmp_path / "clinical.duckdb"), read_only=True) as c:
        group = baseline(c)
        assert group == reference(tmp_path, key)
        assert key("adult") in group
        for k in ["minor", "same", "early", "leap"]:
            assert key(k) not in group
        for table in ["conditions", "observations", "medications"]:
            assert (
                c.execute(
                    "select count(*) from " + table + " where age_at is null"
                ).fetchone()[0]
                == 0
            )
        assert key("adult") in cohorts(c, Query(at="diagnosis", age=40))[-1][1]
        assert key("adult") not in cohorts(c, Query(at="medication", age=40))[-1][1]
        assert (
            c.execute(
                "select min(stop_at-day_at) from medications where p=?", [key("adult")]
            ).fetchone()[0]
            == -1
        )


def test_safe_failure(tmp_path):
    plant(tmp_path)
    build(tmp_path, tmp_path)
    db = tmp_path / "clinical.duckdb"
    old = db.read_bytes()
    (tmp_path / "observations.csv").write_text("unexpected,columns\n1,2\n")
    with pytest.raises(ValueError):
        build(tmp_path, tmp_path)
    assert db.read_bytes() == old


def test_safety():
    result = lab()
    assert all(test["passed"] for test in result["checks"])
    assert result["blocked"] == result["attempts"]
    assert not result["leaks"]


def test_copy(tmp_path):
    plant(tmp_path)
    build(tmp_path, tmp_path)
    report = audit_copy(tmp_path, tmp_path)
    assert report["positiveControl"] and not report["leaks"]


def test_repeatable(tmp_path):
    plant(tmp_path)
    build(tmp_path, tmp_path)
    with TestClient(create(tmp_path, strict=True)) as t:
        assert t.post("/api/query", json={}).json()["count"] == 21
        assert (
            t.post("/api/query", json={**Query().model_dump(), "window": 30}).json()[
                "count"
            ]
            is None
        )
        assert t.post("/api/query", json={"threshold": 5.71}).status_code == 422
        assert t.get("/api/overview").json()["primary"]["verified"]
    build(tmp_path, tmp_path, False)
    with TestClient(create(tmp_path, strict=True)) as t:
        assert (
            t.post("/api/query", json={**Query().model_dump(), "window": 90}).json()[
                "count"
            ]
            is None
        )
        assert t.post("/api/query", json={}).json()["count"] == 21


def test_reports_bound_to_input(tmp_path):
    from pipeline import audit_version

    plant(tmp_path)
    build(tmp_path, tmp_path)
    version = audit_version(tmp_path, tmp_path)
    (tmp_path / f"invariants-{version}.json").write_text('[{"passed":true}]')
    with TestClient(create(tmp_path, strict=True)) as t:
        assert t.get("/api/impact").json()
    append(tmp_path, "conditions", ["test1", "2024-01-01", "111", ""])
    with pytest.raises(ValueError):
        audit_version(tmp_path, tmp_path)
    build(tmp_path, tmp_path)
    with TestClient(create(tmp_path, strict=True)) as t:
        assert t.get("/api/impact").json() == []
