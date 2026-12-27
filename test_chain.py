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


def test_checkpoint(tmp_path):
    from checkpoint import checkpoint
    import json
    from unittest.mock import Mock
    from pathlib import Path

    (tmp_path / "secret.key").write_bytes(b"x" * 32)
    Chain(tmp_path).append("Research request", {"sample": "hidden"})
    s3 = Mock()
    doc = checkpoint(tmp_path, "test", s3)
    assert set(doc) == {"head", "height"}
    assert json.loads(s3.put_object.call_args.kwargs["Body"]) == doc
    if Path("infra/checkpoints.json").exists():
        props = json.loads(Path("infra/checkpoints.json").read_text())["Resources"][
            "Witness"
        ]["Properties"]
        assert all(props["PublicAccessBlockConfiguration"].values())
