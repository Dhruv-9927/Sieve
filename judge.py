"""One-command evaluation with independently reproducible evidence."""

from pathlib import Path
import hashlib, json, zipfile
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from pipeline import build
from api import create
from assurance import lab, invariants
from canary import audit_copy
from chain import Chain
from raw import FILES


def compare(root, archive):
    if not archive:
        return "Unverified"
    with zipfile.ZipFile(archive) as z:
        for name in FILES:
            path = root / (name + ".csv")
            matches = [f for f in z.infolist() if Path(f.filename).name == path.name]
            if len(matches) != 1 or matches[0].file_size != path.stat().st_size:
                return "Different"
            with path.open("rb") as local, z.open(matches[0]) as member:
                if (
                    hashlib.file_digest(local, "sha256").digest()
                    != hashlib.file_digest(member, "sha256").digest()
                ):
                    return "Different"
    return "Identical"


def judge(root, home, archive=None, browser=False):
    print("1/5  Source and schema", flush=True)
    source = compare(root, archive)
    if source == "Different":
        raise SystemExit("Archive differs. No publication.")
    meta = build(root, home)
    print("2/5  Independent membership verified", flush=True)
    with TestClient(create(home)) as client:
        overview = client.get("/api/overview").json()
        primary = overview["primary"]
    print("3/5  Synthetic safety suite", flush=True)
    safety = lab()
    (home / "audit.json").write_text(json.dumps(safety))
    print("4/5  Full-copy audit", flush=True)
    scan = audit_copy(root, home, browser)
    print("5/5  Transformed input copies", flush=True)
    proof = invariants(root, home)
    checks = safety["checks"] + proof
    ok = (
        all(r["passed"] for r in checks)
        and not scan["leaks"]
        and scan["positiveControl"]
        and meta["verified"]
    )
    report = dict(
        status="Passed" if ok else "Review",
        archive=source,
        version=meta["version"],
        pipeline="2.0",
        created=datetime.now(timezone.utc).isoformat(),
        files=overview["files"],
        primary=primary,
        minimum=overview["minimum"],
        checks=checks,
        canary=scan,
        blocked=safety["blocked"],
        attempts=safety["attempts"],
        shifted=meta["shifted"],
    )
    report["block"] = Chain(home).append("Dataset evaluation", report)
    path = home / ("certificate-" + meta["version"] + ".json")
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(report, indent=2))
    tmp.replace(path)
    print(
        report["status"],
        "| Eligible patients",
        primary.get("count") if primary.get("count") is not None else "withheld",
        "| Archive",
        source,
        "| Certificate",
        path.name,
    )
    return report
