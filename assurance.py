"""Isolated synthetic probes and full-input invariance runs."""

import json, csv, tempfile, secrets
from pathlib import Path
import duckdb
from raw import FILES
from pipeline import build, baseline, ingest, audit_version
from research import Guard, Query, cohorts


def plant(folder):
    markers = ["SIEVE_CANARY_" + secrets.token_hex(8) for _ in range(5)]
    for name, required in FILES.items():
        fields = (
            required.split()
            + dict(
                patients=["first", "last", "ssn", "address"],
                conditions=["stop"],
                medications=["stop"],
                observations=["type"],
            )[name]
        )
        with (folder / (name + ".csv")).open("w", newline="") as stream:
            out = csv.writer(stream)
            out.writerow(fields)
            for i in range(41):
                p = markers[0] if not i else "test" + str(i)
                if name == "patients":
                    out.writerow([p, "1982-01-01", *markers[1:]])
                elif name == "conditions":
                    out.writerow([p, "2024-01-01", "44054006", ""])
                elif name == "medications":
                    out.writerow(
                        [
                            p,
                            "2000-01-01",
                            "111",
                            "Other / MeTFORMIN HCl 500 MG",
                            "1999-01-01",
                        ]
                    )
                else:
                    out.writerow([p, "2000-01-01", "4548-4", 9, "%", "numeric"])
                    out.writerow(
                        [
                            p,
                            "2001-03-01" if not i else "2000-01-02",
                            "4548-4",
                            8 if i == 0 else 7 if i <= 20 else 5.7,
                            "%",
                            "numeric",
                        ]
                    )
            if name == "observations":
                out.writerows(
                    [
                        [markers[0], d, "4548-4", v, u, "numeric"]
                        for d, v, u in [
                            ("2020-02-30", 7, "%"),
                            ("2020-02-28", 7, "kg"),
                            ("2020-02-28", "bad", "%"),
                        ]
                    ]
                )
                out.writerow(["absent", "2000-01-02", "4548-4", 8, "%", "numeric"])
                out.writerow([markers[0], "2001-03-01", "4548-4", 8, "%", "numeric"])
    return markers


def lab():
    from api import create
    from fastapi.testclient import TestClient
    from contextlib import redirect_stdout, redirect_stderr
    from io import StringIO

    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        markers = plant(home)
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            meta = build(home, home)
            checks = []

            examples = {
                "Invalid Date": ("DATE-02", "2020-02-30", "Reject impossible date"),
                "Unsupported Unit": (
                    "LAB-03",
                    "HbA1c 7 kg",
                    "Quarantine unit mismatch",
                ),
                "Unknown Patient": (
                    "REF-01",
                    "No matching subject",
                    "Reject unmatched event",
                ),
                "Invalid Number": ("LAB-01", "HbA1c = bad", "Reject invalid value"),
                "Duplicate": (
                    "DUP-01",
                    "Second identical lab row",
                    "Remove exact repeat",
                ),
            }

            def check(label, passed):
                checks.append(dict(label=label, passed=bool(passed)))

            rules = meta["files"]["observations"]["rules"]
            for reason in [
                "invalid date",
                "unsupported unit",
                "unknown patient",
                "invalid number",
                "duplicate",
            ]:
                import time

                start = time.perf_counter_ns()
                check(reason.title(), rules.get(reason) == 1)
                rule, example, expected = examples[reason.title()]
                checks[-1].update(
                    rule=rule,
                    example=example,
                    expected=expected,
                    actual=rules.get(reason, 0),
                    validationMicros=round((time.perf_counter_ns() - start) / 1000, 2),
                )
            check(
                "Reversed stop retained", meta["files"]["medications"]["accepted"] == 41
            )
            with duckdb.connect(str(home / "clinical.duckdb"), read_only=True) as c:
                check("Boundary dates and strict threshold", len(baseline(c)) == 21)
                # Synthetic contrasts show why two inequalities must be strict.
                variations = []
                for label, op, compare in [
                    ("As specified", ">", ">"),
                    ("Include same-day tests", ">=", ">"),
                    ("Include exact threshold", ">", ">="),
                ]:
                    n = c.execute(f"""select count(distinct p) from observations join medications using(p)
                      where observations.code='4548-4' and observations.day_at {op} medications.day_at
                      and result {compare} 5.7""").fetchone()[0]
                    variations.append(dict(label=label, count=n))
                check(
                    "Strict versus inclusive controls",
                    [v["count"] for v in variations] == [21, 41, 41],
                )
                surfaces = [output.getvalue()]
                for (name,) in c.execute("show tables").fetchall():
                    surfaces.append(str(c.execute("select * from " + name).fetchall()))
                # Sweep only planted fixtures through the same release policy.
                guard = Guard(cohorts(c, Query())[0][1], strict=True)
                attempts = blocked = 0
                for val in [5.7, 6, 6.5, 7, 7.5, 8, 8.5]:
                    group = cohorts(c, Query(threshold=val))[-1][1]
                    if len(group) < 10:
                        attempts += 1
                        blocked += guard.release(group) is None
                    else:
                        guard.release(group)
                u = set(range(41))
                g = Guard(u, strict=True)
                g.release(set(range(21)))
                for size in [20, 40, 22, 1, 9]:
                    attempts += 1
                    blocked += g.release(set(range(size))) is None
                check("Small and complementary cohorts", blocked == attempts)
            with TestClient(create(home, True, strict=True)) as client:
                for route in [
                    "overview",
                    "catalog",
                    "receipts",
                    "assurance",
                    "sensitivity",
                    "impact",
                    "health",
                ]:
                    response = client.get("/api/" + route)
                    response.raise_for_status()
                    surfaces.append(response.text)
                for payload in [
                    {},
                    {"threshold": 7},
                    {"patient": markers[0]},
                    {"age": 19},
                    {"threshold": 5.71},
                ]:
                    response = client.post(
                        "/api/query",
                        json=({**Query().model_dump(), **payload} if payload else {}),
                    )
                    surfaces.append(response.text)
                    if "threshold" in payload and payload["threshold"] == 7:
                        check(
                            "Single patient suppressed",
                            response.json()["count"] is None,
                        )
                    if payload and payload != {"threshold": 7}:
                        check(
                            "Blocked field or step · " + next(iter(payload)),
                            response.status_code == 422,
                        )
                # Each requested group has 20 members. Compared with the
                # primary 21, its complement is the synthetic marker alone.
                for days in (30, 90, 180, 365):
                    reply = client.post(
                        "/api/query", json={**Query().model_dump(), "window": days}
                    )
                    surfaces.append(reply.text)
                    attempts += 1
                    blocked += (
                        reply.status_code == 200
                        and reply.json()["status"] == "suppressed"
                    )
                check(
                    "Paired API requests protect planted patient", attempts == blocked
                )
                rid = client.get("/api/receipts").json()[0]["id"]
                surfaces.append(client.get("/api/receipts/" + rid).text)
        surfaces.append(output.getvalue())
        for f in home.iterdir():
            if f.suffix in (".json", ".duckdb"):
                surfaces.append(f.read_bytes().decode("latin1"))
        leaks = sum(any(m in s for s in surfaces) for m in markers)
        check("Canary identifier scan", leaks == 0)
        return dict(
            checks=checks,
            attempts=attempts,
            blocked=blocked,
            leaks=leaks,
            variations=variations,
            markers=len(markers),
            surfaces=len(surfaces),
        )


