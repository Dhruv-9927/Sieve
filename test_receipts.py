"""A saved release must never be used as a calculation cache."""

import json
from fastapi.testclient import TestClient
import pytest
from api import create
from assurance import plant
from pipeline import build
import research


@pytest.mark.parametrize("strict", [False, True])
def test_same_files_new_rules(tmp_path, monkeypatch, strict):
    plant(tmp_path)
    before = build(tmp_path, tmp_path)
    with TestClient(create(tmp_path, strict=strict)) as client:
        old = client.get("/api/research/primary").json()
        assert old["count"] == 21
    after = build(tmp_path, tmp_path)
    assert before["version"] == after["version"]
    # Model a changed predicate on the same data. The new qualifying group
    # is a subset of the previously released one, differing by one patient.
    original = research.cohorts

    def revised(c, query):
        stages = original(c, query)
        stages[-1][1].pop()
        return stages

    monkeypatch.setattr(research, "cohorts", revised)
    with TestClient(create(tmp_path, strict=strict)) as client:
        current = client.get("/api/overview").json()["primary"]
        assert current["count"] == (None if strict else 20)
        assert client.get("/api/research/primary").json() == current
        assert client.post("/api/query", json={}).json() == current
        assert (
            client.post("/api/query", json=old["query"]).json()["count"]
            == current["count"]
        )
        assert client.get("/api/receipts/" + old["id"]).status_code == 404
    history = next(tmp_path.glob(("population-" if strict else "standard-") + "*.json"))
    assert old in json.loads(history.read_text())["receipts"]


def test_restart_and_legacy_receipts(tmp_path):
    plant(tmp_path)
    build(tmp_path, tmp_path)
    with TestClient(create(tmp_path)) as client:
        original = client.get("/api/research/primary").json()
    with TestClient(create(tmp_path)) as client:
        assert client.get("/api/receipts").json() == [original]
        assert client.get("/api/research/primary").json() == original
    history = next(tmp_path.glob("standard-*.json"))
    saved = json.loads(history.read_text())
    saved["receipts"][0].pop("build", None)
    saved["receipts"][0].update(count=99, id="legacy")
    history.write_text(json.dumps(saved))
    with TestClient(create(tmp_path)) as client:
        assert client.get("/api/research/primary").json()["count"] == 21
        assert client.get("/api/receipts/legacy").status_code == 404
