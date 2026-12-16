"""Application generation engine: idea -> complete project on disk."""
from __future__ import annotations
import json
from pathlib import Path
from .archetypes import ARCHETYPES, select_archetype, template_files
from .util import ShipItError, make_png, pascal, run_cmd, safe_join, slugify, write_json

def create_app(ws, name, description="", archetype=None, idea=None, version="1.0.0", git=True):
    description = description or (idea or f"{name} — a Windows application built with SHIP IT.")
    arch = select_archetype(idea or description, archetype)
    slug = slugify(name)
    ws.init()
    dest = safe_join(ws.apps_dir, slug)
    if dest.exists() and any(dest.iterdir()):
        raise ShipItError(f"Directory already exists and is not empty: {dest}", "exists")
    dest.mkdir(parents=True, exist_ok=True)

    files = template_files(arch, name, description)
    spec = {"name": name, "slug": slug, "description": description, "idea": idea or description,
            "archetype": arch, "stack": ARCHETYPES[arch]["stack"], "version": version,
            "features": _features(idea or description), "target": "Windows 10/11 (x64)",
            "distribution": "Microsoft Store (MSIX)"}
    files["spec.json"] = json.dumps(spec, indent=2) + "\n"
    files["shipit.json"] = json.dumps({
        "name": name, "slug": slug, "version": version, "archetype": arch,
        "identity": {"package_name": f"ShipIt.{pascal(name)}",
                     "publisher": ws.config["publisher"],
                     "publisher_display_name": ws.config["publisher_display_name"]},
        "architecture": ws.config.get("architecture", "x64"),
        "executable": _executable(arch, name, slug)}, indent=2) + "\n"
    files["README.md"] = f"""# {name}

{description}

Built with [SHIP IT](../../README.md) ({arch} archetype, {ARCHETYPES[arch]['stack']}).

## Develop
- Build:  `shipit build {slug}`
- Test:   `shipit test {slug}`
- Package (MSIX): `shipit package {slug}`
- Store submission bundle: `shipit publish {slug} --dry-run`

See `spec.json` for the application specification and `store/listing.json`
for Microsoft Store listing metadata.
"""
    files[".gitignore"] = "__pycache__/\n*.pyc\nbin/\nobj/\ntarget/\ndist/\n.shipit/\n*.msix\n"
    files["store/listing.json"] = json.dumps({
        "name": name, "short_description": description[:200],
        "description": description, "keywords": _keywords(name, description),
        "category": "Utilities & tools" if arch != "game" else "Games",
        "privacy_policy_url": "", "support_url": "", "screenshots": []}, indent=2) + "\n"
    for rel, content in files.items():
        p = safe_join(dest, rel); p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    # Real PNG assets at Store/MSIX sizes.
    for fname, size in [("StoreLogo.png", 50), ("Square150x150Logo.png", 150),
                        ("Square44x44Logo.png", 44), ("Wide310x150Logo.png", 310)]:
        make_png(dest / "assets" / fname, size)
    project = ws.registry.create_project(name, slug, description,
                "game" if arch == "game" else "application", arch,
                ARCHETYPES[arch]["stack"], dest, version)
    if git:
        run_cmd(["git", "init", "-q"], cwd=dest)
        run_cmd(["git", "add", "-A"], cwd=dest)
        run_cmd(["git", "-c", "user.email=shipit@local", "-c", "user.name=SHIP IT",
                 "commit", "-qm", f"Initial commit: {name} ({arch})"], cwd=dest)
        ws.registry.update(slug, git_repo=str(dest))
    return {**project, "spec": spec, "path": str(dest)}

def _executable(arch, name, slug):
    return {"utility": f"{slug}.pyz", "offline-first": f"{slug}.pyz", "game": f"{slug}.pyz",
            "dotnet": f"{pascal(name)}.exe", "winui": f"{pascal(name)}.exe",
            "tauri": f"{slug}.exe", "native": f"{pascal(name)}.exe"}[arch]

def _features(text):
    t = text.lower(); feats = []
    for key, label in [("search", "Search"), ("pin", "Pinned entries"), ("keyboard", "Keyboard shortcuts"),
                       ("offline", "Offline-first storage"), ("history", "History"),
                       ("export", "Export"), ("dark", "Dark mode"), ("sync", "Sync")]:
        if key in t: feats.append(label)
    return feats or ["Core workflow", "Clean desktop UI", "Local persistence"]

def _keywords(name, description):
    words = [w.strip(".,").lower() for w in (name + " " + description).split() if len(w) > 3]
    seen = []
    for w in words:
        if w not in seen: seen.append(w)
    return seen[:10]
