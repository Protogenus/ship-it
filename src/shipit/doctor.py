"""Environment diagnostics: which toolchains exist, what each unlocks."""
from __future__ import annotations
import platform, shutil, sys
from .util import run_cmd

TOOLS = [
    ("python3", "Python archetypes (utility/offline-first/game), CLI, MCP, dashboard", ["--version"]),
    ("git", "Checkpoints / repair recovery", ["--version"]),
    ("dotnet", ".NET + WinUI 3 builds and tests", ["--version"]),
    ("cargo", "Tauri / Rust builds", ["--version"]),
    ("cmake", "Native C++ builds", ["--version"]),
    ("makeappx", "Windows SDK MSIX packing (Windows only)", []),
    ("signtool", "MSIX signing (Windows SDK; note: Mozilla signtool is a different tool)", []),
    ("pwsh", "PowerShell automation on Windows", ["--version"]),
]

def doctor():
    tools = []
    for name, purpose, args in TOOLS:
        path = shutil.which(name) or (sys.executable if name == "python3" else None)
        version = None
        if path and args:
            r = run_cmd([path, *args], timeout=15)
            version = (r["stdout"] or r["stderr"]).strip().splitlines()[0] if (r["stdout"] or r["stderr"]).strip() else None
        tools.append({"tool": name, "found": bool(path), "path": path, "version": version, "purpose": purpose})
    on_windows = platform.system() == "Windows"
    return {"platform": platform.platform(), "python": sys.version.split()[0], "windows": on_windows,
            "tools": tools,
            "capabilities": {
                "generate_apps": True, "python_builds": True, "tests": True,
                "msix_package_layout_and_validation": True,
                "msix_signing": on_windows and bool(shutil.which("signtool")),
                "dotnet_builds": bool(shutil.which("dotnet")),
                "tauri_builds": bool(shutil.which("cargo")),
                "store_publish_api": "requires Partner Center credentials in env (see docs/PUBLISHING.md)"},
            "notes": [] if on_windows else [
                "Not running on Windows: .NET/WinUI/native compilation and MSIX signing need a Windows machine with the Windows SDK. SHIP IT still generates those projects, builds/tests Python archetypes, and produces + validates MSIX packages."]}
