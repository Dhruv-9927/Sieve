from chain import Chain
import pytest, sqlite3


def test_private_chain(tmp_path):
    (tmp_path / "secret.key").write_bytes(b"x" * 32)
    chain = Chain(tmp_path)
    first = chain.append("query", {"private": "marker"})
    chain.append("audit", {"passed": True})
    assert chain.status()["blocks"][0]["previous"] == first
    assert b"marker" not in chain.path.read_bytes()
    with sqlite3.connect(chain.path) as db:
        db.execute("update blocks set kind='changed' where height=1")
    with pytest.raises(ValueError):
        chain.status()
