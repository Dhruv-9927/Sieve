"""Independent streaming reference over original CSV records."""

import csv, re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

FILES = dict(
    patients="id birthdate",
    conditions="patient start code",
    medications="patient start code description",
    observations="patient date code value units",
)


def rows(root, name):
    with (root / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        keys = [k.lower() for k in next(reader)]
        if len(set(keys)) != len(keys) or not set(FILES[name].split()) <= set(keys):
            raise ValueError(name + " schema")
        for row in reader:
            if not row or len(row) != len(keys):
                # Ingestion accounts for malformed records in its protected ledger.
                continue
            yield dict(zip(keys, row))


def day(value):
    try:
        datetime.fromisoformat(value)
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def reference(root, token):
    births = {}
    for r in rows(root, "patients"):
        if r["id"] and (birth := day(r["birthdate"])):
            if births.setdefault(r["id"], birth) != birth:
                raise ValueError("conflicting birth dates")
    diabetes = {
        r["patient"]
        for r in rows(root, "conditions")
        if r["code"] == "44054006"
        and r["patient"] in births
        and (event := day(r["start"]))
        and event >= births[r["patient"]]
    }
    first = {}
    for r in rows(root, "medications"):
        p = r["patient"]
        if (
            p in births
            and p in diabetes
            and (not r["code"] or re.fullmatch("[0-9A-Za-z.-]{1,32}", r["code"]))
            and re.search(r"\b(?:metformin|janumet)\b", r["description"], re.I)
            and (d := day(r["start"]))
            and d >= births[p]
        ):
            first[p] = min(d, first.get(p, d))
    good = set()
    for r in rows(root, "observations"):
        p = r["patient"]
        if (
            p not in first
            or r["code"] != "4548-4"
            or r["units"].strip().lower() not in ("%", "percent")
        ):
            continue
        d = day(r["date"])
        start = first[p]
        b = births[p]
        years = start.year - b.year - ((start.month, start.day) < (b.month, b.day))
        try:
            value = Decimal(r["value"])
            if (
                years >= 18
                and d
                and d > start
                and value.is_finite()
                and value > Decimal("5.7")
            ):
                good.add(token(p))
        except InvalidOperation:
            pass
    return good
