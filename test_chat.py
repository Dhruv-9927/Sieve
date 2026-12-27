import assistant_service as ai
import pytest


@pytest.mark.parametrize(
    "phrase,topic",
    [
        ("how many patients qualify", "cohort"),
        ("why withheld", "privacy"),
        ("rejected rows", "quality"),
        ("canary tests", "verification"),
        ("date shifting", "dates"),
    ],
)
def test_offline(phrase, topic, monkeypatch):
    monkeypatch.delenv("SIEVE_MODEL_URL", raising=False)
    assert ai.classify(phrase)[0] == topic


def test_external(monkeypatch):
    monkeypatch.setenv("SIEVE_MODEL_URL", "http://127.0.0.1:9090/v1/chat/completions")

    def mock(url, json, timeout):
        assert "privateMarker" not in str(json)
        return ai.httpx.Response(
            200, json={"choices": [{"message": {"content": "quality"}}]}
        )

    monkeypatch.setattr(ai.httpx, "post", mock)
    assert ai.classify("privateMarker count") == ("quality", "External classifier")
