"""SHIP IT CLI. Every command does real work; --json for machine-readable output."""
from __future__ import annotations
import argparse, json, shutil, sys
from pathlib import Path
from . import __version__
from .build import build_app, diagnostics, test_app
from .config import Workspace
from .dashboard import serve as serve_dashboard
from .doctor import doctor
from .factory import run_factory, run_pipeline
from .generator import create_app
from .mcp_server import call_tool, serve_stdio
from .packaging import package_app, validate_package
from .repair import repair_app
from .store import publish_app, publish_status
from .util import ShipItError

def _print(result, as_json):
    if as_json or not isinstance(result, dict):
        print(json.dumps(result, indent=2, default=str)); return
    if "projects" in result and isinstance(result["projects"], list):
        for p in result["projects"]:
            print(f"{p['slug']:<28} {p['status']:<14} {p['archetype']:<14} v{p['version']}  {p['name']}")
        if not result["projects"]: print("No projects yet. Try: shipit create \"My App\" --idea \"...\"")
        return
    print(json.dumps(result, indent=2, default=str))

def main(argv=None):
    parser = argparse.ArgumentParser(prog="shipit", description="SHIP IT — autonomous Windows application factory (FREEBUFF-powered)")
    parser.add_argument("--version", action="version", version=f"shipit {__version__}")
    parser.add_argument("--workspace", help="Workspace root (default: discover .shipit/ or cwd)")
    parser.add_argument("--json", action="store_true", help="Machine-readable JSON output")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", help="Machine-readable JSON output")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", parents=[common], help="Initialize a SHIP IT workspace here")
    sub.add_parser("doctor", parents=[common], help="Diagnose toolchains and capabilities")
    c = sub.add_parser("create", parents=[common], help="Generate a new Windows application")
    c.add_argument("name"); c.add_argument("--description", default=""); c.add_argument("--idea")
    c.add_argument("--archetype", choices=["utility","offline-first","game","dotnet","winui","tauri","native"])
    sub.add_parser("list", parents=[common], help="List projects")
    for name, helptext in [("inspect","Inspect a project"), ("build","Build a project"),
                           ("test","Run tests"), ("repair","Repair workflow"),
                           ("package","Create + validate MSIX"), ("status","Project + Store status"),
                           ("pipeline","Build -> test -> package")]:
        p = sub.add_parser(name, help=helptext, parents=[common]); p.add_argument("project")
        if name == "repair": p.add_argument("--max-attempts", type=int)
    pub = sub.add_parser("publish", parents=[common], help="Store submission bundle / Partner Center publish")
    pub.add_argument("project"); pub.add_argument("--dry-run", action="store_true")
    pub.add_argument("--confirm", action="store_true", help="Required for real publishing")
    v = sub.add_parser("validate", parents=[common], help="Validate an .msix package"); v.add_argument("path")
    f = sub.add_parser("factory", parents=[common], help="Run pipeline across all projects")
    f.add_argument("--concurrency", type=int)
    d = sub.add_parser("dashboard", parents=[common], help="Serve the local dashboard")
    d.add_argument("--host", default="127.0.0.1"); d.add_argument("--port", type=int, default=8765)
    sub.add_parser("mcp", parents=[common], help="Run the MCP server on stdio (for FREEBUFF)")
    cl = sub.add_parser("clean", parents=[common], help="Remove build artifacts for a project (keeps source)")
    cl.add_argument("project"); cl.add_argument("--confirm", action="store_true")

    args = parser.parse_args(argv)
    ws = Workspace(Path(args.workspace)) if args.workspace else Workspace.discover()
    try:
        if args.cmd == "init": result = ws.init()
        elif args.cmd == "doctor": result = doctor()
        elif args.cmd == "create":
            result = create_app(ws, args.name, args.description, args.archetype, args.idea)
        elif args.cmd == "list": ws.init(); result = {"projects": ws.registry.list()}
        elif args.cmd == "inspect":
            result = call_tool(ws, "shipit_inspect_project", {"project": args.project})
        elif args.cmd == "build":
            result = build_app(ws, args.project)
            if not result["ok"]: result["diagnostics"] = diagnostics(result)
        elif args.cmd == "test":
            result = test_app(ws, args.project)
            if not result["ok"]: result["diagnostics"] = diagnostics(result)
        elif args.cmd == "repair": result = repair_app(ws, args.project, args.max_attempts)
        elif args.cmd == "package": result = package_app(ws, args.project)
        elif args.cmd == "validate": result = validate_package(args.path)
        elif args.cmd == "publish":
            result = publish_app(ws, args.project, dry_run=args.dry_run, confirm=args.confirm)
        elif args.cmd == "status":
            result = {"project": ws.registry.get(args.project),
                      "history": ws.registry.history(args.project, limit=10),
                      "store": publish_status(ws, args.project)}
        elif args.cmd == "pipeline": result = run_pipeline(ws, args.project)
        elif args.cmd == "factory": result = run_factory(ws, concurrency=args.concurrency)
        elif args.cmd == "dashboard": return serve_dashboard(ws, args.host, args.port) and 0
        elif args.cmd == "mcp": serve_stdio(ws); return 0
        elif args.cmd == "clean":
            if not args.confirm:
                raise ShipItError("clean deletes artifacts; re-run with --confirm", "confirmation_required")
            p = ws.registry.get(args.project)
            for target in [Path(p["source_dir"]) / "dist", ws.artifacts_dir / p["slug"]]:
                shutil.rmtree(target, ignore_errors=True)
            result = {"project": p["slug"], "cleaned": True}
        else: parser.error(f"unknown command {args.cmd}")
    except ShipItError as e:
        print(json.dumps({"error": str(e), "code": e.code}, indent=2) if args.json else f"Error: {e}",
              file=sys.stderr)
        return 1
    _print(result, args.json)
    # Nonzero exit when the operation itself failed (automation-friendly).
    if isinstance(result, dict) and result.get("ok") is False: return 1
    if isinstance(result, dict) and result.get("validation", {}).get("ok") is False: return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
