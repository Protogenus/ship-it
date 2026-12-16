"""Automated repair workflow.

Deterministic safe fixes run locally; anything needing judgment is packaged as
a diagnostics brief for FREEBUFF (the intelligence layer) — SHIP IT never
pretends it reasoned about code it didn't. Git checkpoint before every attempt,
configurable retry limit, every attempt recorded.
"""
from __future__ import annotations
import re
from pathlib import Path
from .build import build_app, diagnostics, test_app
from .util import run_cmd, write_json

def _checkpoint(pdir: Path, label: str):
    if not (pdir / ".git").exists(): return {"ok": False, "error": "not a git repo"}
    run_cmd(["git", "add", "-A"], cwd=pdir)
    r = run_cmd(["git", "-c", "user.email=shipit@local", "-c", "user.name=SHIP IT",
                 "commit", "-qm", f"shipit checkpoint: {label}", "--allow-empty"], cwd=pdir)
    head = run_cmd(["git", "rev-parse", "--short", "HEAD"], cwd=pdir)
    return {"ok": r["ok"], "commit": head["stdout"].strip()}

def _safe_fixes(pdir: Path, diags: list[str]) -> list[str]:
    """Small, reversible, deterministic fixes only."""
    applied = []
    text = "\n".join(diags)
    # Missing package __init__.py
    for m in re.finditer(r"No module named '([\w\.]+)'", text):
        parts = m.group(1).split(".")
        cand = pdir / "src" / Path(*parts)
        if cand.is_dir() and not (cand / "__init__.py").exists():
            (cand / "__init__.py").write_text('"""Package."""\n', encoding="utf-8")
            applied.append(f"created missing {cand}/__init__.py")
    # Missing dist/ or assets/ directories referenced by build
    for d in ("dist", "assets", "tests"):
        if d in text and not (pdir / d).exists():
            (pdir / d).mkdir(parents=True); applied.append(f"created missing {d}/ directory")
    return applied

def repair_app(ws, ref, max_attempts=None):
    project = ws.registry.get(ref); pdir = Path(project["source_dir"])
    limit = max_attempts or ws.config.get("repair_max_attempts", 3)
    attempts = []
    for i in range(1, limit + 1):
        build = build_app(ws, ref)
        test = test_app(ws, ref) if build["ok"] else None
        if build["ok"] and test and test["ok"]:
            ws.registry.record(ref, "repair", "passed", {"attempts": i - 1})
            return {"project": project["slug"], "ok": True, "attempts": attempts,
                    "message": "Build and tests pass."}
        diags = diagnostics(build) + (diagnostics(test) if test else [])
        ckpt = _checkpoint(pdir, f"before repair attempt {i}")
        fixes = _safe_fixes(pdir, diags)
        brief = {"project": project["slug"], "attempt": i, "diagnostics": diags,
                 "build_log": build.get("log"), "test_log": test.get("log") if test else None,
                 "checkpoint": ckpt, "safe_fixes_applied": fixes,
                 "instruction_for_freebuff": (
                     "Fix the root cause of these diagnostics in the project source. "
                     "Do not weaken or delete tests to make them pass. Then call "
                     "shipit_build and shipit_test again.")}
        brief_path = ws.artifacts_dir / project["slug"] / f"repair-brief-{i}.json"
        write_json(brief_path, brief)
        attempts.append({**brief, "brief": str(brief_path)})
        ws.registry.record(ref, "repair", "attempt", {"attempt": i, "fixes": fixes, "brief": str(brief_path)})
        if not fixes:
            # No deterministic fix available: hand off to FREEBUFF, don't loop.
            return {"project": project["slug"], "ok": False, "attempts": attempts,
                    "needs_freebuff": True, "brief": str(brief_path),
                    "message": "No safe deterministic fix applies. Diagnostics brief written for FREEBUFF; "
                               "after it edits the code, run `shipit repair` again to rebuild + retest."}
    ws.registry.record(ref, "repair", "failed", {"attempts": limit})
    return {"project": project["slug"], "ok": False, "attempts": attempts,
            "message": f"Still failing after {limit} repair attempts. See briefs in artifacts/."}
