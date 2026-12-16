"""Factory automation: run pipeline stages across many projects safely."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor, as_completed
from .build import build_app, test_app
from .packaging import package_app
from .util import ShipItError

STAGES = {"build": build_app, "test": test_app, "package": package_app}

def run_pipeline(ws, ref, stages=("build", "test", "package")):
    results = {}
    for stage in stages:
        if stage not in STAGES: raise ShipItError(f"Unknown stage: {stage}", "invalid_stage")
        results[stage] = STAGES[stage](ws, ref)
        if not results[stage].get("ok", True) and stage != "package":
            return {"project": ref, "ok": False, "stopped_at": stage, "results": results}
    ok = all(r.get("ok", r.get("validation", {}).get("ok", False)) for r in results.values())
    return {"project": ref, "ok": bool(ok), "results": results}

def run_factory(ws, refs=None, stages=("build", "test", "package"), concurrency=None):
    """One project's failure never blocks the others."""
    refs = refs or [p["slug"] for p in ws.registry.list()]
    limit = concurrency or ws.config.get("concurrency", 2)
    out = {}
    with ThreadPoolExecutor(max_workers=max(1, limit)) as pool:
        futures = {pool.submit(run_pipeline, ws, r, stages): r for r in refs}
        for fut in as_completed(futures):
            ref = futures[fut]
            try: out[ref] = fut.result()
            except Exception as e:  # isolation: record, keep going
                out[ref] = {"project": ref, "ok": False, "error": str(e)}
    return {"projects": out, "ok": all(v.get("ok") for v in out.values()) if out else True}
