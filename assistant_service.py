"""Keyless intent router with grounded replies and optional external classification."""

import os, re, math, json
from collections import Counter
import httpx
from pydantic import BaseModel, ConfigDict, Field

TOPICS = {
    "cohort": "how many patients metformin research question cohort eligible total answer count diabetes result study criteria",
    "quality": "duplicates rejected data quality normalization rows discarded observations quarantine removed incompatible lab units",
    "privacy": "privacy protect hidden why suppressed withhold blocked withheld private small group complement minimum threshold",
    "verification": "verification tested tests safety canary audit prove independent assurance raw verify validate verified evidence",
    "dates": "shifting shifted dates date age calendar birthday same day days timing first before after later",
    "help": "help commands features explore query new question how use dashboard filters threshold change",
}


def words(text):
    return re.findall("[a-z]+", text.lower())


TRAIN = {k: Counter(words(v)) for k, v in TOPICS.items()}
VOCAB = set().union(*TRAIN.values())


class Chat(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=350)


def classify(text):
    tokens = [s for s in words(text) if s in VOCAB]
    if not tokens:
        return "help", "Offline"
    # Only the deduplicated, approved topic vocabulary may leave this process.
    url = os.getenv("SIEVE_MODEL_URL")
    if url and (url.startswith("https://") or url.startswith("http://127.0.0.1:")):
        try:
            response = httpx.post(
                url,
                json={
                    "model": os.getenv("SIEVE_MODEL", "local"),
                    "temperature": 0,
                    "max_tokens": 8,
                    "messages": [
                        {
                            "role": "system",
                            "content": "Choose one intent. Return only one word from "
                            + ", ".join(TOPICS),
                        },
                        {"role": "user", "content": " ".join(sorted(set(tokens)))},
                    ],
                },
                timeout=2.5,
            )
            choice = response.json()["choices"][0]["message"]["content"].strip().lower()
            if choice in TOPICS:
                return choice, "External classifier"
        except (
            httpx.HTTPError,
            ValueError,
            TypeError,
            IndexError,
            KeyError,
            AttributeError,
        ):
            pass

    # Multinomial Naive Bayes with additive smoothing and uniform priors.
    def score(intent):
        counts = TRAIN[intent]
        return sum(
            math.log((counts[t] + 0.2) / (counts.total() + 0.2 * len(VOCAB)))
            for t in tokens
        )

    return max(TOPICS, key=score), "Offline classifier"


def answer(text, overview, audit):
    primary = overview["primary"]
    n = primary.get("count")
    topic, engine = classify(text)
    files = overview["files"]
    obs = files["observations"]
    blocked = audit.get("blocked")
    replies = {
        "cohort": (
            (
                f"{n} distinct patients qualify. "
                if n is not None
                else "The result is withheld. "
            )
            + "The primary study requires age 18 or older at first metformin, diabetes at any date and HbA1c above 5.7% on a later day.",
            1,
        ),
        "quality": (
            f"Observations had {obs['duplicates']:,} duplicates and {obs['rejected']:,} rejected rows. Review the rule breakdown for causes."
            if obs["duplicates"] is not None and obs["rejected"] is not None
            else "Small operational totals are withheld.",
            2,
        ),
        "privacy": (
            f"Counts below {overview['minimum']} are withheld. Sieve checks complements and intersections with past releases too, so even a larger count may be hidden.",
            3,
        ),
        "verification": (
            (
                "The independent CSV and SQL patient sets agreed. "
                if overview["verified"]
                else "Verification is incomplete. "
            )
            + (
                f"{blocked} of {audit['attempts']} synthetic probes were blocked."
                if blocked is not None
                else "Run the safety tests to see current evidence."
            ),
            4,
        ),
        "dates": (
            "Age is calculated before shifting dates. Each patient gets one offset. A lab on the prescription day is excluded, even if the test time was later.",
            2,
        ),
        "help": (
            "Ask about the primary cohort, date rules, privacy, verification or data quality. For a different threshold, draft the question in Research explorer.",
            1,
        ),
    }
    if re.search(
        r"\d|\b(my|individual|name|address|record|risk|diagnose|predict|should|recommend)\b",
        text,
        re.I,
    ):
        return dict(
            message="I can explain the verified study. Use the structured explorer for custom criteria. Individual records and clinical advice are unavailable.",
            page=1,
            engine="Local policy",
        )
    message, page = replies[topic]
    return dict(message=message, page=page, engine=engine)
