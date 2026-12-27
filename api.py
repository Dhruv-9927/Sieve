import json, threading
from policy import MINIMUM
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import duckdb
from research import Query, Guard, run, catalog
from assurance import lab
from assistant_service import answer, Chat


def create(home=Path(".sieve"), fixture=False, *, strict=False):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    from simulation import router

    app.state.channels = set()
    app.include_router(router)
    from chain import Chain

    chain = Chain(home)
    lock = threading.RLock()
    with duckdb.connect(str(home / "clinical.duckdb"), read_only=True) as c:
        meta = json.loads(c.execute("select document from metadata").fetchone()[0])
        cat = catalog(c)
        population = {r[0] for r in c.execute("select p from patients").fetchall()}
        guard = Guard(population, home, meta["version"], strict=strict)
        primary = run(c, Query(), guard, meta, False)
        if primary.get("verified") and not any(r["verified"] for r in guard.receipts):
            guard.receipts.append(primary)
            guard.save()
        else:
            primary = next((r for r in guard.receipts if r["verified"]), primary)

    @app.exception_handler(RequestValidationError)
    async def invalid(req, exc):
        return JSONResponse({"message": "Unsupported field or interval"}, 422)

    @app.middleware("http")
    async def protect(req, call):
        try:
            res = await call(req)
        except Exception:
            return JSONResponse({"message": "Request unavailable"}, 500)
        res.headers["Cache-Control"] = "no-store"
        res.headers["X-Content-Type-Options"] = "nosniff"
        res.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'"
        )
        return res

    @app.get("/api/chain")
    def chain_status():
        try:
            return chain.status()
        except ValueError:
            return {"valid": False}

    @app.get("/api/certificate")
    def certificate():
        path = home / f"certificate-{meta['version']}.json"
        if not path.exists():
            return {}
        data = json.loads(path.read_text())
        return (
            data
            if data.get("minimum") == MINIMUM and data["created"] >= meta["created"]
            else {}
        )

    @app.get("/api/health")
    def health():
        return {"ready": True}

    @app.get("/api/overview")
    def overview():
        clean = json.loads(json.dumps(meta))
        for f in clean["files"].values():
            if f["total"] < MINIMUM or 0 < f["total"] - f["accepted"] < MINIMUM:
                for k in ("total", "accepted", "duplicates", "rejected"):
                    f[k] = None
            f["profile"] = {
                k: v if not v or v >= MINIMUM else None
                for k, v in f.get("profile", {}).items()
            }
            for k in ("duplicates", "rejected", "converted"):
                if f.get(k) and f[k] < MINIMUM:
                    f[k] = None
            f["rules"] = {k: v if v >= MINIMUM else None for k, v in f["rules"].items()}
        return dict(**clean, primary=primary, minimum=MINIMUM, strict=strict)

    @app.get("/api/catalog")
    def options():
        return cat

    @app.get("/api/research/primary")
    def study():
        return primary

    @app.post("/api/query")
    @app.post("/api/research/query")
    def query(payload: dict):
        if not payload:
            return primary
        try:
            if (
                payload.get("lab")
                and not payload.get("category")
                and "threshold" not in payload
            ):
                raise ValueError()
            if (
                not payload.get("lab")
                and "threshold" in payload
                and "lab" not in payload
            ):
                raise ValueError()
            x = Query(
                **(
                    {
                        "age": 0,
                        "drug": "",
                        "diagnosis": "",
                        "lab": "",
                        "timing": "any",
                        "threshold": 0,
                    }
                    | payload
                )
            )
        except ValueError:
            raise HTTPException(422, "Invalid criteria")
        if x.category and x.category not in cat["categorical"].get(x.lab, []):
            raise HTTPException(422, "Unavailable clinical filter")
        for k in ("drug", "lab", "diagnosis"):
            if k == "lab" and x.category:
                continue
            if getattr(x, k) and getattr(x, k) not in cat[k]:
                raise HTTPException(422, "Unavailable clinical filter")
        with lock, duckdb.connect(str(home / "clinical.duckdb"), read_only=True) as c:
            reply = run(c, x, guard, meta)
            chain.append("Research request", reply)
            return reply

    @app.get("/api/receipts")
    def receipts():
        with lock:
            return guard.receipts.copy()

    @app.get("/api/receipts/{rid}")
    def receipt(rid: str):
        for r in receipts():
            if r["id"] == rid:
                return r
        raise HTTPException(404)

    @app.get("/api/sensitivity")
    def sensitivity():
        with lock, duckdb.connect(str(home / "clinical.duckdb"), read_only=True) as c:
            # Never let a chart alter ordinary research history. Check adjacent
            # threshold complements within this request even in standard mode.
            chart_guard = guard if strict else Guard(population, strict=True)
            return [
                dict(
                    threshold=v,
                    count=run(c, Query(threshold=v), chart_guard, meta, False)["count"],
                )
                for v in [5.7, 6, 6.5, 7, 7.5, 8, 9, 10]
            ]

    @app.get("/api/impact")
    def impact():
        path = home / f"invariants-{meta['version']}.json"
        return json.loads(path.read_text()) if path.exists() else []

    @app.get("/api/assurance")
    def assurance():
        path = home / "audit.json"
        report = json.loads(path.read_text()) if path.exists() else {}
        full = home / f"canary-{meta['version']}.json"
        if full.exists():
            report["full"] = json.loads(full.read_text())
        return report

    @app.post("/api/assurance")
    def audit():
        if fixture:
            raise HTTPException(403)
        with lock:
            data = lab()
            (home / "audit.json").write_text(json.dumps(data))
            chain.append("Safety tests", data)
            return assurance()

    @app.post("/api/chat")
    def chat(body: Chat):
        return answer(body.text, overview(), assurance())

    dist = Path(__file__).parent / "dist"
    if dist.exists():
        app.mount("/", StaticFiles(directory=dist, html=True))
    return app
