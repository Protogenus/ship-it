"""Shared utilities: safe paths, subprocess, logging, PNG generation."""
from __future__ import annotations
import hashlib, json, os, re, struct, subprocess, time, zlib
from pathlib import Path

class ShipItError(Exception):
    """User-facing error with a stable machine-readable code."""
    def __init__(self, message, code="error"):
        super().__init__(message); self.code = code

def slugify(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    if not s: raise ShipItError(f"Invalid name: {name!r}", "invalid_name")
    return s

def pascal(name: str) -> str:
    parts = re.split(r"[^A-Za-z0-9]+", name.strip())
    out = "".join(p[:1].upper() + p[1:] for p in parts if p)
    if not out or out[0].isdigit(): out = "App" + out
    return out

def safe_join(base: Path, *parts: str) -> Path:
    """Join and guarantee the result stays inside base (path-traversal guard)."""
    base = Path(base).resolve()
    target = (base.joinpath(*parts)).resolve()
    if target != base and base not in target.parents:
        raise ShipItError(f"Path escapes workspace: {target}", "path_escape")
    return target

def run_cmd(argv, cwd=None, timeout=600, env=None):
    """Run a command without a shell. Returns dict; never raises on nonzero exit."""
    if not argv or not all(isinstance(a, str) for a in argv):
        raise ShipItError("argv must be a non-empty list of strings", "invalid_argv")
    started = time.time()
    try:
        p = subprocess.run(argv, cwd=str(cwd) if cwd else None, timeout=timeout,
                           capture_output=True, text=True, env={**os.environ, **(env or {})})
        return {"argv": argv, "exit_code": p.returncode, "stdout": p.stdout[-20000:],
                "stderr": p.stderr[-20000:], "duration_s": round(time.time()-started, 3),
                "ok": p.returncode == 0}
    except FileNotFoundError:
        return {"argv": argv, "exit_code": 127, "stdout": "", "ok": False,
                "stderr": f"Executable not found: {argv[0]}", "duration_s": round(time.time()-started,3)}
    except subprocess.TimeoutExpired as e:
        return {"argv": argv, "exit_code": 124, "stdout": (e.stdout or b"").decode(errors="replace")[-20000:] if isinstance(e.stdout, bytes) else (e.stdout or ""),
                "stderr": f"Timed out after {timeout}s", "ok": False, "duration_s": round(time.time()-started,3)}

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""): h.update(chunk)
    return h.hexdigest()

def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

def read_json(path: Path, default=None):
    try: return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception: return default

def make_png(path: Path, size: int, rgb=(0, 120, 212), label_rgb=(255,255,255)) -> None:
    """Generate a real RGB PNG (solid tile with a lighter inner square) using only stdlib."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    m = size // 4
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            inner = m <= x < size-m and m <= y < size-m
            row += bytes(label_rgb if inner else rgb)
        rows.append(bytes(row))
    raw = b"".join(rows)
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw))
           + chunk(b"IEND", b""))
    path.write_bytes(png)

def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
