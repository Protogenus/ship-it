# 🚢 SHIP IT

**Autonomous Windows application factory, powered by [FREEBUFF](docs/FREEBUFF.md).**

INVENT → BUILD → TEST → PACKAGE → SHIP → REPEAT

SHIP IT turns a one-line app idea into a real, tested, MSIX-packaged Windows
application ready for Microsoft Store submission. FREEBUFF provides the AI
intelligence and agent execution; SHIP IT provides the deterministic production
infrastructure: generation, builds, tests, repair, packaging, publishing,
registry, CLI, MCP server, and dashboard.

No paid APIs. No subscriptions. No local LLMs. No third-party Python
dependencies — the framework is pure standard library and runs on Windows,
Linux, and macOS (Windows-only steps, like WinUI compilation and MSIX signing,
are detected and reported honestly by `shipit doctor`).

## Quick start

```powershell
# Windows (PowerShell)
git clone <this-repo> ship-it; cd ship-it
.\install.ps1
shipit doctor
shipit init
shipit create "ClipVault" --idea "clipboard manager with searchable history and pinned entries"
shipit pipeline clipvault          # build -> test -> package (MSIX)
shipit publish clipvault --dry-run # Store submission bundle
shipit dashboard                   # http://127.0.0.1:8765
```

```bash
# Linux / macOS
./install.sh
shipit doctor && shipit init
shipit create "GuessQuest" --idea "a small desktop guessing game"
shipit pipeline guessquest
```

Without installing: `PYTHONPATH=src python3 -m shipit.cli doctor`

## What you get

| Component | What it does |
|---|---|
| **Framework core** (`src/shipit/`) | Generation engine, archetypes, build/test/repair orchestration, MSIX packaging + validation, Partner Center publishing, SQLite project registry, concurrent factory |
| **CLI** (`shipit`) | `init doctor create list inspect build test repair package validate publish status pipeline factory dashboard mcp clean` — all with `--json` for automation |
| **MCP server** (`shipit mcp`) | 15 structured tools so FREEBUFF agents can drive the whole factory over stdio JSON-RPC |
| **Dashboard** (`shipit dashboard`) | Projects, status, build/test/package/publish history, recent activity |
| **Archetypes** | `utility`, `offline-first`, `game` (Python+Tkinter, run anywhere), `dotnet` (WinForms), `winui` (WinUI 3), `tauri` (Rust), `native` (C++/Win32/CMake) |

Every generated app is an independent project: source, spec, identity, icons
(real PNGs at Store sizes), tests, build config, Store listing metadata, and
its own git repo with checkpoints.

## Example apps included

- **ClipVault** (`examples/clipvault`) — searchable, pinnable clipboard-history
  manager. Built, tested, packaged (`artifacts/clipvault/*.msix`, validated),
  Store bundle generated.
- **GuessQuest** (`examples/guessquest`) — level-based guessing game, same pipeline.
- **FocusForge** (`examples/focusforge`) — offline-first pomodoro timer with session history, streaks, and daily stats, same pipeline.
- **PassForge** (`examples/passforge`) — offline password/passphrase generator with entropy strength meter, same pipeline.
- **DupeSweep** (`examples/dupesweep`) — duplicate file finder that reports reclaimable space, same pipeline.

## Honest boundaries

- MSIX packages produced off Windows are structurally complete and validated
  (manifest, block-map SHA-256 hashes, payload) but **unsigned**. Sideloading
  needs `signtool` + a dev cert on Windows; the Store signs during
  certification after you reserve the app identity in Partner Center.
- .NET/WinUI/Tauri/native templates are complete starter projects; compiling
  them needs their SDKs (`shipit doctor` tells you what's missing). SHIP IT
  never reports a build/test/publish success that didn't happen.
- Publishing uses the official Partner Center submission API and requires
  your developer account + Azure AD app credentials (env vars only, never in
  the repo). Without them you get a complete manual submission bundle.
  See [docs/PUBLISHING.md](docs/PUBLISHING.md).

## Docs

- [FREEBUFF integration](docs/FREEBUFF.md) — MCP config + agent workflow
- [Architecture](docs/ARCHITECTURE.md)
- [Publishing to the Microsoft Store](docs/PUBLISHING.md)

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

MIT licensed. Dependencies: none (Python ≥ 3.10 standard library only).
External services: Microsoft Partner Center (your own developer account).
