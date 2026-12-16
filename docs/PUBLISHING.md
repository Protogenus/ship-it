# Publishing to the Microsoft Store

SHIP IT distinguishes these states and never conflates them:
`package_created → package_validated → submission_created →
submission_submitted → certification_passed → published`.
Only Microsoft can move you through the last two.

## Prerequisites (yours, not SHIP IT's)

- A Microsoft developer account in [Partner Center](https://partner.microsoft.com/dashboard)
  (individual/company registration; Microsoft's terms and any fee apply).
- The app name reserved in Partner Center, which gives you the real
  **Package/Identity/Name**, **Publisher**, and **Publisher display name**.

## Manual path (always works)

```bash
shipit package my-app
shipit publish my-app --dry-run
```

This produces `artifacts/my-app/store-submission.zip` containing the `.msix`,
logos, `submission.json` (listing metadata), and `SUBMIT.md` with exact steps.
First, put the reserved identity into the project's `shipit.json`
(or via the MCP tool `shipit_set_store_identity`) and re-run `shipit package`,
so the manifest matches Partner Center exactly.

You'll also need at least one screenshot (1366×768+) and a privacy policy URL
if the app collects data. Microsoft signs the package during certification.

## Automated path (official submission API)

1. Partner Center → Account settings → User management → Azure AD applications:
   associate an Azure AD app with the **Manager** role.
2. Set environment variables (never commit these):
   `SHIPIT_PARTNER_TENANT_ID`, `SHIPIT_PARTNER_CLIENT_ID`,
   `SHIPIT_PARTNER_CLIENT_SECRET`.
3. Record the reserved app's ID: MCP `shipit_set_store_identity` with `app_id`.
4. Publish explicitly:

```bash
shipit publish my-app --confirm
shipit status my-app
```

SHIP IT authenticates via Azure AD client credentials, creates a submission
through `manage.devcenter.microsoft.com/v1.0`, uploads the package to the
submission's upload URL, commits it, and records the submission ID. If
credentials or `app_id` are missing, it falls back to the manual bundle and
says so. Certification outcome is Microsoft's; check `shipit status`.

## Sideloading for local testing (Windows)

```powershell
# Dev certificate whose subject matches the manifest Publisher, then:
signtool sign /fd SHA256 /a /f dev-cert.pfx artifacts\my-app\*.msix
Add-AppxPackage artifacts\my-app\*.msix
```

On Windows with the SDK installed, `shipit package` automatically uses
`makeappx`, and signs when `signing_certificate` is set in `.shipit/config.json`.
