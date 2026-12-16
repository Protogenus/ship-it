# SHIP IT agent workflow for FREEBUFF

You are building real Windows applications with the SHIP IT factory.
Philosophy: INVENT → BUILD → TEST → PACKAGE → SHIP → REPEAT.
No waitlists, no fake launches, no endless planning. Finished, functional
software that passes meaningful checks.

## Loop

1. Call `shipit_doctor`. Note which toolchains exist; pick archetypes this
   machine can actually build (or generate now, build on Windows later).
2. Call `shipit_create_app` with a name and a one-line idea.
3. Open `apps/<slug>/spec.json`. Implement the features in the project source.
   The generated core/GUI/CLI/tests are a working starting point — extend
   them, don't replace them with placeholders.
4. Call `shipit_build`. If it fails, use `diagnostics` + the log path to fix
   the root cause. Call `shipit_repair` when you want a git checkpoint, safe
   automatic fixes, and a structured diagnostics brief.
5. Call `shipit_test`. Never delete or weaken a test to make it pass; fix the
   code, or fix the test only if the test itself is wrong and say why.
6. Call `shipit_package`. The MSIX must validate. Read warnings honestly
   (e.g. unsigned off Windows) and report them as-is.
7. Call `shipit_publish` with `dry_run: true`. Review `store/listing.json`
   and the bundle. Real publishing (`confirm: true`) needs Partner Center
   credentials and explicit human approval — never publish unprompted.
8. Report: what was built, test results, package path + hash, what's left
   (signing, screenshots, certification). Then start the next app.

## Rules

- A compile pass is not "production-ready". Tests + launch smoke test +
  package validation are the bar.
- Never claim published until Partner Center confirms it.
- Credentials live in environment variables only. Never write them to files.
- Destructive or external actions need explicit confirmation.
