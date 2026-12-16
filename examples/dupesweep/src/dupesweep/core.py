"""DupeSweep core: find duplicate files by content hash, report reclaimable space.

Two-phase scan for speed: group by size first, hash only same-size candidates.
Read-only by design - DupeSweep reports, it never deletes.
"""
import hashlib, os
from collections import defaultdict
from pathlib import Path

def _hash_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()

def scan(root, min_size=1, follow_symlinks=False):
    root = Path(root)
    if not root.is_dir():
        raise ValueError(f"Not a directory: {root}")
    by_size = defaultdict(list)
    scanned = 0
    for dirpath, _dirs, filenames in os.walk(root, followlinks=follow_symlinks):
        for name in filenames:
            p = Path(dirpath) / name
            try:
                if p.is_symlink() and not follow_symlinks:
                    continue
                size = p.stat().st_size
            except OSError:
                continue
            scanned += 1
            if size >= min_size:
                by_size[size].append(p)
    groups = []
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        by_hash = defaultdict(list)
        for p in paths:
            try:
                by_hash[_hash_file(p)].append(p)
            except OSError:
                continue
        for digest, dupes in by_hash.items():
            if len(dupes) > 1:
                groups.append({
                    "sha256": digest, "size_bytes": size,
                    "files": sorted(str(p) for p in dupes),
                    "count": len(dupes),
                    "reclaimable_bytes": size * (len(dupes) - 1),
                })
    groups.sort(key=lambda g: -g["reclaimable_bytes"])
    return {
        "root": str(root), "files_scanned": scanned,
        "duplicate_groups": groups,
        "total_duplicate_files": sum(g["count"] - 1 for g in groups),
        "total_reclaimable_bytes": sum(g["reclaimable_bytes"] for g in groups),
    }

def human_size(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024
