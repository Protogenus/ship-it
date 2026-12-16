"""Build + test orchestration. Real commands, captured logs, honest failures."""
from __future__ import annotations
import compileall, shutil, sys, zipapp
from pathlib import Path
from .archetypes import ARCHETYPES
from .util import ShipItError, now_iso, read_json, run_cmd, sha256_file, write_json

def _manifest(project_dir: Path):
    m = read_json(project_dir / "shipit.json")
    if not m: raise ShipItError(f"No shipit.json in {project_dir} — not a SHIP IT project", "not_a_project")
    return m

def _save_log(ws, slug, kind, result):
    logdir = ws.artifacts_dir / slug / "logs"; logdir.mkdir(parents=True, exist_ok=True)
    stamp = now_iso().replace(":", "").replace("-", "")
    path = logdir / f"{kind}-{stamp}.json"; write_json(path, result)
    result["log"] = str(path); return result

def build_app(ws, ref, configuration="Release"):
    project = ws.registry.get(ref); pdir = Path(project["source_dir"]); m = _manifest(pdir)
    kind = ARCHETYPES[m["archetype"]]["build"]
    out_dir = pdir / "dist"; out_dir.mkdir(exist_ok=True)
    steps = []
    if kind == "python":
        ok = compileall.compile_dir(str(pdir / "src"), quiet=2, force=True)
        steps.append({"step": "compileall", "ok": bool(ok)})
        artifact = out_dir / m["executable"]
        # Build a real executable zipapp: stage package + __main__ at zip root.
        staging = out_dir / "_staging"
        if staging.exists(): shutil.rmtree(staging)
        shutil.copytree(pdir / "src", staging)
        pkg = m["slug"].replace("-", "_")
        (staging / "__main__.py").write_text(
            f"import sys\nfrom {pkg}.cli import main\nsys.exit(main())\n", encoding="utf-8")
        for p in staging.rglob("__pycache__"): shutil.rmtree(p, ignore_errors=True)
        zipapp.create_archive(staging, target=artifact, interpreter="/usr/bin/env python3")
        shutil.rmtree(staging)
        steps.append({"step": "zipapp", "ok": artifact.exists(), "artifact": str(artifact)})
        ok = ok and artifact.exists()
    elif kind == "dotnet":
        if not shutil.which("dotnet"):
            steps.append({"step": "dotnet", "ok": False,
                          "error": "dotnet SDK not found. Install .NET 8 SDK (Windows for WinUI/WinForms targets). Run `shipit doctor`."})
            ok = False; artifact = None
        else:
            r = run_cmd(["dotnet", "build", "-c", configuration, "-o", str(out_dir)], cwd=pdir, timeout=900)
            steps.append({"step": "dotnet build", **r}); ok = r["ok"]
            artifact = out_dir / m["executable"]
    elif kind == "cargo":
        if not shutil.which("cargo"):
            steps.append({"step": "cargo", "ok": False, "error": "cargo not found. Install Rust + Tauri prerequisites."})
            ok = False; artifact = None
        else:
            r = run_cmd(["cargo", "build", "--release", "--manifest-path", "src-tauri/Cargo.toml"], cwd=pdir, timeout=1800)
            steps.append({"step": "cargo build", **r}); ok = r["ok"]
            artifact = pdir / "src-tauri" / "target" / "release" / m["executable"]
    elif kind == "cmake":
        if not shutil.which("cmake"):
            steps.append({"step": "cmake", "ok": False, "error": "cmake not found."}); ok = False; artifact = None
        else:
            r1 = run_cmd(["cmake", "-S", ".", "-B", "build", "-DCMAKE_BUILD_TYPE=Release"], cwd=pdir)
            r2 = run_cmd(["cmake", "--build", "build", "--config", "Release"], cwd=pdir, timeout=900) if r1["ok"] else r1
            steps += [{"step": "cmake configure", **r1}, {"step": "cmake build", **r2}]
            ok = r1["ok"] and r2["ok"]; artifact = pdir / "build" / "Release" / m["executable"]
    else:
        raise ShipItError(f"No builder for {kind}", "no_builder")
    result = {"project": project["slug"], "archetype": m["archetype"], "ok": bool(ok),
              "artifact": str(artifact) if artifact else None,
              "artifact_sha256": sha256_file(artifact) if artifact and Path(artifact).exists() else None,
              "steps": steps, "built_at": now_iso()}
    _save_log(ws, project["slug"], "build", result)
    ws.registry.record(project["slug"], "build", "passed" if ok else "failed",
                       {"artifact": result["artifact"], "log": result["log"]})
    ws.registry.update(project["slug"], status="built" if ok else "build_failed")
    return result

def test_app(ws, ref):
    project = ws.registry.get(ref); pdir = Path(project["source_dir"]); m = _manifest(pdir)
    kind = ARCHETYPES[m["archetype"]]["build"]; steps = []
    if kind == "python":
        env = {"PYTHONPATH": str(pdir / "src")}
        r = run_cmd([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                    cwd=pdir, timeout=300, env=env)
        steps.append({"step": "unittest", **r}); ok = r["ok"]
        # Launch smoke test: built artifact (or module) must answer --help.
        artifact = pdir / "dist" / m["executable"]
        if artifact.exists():
            r2 = run_cmd([sys.executable, str(artifact), "--help"], cwd=pdir, timeout=60)
            steps.append({"step": "launch smoke test", **r2}); ok = ok and r2["ok"]
    elif kind == "dotnet":
        if not shutil.which("dotnet"):
            steps.append({"step": "dotnet test", "ok": False, "error": "dotnet SDK not found (see `shipit doctor`)."}); ok = False
        else:
            r = run_cmd(["dotnet", "test", "-c", "Release"], cwd=pdir, timeout=900)
            steps.append({"step": "dotnet test", **r}); ok = r["ok"]
    elif kind == "cargo":
        if not shutil.which("cargo"):
            steps.append({"step": "cargo test", "ok": False, "error": "cargo not found."}); ok = False
        else:
            r = run_cmd(["cargo", "test", "--manifest-path", "src-tauri/Cargo.toml"], cwd=pdir, timeout=900)
            steps.append({"step": "cargo test", **r}); ok = r["ok"]
    else:
        steps.append({"step": "native tests", "ok": False,
                      "error": "No test target defined for native archetype yet; add CTest tests."}); ok = False
    result = {"project": project["slug"], "ok": bool(ok), "steps": steps, "tested_at": now_iso()}
    _save_log(ws, project["slug"], "test", result)
    ws.registry.record(project["slug"], "test", "passed" if ok else "failed", {"log": result["log"]})
    if ok: ws.registry.update(project["slug"], status="tested")
    return result

def diagnostics(result):
    """Extract actionable failure lines for FREEBUFF / the repair engine."""
    lines = []
    for s in result.get("steps", []):
        if s.get("ok"): continue
        lines.append(f"[{s.get('step')}] {s.get('error') or ''}".strip())
        for text in (s.get("stderr", ""), s.get("stdout", "")):
            for line in text.splitlines():
                if any(k in line for k in ("Error", "error", "FAIL", "Traceback", "Exception", "not found")):
                    lines.append(line.strip())
    return lines[:100]
