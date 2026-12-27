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


def test_safe_categorical(tmp_path):
    plant(tmp_path)
    for result in ("Yes", "Sensitive free text"):
        append(
            tmp_path,
            "observations",
            ["test1", "2021-01-01", "123-4", result, "", "text"],
        )
    build(tmp_path, tmp_path)
    with duckdb.connect(str(tmp_path / "clinical.duckdb"), read_only=True) as c:
        assert c.execute(
            "select distinct category from observations where category is not null"
        ).fetchall() == [("yes",)]
        assert c.execute("select count(*) from quarantine").fetchone()[0] == 1


def test_custom_scope(tmp_path):
    from api import create
    from fastapi.testclient import TestClient

    plant(tmp_path)
    append(tmp_path, "conditions", ["test1", "2010-01-01", "999999", ""])
    for i in range(1, 21):
        append(
            tmp_path,
            "observations",
            ["test" + str(i), "2021-01-01", "123-4", "yes", "", "text"],
        )
    build(tmp_path, tmp_path)
    payload = {"lab": "123-4", "category": "yes"}
    with TestClient(create(tmp_path)) as client:
        assert not client.get("/api/overview").json()["strict"]
        assert client.post("/api/query", json=payload).json()["count"] == 20
        client.get("/api/sensitivity").raise_for_status()
        assert client.post("/api/query", json=payload).json()["count"] == 20
    with TestClient(create(tmp_path)) as client:
        assert client.post("/api/query", json=payload).json()["count"] == 20
    with TestClient(create(tmp_path, strict=True)) as t:
        assert "999999" not in t.get("/api/catalog").text
        assert t.get("/api/research/primary").json()["count"] == 21
        assert (
            t.post("/api/query", json={"diagnosis": "44054006"}).json()["count"] == 41
        )
        assert t.post("/api/query", json={"drug": "metformin"}).json()["count"] == 41
        assert t.post("/api/query", json={"lab": "4548-4"}).status_code == 422
        assert (
            t.post("/api/query", json={"lab": "123-4", "category": "yes"}).json()[
                "count"
            ]
            is None
        )


def test_browser_scan(tmp_path):
    import os

    if not os.getenv("SIEVE_BROWSER_TEST"):
        pytest.skip("Optional browser test")
    from canary import audit_copy

    plant(tmp_path)
    build(tmp_path, tmp_path)
    report = audit_copy(tmp_path, tmp_path, True)
    assert report["scannerControl"] and not report["leaks"]
