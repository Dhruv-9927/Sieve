"""Full-size audit. Input copies and planted identifiers live only in a temp directory."""

import csv, shutil, tempfile, secrets, json, logging, io
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from datetime import datetime, timezone
import duckdb
from fastapi.testclient import TestClient
from api import create
from raw import FILES
from pipeline import build, baseline, audit_version


def seed(root, folder):
    markers = ["Injected" + secrets.token_hex(9) for _ in range(7)]
    patient = markers[0]
    data = dict(
        id=patient,
        patient=patient,
        first=markers[1],
        last=markers[2],
        address=markers[3],
        ssn=markers[4],
        drivers=markers[5],
        encounter=markers[6],
        birthdate="1970-01-01",
        start="2010-01-01",
        date="2012-01-01",
        type="numeric",
        value="7.1",
        units="%",
        description="NewAgent / METFORMIN 850 MG",
    )
    for name in FILES:
        path = folder / (name + ".csv")
        shutil.copyfile(root / path.name, path)
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            header = f.readline()
            fields = next(csv.reader([header]))
        with path.open("rb+") as f:
            f.seek(-1, 2)
            if f.read(1) not in (b"\n", b"\r"):
                f.write(b"\n")
        with path.open("a", encoding="utf-8", newline="") as f:
            data["code"] = dict(conditions="44054006", observations="4548-4").get(
                name, "12345"
            )
            out = csv.writer(
                f, lineterminator="\r\n" if header.endswith("\r\n") else "\n"
            )
            out.writerow([data.get(k.lower(), "") for k in fields])
            if name == "observations":
                data["units"] = "kg"
                out.writerow([data.get(k.lower(), "") for k in fields])
    return markers


def audit_copy(root, home, browser=False):
    version = audit_version(root, home)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        markers = seed(root, folder)
        hits = set()
        scanned = 0

        def scan(text):
            nonlocal scanned
            scanned += 1
            import base64

            folded = text.casefold()
            hits.update(
                m
                for m in markers
                if m.casefold() in folded
                or base64.b64encode(m.encode()).decode() in text
            )

        scan(markers[0].swapcase())
        if not hits:
            raise ValueError("scanner failed positive control")
        hits.clear()
        scanned = 0

        output = io.StringIO()
        handler = logging.StreamHandler(output)
        logging.getLogger().addHandler(handler)
        try:
            with redirect_stdout(output), redirect_stderr(output):
                build(folder, folder)
                with duckdb.connect(
                    str(folder / "clinical.duckdb"), read_only=True
                ) as c:
                    after = len(baseline(c))
                    for (name,) in c.execute("show tables").fetchall():
                        scanned += 1
                        # Scan decompressed logical rows, including the rejection ledger.
                        pattern = "|".join(markers)
                        if c.execute(
                            "select count(*) from "
                            + name
                            + " t where regexp_matches(to_json(t),?)",
                            [pattern],
                        ).fetchone()[0]:
                            hits.add("table")
                with duckdb.connect(str(home / "clinical.duckdb"), read_only=True) as c:
                    before = len(baseline(c))
                with TestClient(create(folder, True)) as client:
                    for url in (
                        "chain",
                        "research/primary",
                        "simulation/forecast",
                        "overview",
                        "catalog",
                        "health",
                        "sensitivity",
                        "impact",
                        "assurance",
                        "receipts",
                    ):
                        response = client.get("/api/" + url)
                        response.raise_for_status()
                        scan(response.text)
                    for x in (
                        {},
                        {"patient": markers[0]},
                        {"drug": markers[1]},
                        {"threshold": 5.71},
                    ):
                        response = client.post("/api/query", json=x)
                        if response.status_code not in (200, 422):
                            raise ValueError("unexpected API status")
                        scan(response.text)
                    for r in client.get("/api/receipts").json():
                        scan(client.get("/api/receipts/" + r["id"]).text)
            if browser:
                from browser_audit import browser_scan

                browser_scan(folder, scan)
        finally:
            logging.getLogger().removeHandler(handler)
        scan(output.getvalue())
        for f in folder.rglob("*.json"):
            scan(f.read_text())
        scan((folder / "audit.sqlite3").read_bytes().decode("latin1"))
        result = dict(
            browser=browser,
            scannerControl=True,
            markers=len(markers),
            surfaces=scanned,
            leaks=len(hits),
            positiveControl=after == before + 1,
            created=datetime.now(timezone.utc).isoformat(),
        )
        (home / f"canary-{version}.json").write_text(json.dumps(result))
        return result
