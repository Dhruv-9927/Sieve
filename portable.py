"""Export an offline Q&A page from approved summaries only."""

import json
from pathlib import Path
from fastapi.testclient import TestClient
from api import create
from assistant_service import TOPICS, answer


def export(home=Path(".sieve")):
    with TestClient(create(home)) as client:
        overview = client.get("/api/overview").json()
        audit = client.get("/api/assurance").json()
    examples = [
        "how many patients",
        "rejected rows",
        "privacy withheld",
        "canary tests",
        "date shifting",
        "help",
    ]
    replies = {
        topic: answer(prompt, overview, audit)["message"]
        for topic, prompt in zip(TOPICS, examples)
    }

    def data(value):
        return json.dumps(value).replace("<", "\\u003c")

    html = Path("guide-template.html").read_text(encoding="utf8")
    return (
        html.replace("STUDY_DATE", overview["created"][:10])
        .replace("TOPIC_JSON", data(TOPICS))
        .replace("REPLY_JSON", data(replies))
    )


if __name__ == "__main__":
    Path("Sieve-offline.html").write_text(export(), encoding="utf8")
