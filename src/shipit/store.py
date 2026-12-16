"""Microsoft Store / Partner Center publishing.

Uses the official Microsoft Store submission API
(https://manage.devcenter.microsoft.com/v1.0/my/applications/...) with Azure AD
client-credentials auth. Credentials come from the environment only:
  SHIPIT_PARTNER_TENANT_ID, SHIPIT_PARTNER_CLIENT_ID, SHIPIT_PARTNER_CLIENT_SECRET
and the app must already be reserved in Partner Center (store identity with
`app_id`). Without credentials, `publish --dry-run` produces a complete manual
submission bundle. Nothing here ever claims "published" without Microsoft
confirming it.
"""
from __future__ import annotations
import json, os, shutil, urllib.parse, urllib.request, zipfile
from pathlib import Path
from .util import ShipItError, now_iso, read_json, write_json

API = "https://manage.devcenter.microsoft.com/v1.0/my/applications"
STATES = ["package_created", "package_validated", "submission_created",
          "submission_submitted", "certification_passed", "published"]

def _credentials():
    vals = {k: os.environ.get(f"SHIPIT_PARTNER_{k}") for k in ("TENANT_ID", "CLIENT_ID", "CLIENT_SECRET")}
    return vals if all(vals.values()) else None

def _token(creds):
    body = urllib.parse.urlencode({
        "grant_type": "client_credentials", "client_id": creds["CLIENT_ID"],
        "client_secret": creds["CLIENT_SECRET"],
        "resource": "https://manage.devcenter.microsoft.com"}).encode()
    req = urllib.request.Request(
        f"https://login.microsoftonline.com/{creds['TENANT_ID']}/oauth2/token", data=body)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["access_token"]

def _api(token, method, path, payload=None):
    req = urllib.request.Request(API + path, method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise ShipItError(f"Partner Center API {method} {path} -> HTTP {e.code}: "
                          f"{e.read().decode(errors='replace')[:500]}", "partner_center")

def submission_bundle(ws, ref):
    """Everything a human (or the API) needs to submit, in one folder + zip."""
    project = ws.registry.get(ref); pdir = Path(project["source_dir"])
    listing = read_json(pdir / "store" / "listing.json", {})
    pkgs = sorted((ws.artifacts_dir / project["slug"]).glob("*.msix"))
    if not pkgs:
        raise ShipItError("No .msix package found. Run `shipit package` first.", "not_packaged")
    bundle = ws.artifacts_dir / project["slug"] / "store-submission"
    if bundle.exists(): shutil.rmtree(bundle)
    (bundle / "assets").mkdir(parents=True)
    shutil.copy2(pkgs[-1], bundle / pkgs[-1].name)
    for a in (pdir / "assets").glob("*.png"):
        shutil.copy2(a, bundle / "assets" / a.name)
    submission = {
        "applicationCategory": listing.get("category", "Utilities & tools"),
        "listings": {"en-us": {"baseListing": {
            "title": listing.get("name", project["name"]),
            "description": listing.get("description", project["description"]),
            "shortDescription": listing.get("short_description", "")[:200],
            "keywords": listing.get("keywords", []),
            "privacyPolicy": listing.get("privacy_policy_url", ""),
            "supportContact": listing.get("support_url", "")}}},
        "package": pkgs[-1].name, "generated_at": now_iso(),
        "state": "package_validated"}
    write_json(bundle / "submission.json", submission)
    (bundle / "SUBMIT.md").write_text(f"""# Submit {project['name']} to the Microsoft Store

1. Reserve the app name in [Partner Center](https://partner.microsoft.com/dashboard)
   (Apps and games > New product > MSIX or PWA app). Copy the reserved
   **Package/Identity/Name**, **Publisher**, and **Publisher display name**
   into this project's `shipit.json`, then re-run `shipit package`.
2. Upload `{pkgs[-1].name}` under Packages.
3. Paste the listing text from `submission.json`; upload logos from `assets/`
   and at least one screenshot (1366x768 or larger).
4. Set pricing/availability, age ratings, and submit for certification.

Or automate it: set SHIPIT_PARTNER_TENANT_ID / _CLIENT_ID / _CLIENT_SECRET
(Partner Center > Account settings > User management > Azure AD applications)
and the app's `app_id` in the registry, then `shipit publish {project['slug']}`.
""", encoding="utf-8")
    zip_path = bundle.with_suffix(".zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(bundle.rglob("*")):
            if p.is_file(): z.write(p, p.relative_to(bundle.parent))
    ws.registry.record(project["slug"], "publish", "bundle_created", {"bundle": str(zip_path)})
    return {"project": project["slug"], "state": "package_validated",
            "bundle": str(bundle), "bundle_zip": str(zip_path), "submission": submission}

def publish_app(ws, ref, dry_run=False, confirm=False):
    project = ws.registry.get(ref)
    bundle = submission_bundle(ws, ref)
    if dry_run:
        return {**bundle, "dry_run": True,
                "message": "Submission bundle ready. Nothing was sent to Microsoft."}
    creds = _credentials()
    app_id = (project.get("store_identity") or {}).get("app_id")
    if not creds or not app_id:
        return {**bundle, "dry_run": False, "state": "package_validated",
                "message": "Partner Center credentials and/or store app_id not configured; "
                           "manual submission bundle produced instead. See SUBMIT.md in the bundle. "
                           "Nothing was published."}
    if not confirm:
        raise ShipItError("Publishing is an external, hard-to-reverse action. Re-run with --confirm.",
                          "confirmation_required")
    token = _token(creds)
    created = _api(token, "POST", f"/{app_id}/submissions")
    sub_id = created["id"]
    ws.registry.record(ref, "publish", "submission_created", {"submission_id": sub_id})
    # Upload package to the submission's file-upload SAS URL, then commit.
    pkg = Path(bundle["bundle"]) / bundle["submission"]["package"]
    upload_url = created.get("fileUploadUrl")
    if upload_url:
        req = urllib.request.Request(upload_url, data=pkg.read_bytes(), method="PUT",
                                     headers={"x-ms-blob-type": "BlockBlob"})
        with urllib.request.urlopen(req, timeout=600):
            pass
    _api(token, "PUT", f"/{app_id}/submissions/{sub_id}", bundle["submission"])
    _api(token, "POST", f"/{app_id}/submissions/{sub_id}/commit")
    ws.registry.record(ref, "publish", "submission_submitted", {"submission_id": sub_id})
    ws.registry.update(ref, status="submitted")
    return {"project": project["slug"], "state": "submission_submitted",
            "submission_id": sub_id,
            "message": "Submitted to Partner Center. Certification is Microsoft's decision; "
                       "check status with `shipit status` / publish status. Not yet published."}

def publish_status(ws, ref):
    project = ws.registry.get(ref)
    creds = _credentials(); app_id = (project.get("store_identity") or {}).get("app_id")
    history = ws.registry.history(ref, kind="publish", limit=5)
    if not creds or not app_id:
        return {"project": project["slug"], "state": "unknown_without_credentials",
                "history": history,
                "message": "Configure Partner Center credentials + app_id to query live status."}
    token = _token(creds)
    app = _api(token, "GET", f"/{app_id}")
    return {"project": project["slug"], "partner_center": app, "history": history}
