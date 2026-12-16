# FREEBUFF integration

FREEBUFF is SHIP IT's exclusive AI harness. SHIP IT does not implement model
inference, bundle a competing agent, or require local LLMs. FREEBUFF agents
reason and write code; SHIP IT executes deterministic production steps and
reports real results back.

## Connect FREEBUFF to SHIP IT (MCP)

SHIP IT exposes an MCP server over stdio:

```bash
shipit mcp            # or: python3 -m shipit.mcp_server
```

MCP client configuration (adapt to FREEBUFF's config format/location):

```json
{
  "mcpServers": {
    "shipit": {
      "command": "shipit",
      "args": ["mcp"],
      "env": { "SHIPIT_HOME": "C:\\path\\to\\your\\ship-it-workspace" }
    }
  }
}
```

A ready-to-copy copy lives in `freebuff/mcp-config.json`.
`SHIPIT_HOME` pins the workspace; otherwise SHIP IT discovers `.shipit/`
by walking up from the working directory.

## Tools FREEBUFF gets

`shipit_doctor`, `shipit_create_app`, `shipit_list_projects`,
`shipit_inspect_project`, `shipit_build`, `shipit_test`, `shipit_repair`,
`shipit_package`, `shipit_validate_package`, `shipit_publish`,
`shipit_publish_status`, `shipit_pipeline`, `shipit_factory`,
`shipit_logs`, `shipit_set_store_identity`.

Every tool returns structured JSON. Failures return `isError: true` with
diagnostics — a tool never claims success it didn't achieve.

## Agent workflow (give this to your FREEBUFF agent)

See `freebuff/AGENT_WORKFLOW.md`. In short:

1. `shipit_doctor` — know what this machine can build.
2. `shipit_create_app` with the idea (archetype auto-selected, or explicit).
3. Edit the generated project in `apps/<slug>/` to implement the real feature
   set. Keep the generated tests meaningful; add more.
4. `shipit_build`, then `shipit_test`. On failure, read `diagnostics`, fix the
   root cause (never weaken tests), repeat. `shipit_repair` checkpoints to
   git, applies safe deterministic fixes, and writes a diagnostics brief.
5. `shipit_package` — MSIX + validation. Fix any validation errors.
6. `shipit_publish` with `dry_run: true` — review the submission bundle.
   Real publishing requires Partner Center credentials and `confirm: true`,
   and is a human decision.
7. Repeat with the next idea. `shipit_factory` runs the pipeline across all
   projects concurrently; one failure never blocks the others.

## Boundaries

- FREEBUFF updates don't require factory changes: the contract is MCP tools +
  files on disk (`shipit.json`, `spec.json`, `store/listing.json`).
- SHIP IT does not assume undocumented FREEBUFF APIs. If FREEBUFF gains new
  integration points, they plug in beside MCP, not instead of it.
