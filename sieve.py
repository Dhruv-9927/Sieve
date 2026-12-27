import argparse, json
from source_csv import InputFailure
from pathlib import Path
from pipeline import build
from assurance import lab, invariants
from api import create


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "action",
        choices=["run", "serve", "test-safety", "invariants", "canary", "judge"],
    )
    p.add_argument("--data-dir", type=Path)
    p.add_argument("--home", type=Path, default=Path(".sieve"))
    p.add_argument("--port", type=int, default=8787)
    p.add_argument("--browser", action="store_true")
    p.add_argument("--archive", type=Path)
    p.add_argument(
        "--strict",
        action="store_true",
        help="Enforce persistent cross-query privacy on the server",
    )
    a = p.parse_args()
    if a.action in ("run", "invariants", "canary", "judge") and not a.data_dir:
        p.error("--data-dir required")
    if a.action == "judge":
        from judge import judge

        if judge(a.data_dir, a.home, a.archive, a.browser)["status"] != "Passed":
            raise SystemExit(1)
        return
    if a.action == "canary":
        from canary import audit_copy

        report = audit_copy(a.data_dir, a.home, a.browser)
        print(report)
        if report["leaks"] or not report["positiveControl"]:
            raise SystemExit(1)
        return
    if a.action == "run":
        meta = build(a.data_dir, a.home)
        import sys

        print(
            "Operator counts in state directory / operator / "
            + meta["version"]
            + ".json",
            file=sys.stderr,
        )

        from fastapi.testclient import TestClient

        print(TestClient(create(a.home)).get("/api/overview").text)
    elif a.action == "serve":
        import uvicorn

        uvicorn.run(
            create(a.home, strict=a.strict),
            host="127.0.0.1",
            port=a.port,
            access_log=False,
        )
    elif a.action == "test-safety":
        data = lab()
        (a.home).mkdir(exist_ok=True)
        (a.home / "audit.json").write_text(json.dumps(data))
        print(json.dumps(data))
        if not all(row["passed"] for row in data["checks"]):
            raise SystemExit(1)
    elif not all(r["passed"] for r in invariants(a.data_dir, a.home)):
        raise SystemExit(1)


if __name__ == "__main__":
    try:
        main()
    except InputFailure as error:
        raise SystemExit(f"{error.source}.csv - {error.reason}") from None
    except Exception as error:
        # Never print raw exception text, which can contain CSV cells and paths.
        category = type(error).__name__
        source = "clinical.duckdb"
        if error.args == ("verification mismatch",):
            source = "patients.csv, medications.csv, conditions.csv, observations.csv"
            category = "SQL and raw CSV cohort mismatch"
        elif error.args == ("Audit input differs from published version",):
            category = "audit source fingerprint mismatch"
        elif category == "CalledProcessError":
            source = "operator report"
            category = "unable to restrict directory permissions"
        elif category == "BadZipFile":
            source = "organizer archive"
        elif getattr(error, "filename", None):
            filename = Path(error.filename).name
            from raw import FILES

            source = (
                filename
                if filename
                in {n + ".csv" for n in FILES} | {"clinical.duckdb", "secret.key"}
                else "workspace file"
            )
        raise SystemExit(f"{source} - {category}") from None