def invariants(root, home):
    version = audit_version(root, home)
    key = (home / "secret.key").read_bytes()
    with duckdb.connect(str(home / "clinical.duckdb"), read_only=True) as c:
        expected = baseline(c)
    checks = []
    for variation in [
        "Shuffled rows",
        "Exact duplicates",
        "Reassigned IDs",
        "Case and date formats",
        "Reordered columns",
        "Unshifted dates",
    ]:
        with tempfile.TemporaryDirectory() as tmp, duckdb.connect() as c:
            c.execute("set enable_progress_bar=false")
            for name in FILES:
                fields = "*"
                suffix = ""
                if variation == "Shuffled rows":
                    suffix = "order by random()"
                if variation == "Exact duplicates":
                    suffix = "union all (select * from original limit 25)"
                if variation == "Reassigned IDs":
                    col = "id" if name == "patients" else "patient"
                    fields = f"* replace (sha256({col}) as {col})"
                if variation == "Case and date formats":
                    col = dict(patients="birthdate", observations="date").get(
                        name, "start"
                    )
                    change = (
                        ",upper(description) as description"
                        if name == "medications"
                        else ""
                    )
                    fields = f"* replace (left({col},10) as {col}{change})"
                from source_csv import prepared

                with prepared(root / (name + ".csv"), name) as (src, numbered, _, _):
                    projection = "* exclude(seq)" if numbered else "*"
                    c.execute(
                        f"create or replace temp table original as select {projection} from read_csv(?,all_varchar=true,header=true)",
                        [str(src)],
                    )
                if variation == "Reordered columns":
                    fields = ",".join(
                        '"' + r[0].replace('"', '""') + '"'
                        for r in c.execute("describe original").fetchall()[::-1]
                    )
                c.execute(
                    f"copy (select {fields} from original {suffix}) to ? (format csv,header)",
                    [str(Path(tmp) / (name + ".csv"))],
                )
                c.execute("drop table original")
            ingest(Path(tmp), c, key, variation != "Unshifted dates")
            actual = baseline(c)
            checks.append(
                dict(
                    label=variation,
                    passed=len(actual) == len(expected)
                    if variation == "Reassigned IDs"
                    else actual == expected,
                )
            )
            print(variation, checks[-1]["passed"], flush=True)
            path = home / f"invariants-{version}.json"
            tmpfile = path.with_suffix(".tmp")
            tmpfile.write_text(json.dumps(checks))
            tmpfile.replace(path)
    return checks
