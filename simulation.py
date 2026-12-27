"""Isolated, bounded teaching examples. No access to clinical storage."""

from datetime import date
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from normalize import ingredients
import asyncio, json, random, statistics, math
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

router = APIRouter(prefix="/api/simulation")


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    born: date
    start: date
    diagnosis: date | None
    tested: date
    drug: str = Field(max_length=90)
    value: float = Field(ge=0, le=100, allow_inf_nan=False)


@router.post("/timeline")
def timeline(x: Scenario):
    age = (
        x.start.year
        - x.born.year
        - ((x.start.month, x.start.day) < (x.born.month, x.born.day))
    )
    checks = {
        "Metformin ingredient": "metformin" in ingredients(x.drug),
        "At least 18 at initiation": age >= 18,
        "Diabetes recorded": x.diagnosis is not None and x.diagnosis >= x.born,
        "Lab on a later day": x.tested > x.start,
        "Strictly above 5.7%": x.value > 5.7,
    }
    return dict(
        age=age,
        gap=(x.tested - x.start).days,
        checks=checks,
        included=all(checks.values()),
    )


def stream_sample(i):
    # Fictional operational workload, in hourly buckets. No clinical inference.
    rng = random.Random(i + 756)
    return max(
        0, round(18 + 10 * math.sin(2 * math.pi * (i - 7) / 24) + rng.gauss(0, 2))
    )


def forecast(i):
    # k-nearest neighbors over circular clock distance and the prior hour's load.
    def vector(j):
        return (
            math.cos(j * math.pi / 12),
            math.sin(j * math.pi / 12),
            stream_sample(j - 1) / 24,
        )

    features = vector(i)
    neighbors = sorted(
        range(i - 24 * 14, i), key=lambda j: math.dist(features, vector(j))
    )[:9]
    return round(statistics.mean(stream_sample(k) for k in neighbors), 1)


@router.get("/forecast")
def evaluation():
    actual = [stream_sample(i) for i in range(336, 384)]
    predicted = [forecast(i) for i in range(336, 384)]
    return dict(
        mae=round(statistics.mean(abs(y - z) for y, z in zip(actual, predicted)), 2),
        baseline=round(
            statistics.mean(
                abs(stream_sample(i) - stream_sample(i - 1)) for i in range(336, 384)
            ),
            2,
        ),
        hours=48,
        series=[
            dict(hour=i, actual=y, predicted=z)
            for i, (y, z) in enumerate(zip(actual, predicted))
        ],
    )


# Accept only a pre-approved, identifier-free mock FHIR Observation subset.
class Coding(BaseModel, extra="forbid"):
    system: Literal["http://loinc.org"]
    code: Literal["4548-4"]


class Code(BaseModel, extra="forbid"):
    coding: list[Coding] = Field(min_length=1, max_length=1)


class Quantity(BaseModel, extra="forbid"):
    value: float = Field(ge=0, le=100, allow_inf_nan=False)
    unit: Literal["%"]


class MockObservation(BaseModel, extra="forbid"):
    resourceType: Literal["Observation"]
    status: Literal["final"]
    code: Code
    valueQuantity: Quantity


class DemoEnvelope(BaseModel, extra="forbid"):
    simulation: Literal["SIEVE-SYNTHETIC"]
    observation: MockObservation


@router.post("/hospital")
async def receive(item: DemoEnvelope, request: Request):
    value = item.observation.valueQuantity.value
    for channel in request.app.state.channels.copy():
        if not channel.full():
            channel.put_nowait(value)
    return {"accepted": True}


@router.get("/events")
async def events(request: Request):
    async def feed():
        channel = asyncio.Queue(maxsize=16)
        request.app.state.channels.add(channel)
        i = 384
        try:
            while True:
                try:
                    value = await asyncio.wait_for(channel.get(), timeout=2)
                    msg = dict(source="Synthetic adapter", value=value)
                except asyncio.TimeoutError:
                    msg = dict(
                        source="Replay",
                        hour=i % 24,
                        load=stream_sample(i),
                        prediction=forecast(i + 1),
                    )
                    i += 1
                yield "data: " + json.dumps(msg) + "\n\n"
        finally:
            request.app.state.channels.discard(channel)

    return StreamingResponse(feed(), media_type="text/event-stream")
