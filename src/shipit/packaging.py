"""MSIX packaging engine.

Generates a standards-shaped MSIX package: AppxManifest.xml, assets, payload,
[Content_Types].xml and AppxBlockMap.xml with real SHA-256 block hashes
(64 KiB blocks, per the MSIX/OPC spec). On Windows with the SDK present it
prefers `makeappx pack` and can sign with `signtool` when a certificate is
configured. Off Windows it produces the same package layout unsigned and says
so plainly — Store submission still requires the identity reserved in Partner
Center and Microsoft's signing during certification.
"""
from __future__ import annotations
import base64, hashlib, platform, shutil, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from .build import _manifest
from .util import ShipItError, now_iso, run_cmd, sha256_file

BLOCK = 65536

def _version4(v: str) -> str:
    parts = (v.split(".") + ["0", "0", "0", "0"])[:4]
    return ".".join(str(int(p)) if p.isdigit() else "0" for p in parts)

def manifest_xml(m, description):
    ident = m["identity"]; arch = m.get("architecture", "x64")
    return f'''<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap rescap">
  <Identity Name="{escape(ident['package_name'])}" Publisher="{escape(ident['publisher'])}"
            Version="{_version4(m['version'])}" ProcessorArchitecture="{arch}" />
  <Properties>
    <DisplayName>{escape(m['name'])}</DisplayName>
    <PublisherDisplayName>{escape(ident['publisher_display_name'])}</PublisherDisplayName>
    <Logo>assets\\StoreLogo.png</Logo>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.17763.0" MaxVersionTested="10.0.26100.0" />
  </Dependencies>
  <Resources><Resource Language="en-us" /></Resources>
  <Applications>
    <Application Id="App" Executable="{escape(m['executable'])}" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="{escape(m['name'])}" Description="{escape(description[:200])}"
        BackgroundColor="transparent" Square150x150Logo="assets\\Square150x150Logo.png"
        Square44x44Logo="assets\\Square44x44Logo.png">
        <uap:DefaultTile Wide310x150Logo="assets\\Wide310x150Logo.png" />
      </uap:VisualElements>
    </Application>
  </Applications>
  <Capabilities>
    <rescap:Capability Name="runFullTrust" />
  </Capabilities>
</Package>
'''

def _blockmap(files: dict[str, bytes]) -> str:
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           '<BlockMap xmlns="http://schemas.microsoft.com/appx/2010/blockmap" '
           'HashMethod="http://www.w3.org/2001/04/xmlenc#sha256">']
    for name in sorted(files):
        data = files[name]
        out.append(f'  <File Name="{escape(name)}" Size="{len(data)}">')
        for i in range(0, max(len(data), 1), BLOCK):
            block = data[i:i+BLOCK]
            digest = base64.b64encode(hashlib.sha256(block).digest()).decode()
            out.append(f'    <Block Hash="{digest}" Size="{len(block)}" />')
            if not data: break
        out.append("  </File>")
    out.append("</BlockMap>")
    return "\n".join(out) + "\n"

