# SHIP IT architecture

```
FREEBUFF (AI harness: reasoning + code generation)
        │  MCP over stdio (JSON-RPC 2.0)
        ▼
┌─────────────────────────────────────────────────────────────┐
│ SHIP IT                                                     │
│  CLI ── MCP server ── Dashboard        (interfaces)         │
│  generator · archetypes                (idea → project)     │
│  build · test · repair                 (orchestration)      │
│  packaging (MSIX) · store (Partner Center)                  │
│  factory (concurrent pipelines, failure isolation)          │
│  registry (SQLite: projects, history, activity)             │
└─────────────────────────────────────────────────────────────┘
        │
        ▼
apps/<slug>/   independent projects (own git repo, spec, identity)
artifacts/     logs, .msix packages, Store submission bundles
.shipit/       workspace config + registry.db
```

## Design decisions

- **Python standard library only.** Zero install friction, runs everywhere,
  no dependency supply-chain risk. SQLite, `http.server`, `zipfile`,
  `xml`, `urllib` cover registry, dashboard, MSIX, and Partner Center.
- **Deterministic core, intelligent edge.** Compilation, testing, packaging,
  and validation are repeatable local operations. Judgment (writing features,
  fixing non-trivial bugs) belongs to FREEBUFF, which receives structured
  diagnostics instead of raw noise.
- **Honest failure.** Missing SDKs, unsigned packages, and unconfigured
  publishing are reported as exactly that, with the next step. Exit codes
  are nonzero on failure for automation.
- **Extensible.** A new archetype is one entry in `archetypes.ARCHETYPES`
  plus a template function; a new builder is one branch in `build.py`;
  new MCP tools register in `mcp_server.TOOLS` + `call_tool`.

## Security

- No shell execution anywhere: commands run as argv lists.
- Path-traversal guard on all generated/written project paths.
- Credentials from environment variables only; never written to disk or logs.
- Destructive (`clean`) and external (`publish`) actions require `--confirm`.
- Git checkpoint before every repair attempt; repair retries are capped and
  every attempt is recorded in the registry.
- Dashboard binds to `127.0.0.1` by default.

## Module map

| Module | Responsibility |
|---|---|
| `config.py` | Workspace discovery, config, registry handle |
| `registry.py` | SQLite projects/history/activity (thread-safe) |
| `archetypes.py` | Technology selection + starter templates |
| `generator.py` | Idea → complete project (spec, assets, listing, git) |
| `build.py` | Build + test orchestration, diagnostics extraction |
| `repair.py` | Checkpoint → safe fixes → FREEBUFF brief, retry cap |
| `packaging.py` | MSIX manifest/block-map/content-types, validation |
| `store.py` | Submission bundles + Partner Center API |
| `factory.py` | Concurrent multi-project pipelines |
| `cli.py` / `mcp_server.py` / `dashboard.py` | Interfaces |
| `doctor.py` | Toolchain detection and capability report |
