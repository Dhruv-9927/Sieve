import argparse, json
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
        build(a.data_dir, a.home)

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
    except Exception:
        raise SystemExit(
            "Operation stopped safely. Check schema, input files, verification and local access."
        ) from None