def _content_types(names) -> str:
    exts = sorted({Path(n).suffix.lower().lstrip(".") for n in names if Path(n).suffix})
    types = {"xml": "application/xml", "png": "image/png", "exe": "application/x-msdownload",
             "dll": "application/x-msdownload", "pyz": "application/octet-stream",
             "json": "application/json"}
    rows = "".join(f'<Default Extension="{e}" ContentType="{types.get(e, "application/octet-stream")}"/>'
                   for e in exts)
    return ('<?xml version="1.0" encoding="utf-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            + rows + "</Types>")

def package_app(ws, ref):
    project = ws.registry.get(ref); pdir = Path(project["source_dir"]); m = _manifest(pdir)
    payload = pdir / "dist" / m["executable"]
    if not payload.exists():
        raise ShipItError(f"Build artifact missing: {payload}. Run `shipit build {project['slug']}` first.",
                          "not_built")
    layout = ws.artifacts_dir / project["slug"] / "package-layout"
    if layout.exists(): shutil.rmtree(layout)
    (layout / "assets").mkdir(parents=True)
    shutil.copy2(payload, layout / m["executable"])
    for asset in (pdir / "assets").glob("*.png"):
        shutil.copy2(asset, layout / "assets" / asset.name)
    (layout / "AppxManifest.xml").write_text(manifest_xml(m, project["description"]), encoding="utf-8")

    out = ws.artifacts_dir / project["slug"] / f"{m['identity']['package_name']}_{_version4(m['version'])}_{m.get('architecture','x64')}.msix"
    out.parent.mkdir(parents=True, exist_ok=True)
    signed = False; method = "shipit-opc"
    if platform.system() == "Windows" and shutil.which("makeappx"):
        r = run_cmd(["makeappx", "pack", "/d", str(layout), "/p", str(out), "/o"], timeout=300)
        if not r["ok"]:
            raise ShipItError(f"makeappx failed: {r['stderr'] or r['stdout']}", "pack_failed")
        method = "makeappx"
        cert = ws.config.get("signing_certificate")
        if cert and shutil.which("signtool"):
            r = run_cmd(["signtool", "sign", "/fd", "SHA256", "/a", "/f", cert, str(out)], timeout=300)
            signed = r["ok"]
    else:
        files = {}
        for p in sorted(layout.rglob("*")):
            if p.is_file():
                files[str(p.relative_to(layout)).replace("/", "\\")] = p.read_bytes()
        files["AppxBlockMap.xml"] = _blockmap(
            {k: v for k, v in files.items()}).encode()
        files["[Content_Types].xml"] = _content_types(files).encode()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for name in sorted(files):
                z.writestr(name.replace("\\", "/"), files[name])
    validation = validate_package(out)
    result = {"project": project["slug"], "package": str(out), "method": method,
              "signed": signed, "sha256": sha256_file(out), "size_bytes": out.stat().st_size,
              "validation": validation, "packaged_at": now_iso(),
              "notes": [] if signed else [
                  "Package is unsigned. For local sideloading, sign on Windows with signtool + a dev certificate whose subject matches the manifest Publisher. For the Microsoft Store, use the identity reserved in Partner Center; Microsoft signs during certification."]}
    ws.registry.record(project["slug"], "package",
                       "passed" if validation["ok"] else "failed",
                       {"package": str(out), "sha256": result["sha256"], "signed": signed})
    if validation["ok"]: ws.registry.update(project["slug"], status="packaged")
    return result

def validate_package(path) -> dict:
    path = Path(path); errors, warnings = [], []
    if not path.exists(): return {"ok": False, "errors": [f"Package not found: {path}"], "warnings": []}
    try: z = zipfile.ZipFile(path)
    except zipfile.BadZipFile: return {"ok": False, "errors": ["Not a valid zip/MSIX container"], "warnings": []}
    names = z.namelist()
    for required in ("AppxManifest.xml", "AppxBlockMap.xml", "[Content_Types].xml"):
        if required not in names: errors.append(f"Missing {required}")
    identity = {}
    if "AppxManifest.xml" in names:
        try:
            root = ET.fromstring(z.read("AppxManifest.xml"))
            ns = {"f": "http://schemas.microsoft.com/appx/manifest/foundation/windows10"}
            ident = root.find("f:Identity", ns)
            identity = dict(ident.attrib) if ident is not None else {}
            for attr in ("Name", "Publisher", "Version"):
                if not identity.get(attr): errors.append(f"Manifest Identity missing {attr}")
            app = root.find(".//f:Application", ns)
            exe = app.get("Executable") if app is not None else None
            if not exe: errors.append("Manifest has no Application Executable")
            elif exe.replace("\\", "/") not in names:
                errors.append(f"Executable '{exe}' not present in package")
            if not any(n.lower().endswith(".png") for n in names):
                warnings.append("No logo assets in package")
        except ET.ParseError as e:
            errors.append(f"AppxManifest.xml is not valid XML: {e}")
    if "AppxBlockMap.xml" in names:
        try:
            root = ET.fromstring(z.read("AppxBlockMap.xml"))
            ns = {"b": "http://schemas.microsoft.com/appx/2010/blockmap"}
            for f in root.findall("b:File", ns):
                name = f.get("Name", "").replace("\\", "/")
                if name not in names:
                    errors.append(f"BlockMap lists missing file {name}"); continue
                data = z.read(name)
                if int(f.get("Size", -1)) != len(data):
                    errors.append(f"BlockMap size mismatch for {name}")
                blocks = f.findall("b:Block", ns)
                for i, b in enumerate(blocks):
                    expect = base64.b64encode(hashlib.sha256(data[i*BLOCK:(i+1)*BLOCK]).digest()).decode()
                    if b.get("Hash") != expect:
                        errors.append(f"BlockMap hash mismatch for {name} block {i}")
        except ET.ParseError as e:
            errors.append(f"AppxBlockMap.xml is not valid XML: {e}")
    if "AppxSignature.p7x" not in names:
        warnings.append("Unsigned package (no AppxSignature.p7x) — expected before Store certification / dev signing")
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "identity": identity, "files": names}
