"""SHIP IT MCP server (stdio, JSON-RPC 2.0) — the FREEBUFF integration surface.

Implements the Model Context Protocol handshake (initialize / tools/list /
tools/call / ping) with no third-party dependencies. Every tool returns real
results; failures return isError=true with diagnostics, never fake success.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
from . import __version__
from .build import build_app, diagnostics, test_app
from .config import Workspace
from .doctor import doctor
from .factory import run_factory, run_pipeline
from .generator import create_app
from .packaging import package_app, validate_package
from .repair import repair_app
from .store import publish_app, publish_status
from .util import ShipItError

def _schema(props, required=()):
    return {"type": "object", "properties": props, "required": list(required),
            "additionalProperties": False}
S = {"type": "string"}; B = {"type": "boolean"}; I = {"type": "integer"}

TOOLS = [
    ("shipit_doctor", "Check installed toolchains and what SHIP IT can do here.", _schema({})),
    ("shipit_create_app", "Generate a complete Windows app project from a name/idea.",
     _schema({"name": S, "description": S, "idea": S,
              "archetype": {"type": "string", "enum": ["utility","offline-first","game","dotnet","winui","tauri","native"]}},
             ["name"])),
    ("shipit_list_projects", "List all registered projects with status.", _schema({})),
    ("shipit_inspect_project", "Inspect one project: metadata, history, recent activity.",
     _schema({"project": S}, ["project"])),
    ("shipit_build", "Build a project; returns artifact path/hash or failure diagnostics.",
     _schema({"project": S}, ["project"])),
    ("shipit_test", "Run a project's automated tests + launch smoke test.",
     _schema({"project": S}, ["project"])),
    ("shipit_repair", "Run the repair workflow: checkpoint, safe fixes, diagnostics brief for FREEBUFF.",
     _schema({"project": S, "max_attempts": I}, ["project"])),
    ("shipit_package", "Create + validate an MSIX package for a built project.",
     _schema({"project": S}, ["project"])),
    ("shipit_validate_package", "Validate an .msix file (manifest, block map hashes, payload).",
     _schema({"path": S}, ["path"])),
    ("shipit_publish", "Prepare a Store submission bundle (dry_run) or publish via Partner Center (confirm required).",
     _schema({"project": S, "dry_run": B, "confirm": B}, ["project"])),
    ("shipit_publish_status", "Store submission status (live when Partner Center credentials are configured).",
     _schema({"project": S}, ["project"])),
    ("shipit_pipeline", "Build -> test -> package one project.", _schema({"project": S}, ["project"])),
    ("shipit_factory", "Run the pipeline across all projects; failures are isolated.",
     _schema({"concurrency": I})),
    ("shipit_logs", "Recent build/test/package/repair history for a project.",
     _schema({"project": S, "limit": I}, ["project"])),
    ("shipit_set_store_identity", "Set Partner Center identity (app_id, package_name, publisher) for a project.",
     _schema({"project": S, "app_id": S, "package_name": S, "publisher": S,
              "publisher_display_name": S}, ["project"])),
]

def call_tool(ws: Workspace, name: str, args: dict):
    a = args or {}
    if name == "shipit_doctor": return doctor()
    if name == "shipit_create_app":
        return create_app(ws, a["name"], a.get("description", ""), a.get("archetype"), a.get("idea"))
    if name == "shipit_list_projects": return {"projects": ws.registry.list()}
    if name == "shipit_inspect_project":
        p = ws.registry.get(a["project"])
        return {"project": p, "history": ws.registry.history(a["project"], limit=20)}
    if name == "shipit_build":
        r = build_app(ws, a["project"])
        if not r["ok"]: r["diagnostics"] = diagnostics(r)
        return r
    if name == "shipit_test":
        r = test_app(ws, a["project"])
        if not r["ok"]: r["diagnostics"] = diagnostics(r)
        return r
    if name == "shipit_repair": return repair_app(ws, a["project"], a.get("max_attempts"))
    if name == "shipit_package": return package_app(ws, a["project"])
    if name == "shipit_validate_package": return validate_package(a["path"])
    if name == "shipit_publish":
        return publish_app(ws, a["project"], dry_run=a.get("dry_run", False), confirm=a.get("confirm", False))
    if name == "shipit_publish_status": return publish_status(ws, a["project"])
    if name == "shipit_pipeline": return run_pipeline(ws, a["project"])
    if name == "shipit_factory": return run_factory(ws, concurrency=a.get("concurrency"))
    if name == "shipit_logs":
        return {"history": ws.registry.history(a["project"], limit=a.get("limit", 50))}
    if name == "shipit_set_store_identity":
        p = ws.registry.get(a["project"]); ident = dict(p.get("store_identity") or {})
        for k in ("app_id", "package_name", "publisher", "publisher_display_name"):
            if a.get(k): ident[k] = a[k]
        updated = ws.registry.update(a["project"], store_identity=ident)
        # Keep shipit.json (packaging source of truth) in sync.
        from .util import read_json, write_json
        pdir = Path(p["source_dir"]); m = read_json(pdir / "shipit.json", {})
        if m:
            for k in ("package_name", "publisher", "publisher_display_name"):
                if ident.get(k): m["identity"][k] = ident[k]
            write_json(pdir / "shipit.json", m)
        return {"project": updated}
    raise ShipItError(f"Unknown tool: {name}", "unknown_tool")

def handle(ws, msg):
    method, mid, params = msg.get("method"), msg.get("id"), msg.get("params") or {}
    def reply(result): return {"jsonrpc": "2.0", "id": mid, "result": result}
    def error(code, message): return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}
    if method == "initialize":
        return reply({"protocolVersion": params.get("protocolVersion", "2024-11-05"),
                      "capabilities": {"tools": {}},
                      "serverInfo": {"name": "shipit", "version": __version__}})
    if method in ("notifications/initialized", "notifications/cancelled"): return None
    if method == "ping": return reply({})
    if method == "tools/list":
        return reply({"tools": [{"name": n, "description": d, "inputSchema": s} for n, d, s in TOOLS]})
    if method == "tools/call":
        try:
            result = call_tool(ws, params.get("name", ""), params.get("arguments") or {})
            return reply({"content": [{"type": "text", "text": json.dumps(result, indent=2, default=str)}],
                          "isError": False})
        except Exception as e:
            return reply({"content": [{"type": "text", "text": json.dumps(
                {"error": str(e), "code": getattr(e, "code", "error")}, indent=2)}], "isError": True})
    return error(-32601, f"Method not found: {method}")

def serve_stdio(ws=None, instream=None, outstream=None):
    ws = ws or Workspace.discover(); ws.init()
    instream = instream or sys.stdin; outstream = outstream or sys.stdout
    for line in instream:
        line = line.strip()
        if not line: continue
        try: msg = json.loads(line)
        except json.JSONDecodeError: continue
        response = handle(ws, msg)
        if response is not None:
            outstream.write(json.dumps(response) + "\n"); outstream.flush()
    return {"ok": True}

if __name__ == "__main__":
    serve_stdio()
