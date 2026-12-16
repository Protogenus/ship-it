"""CLI: dupesweep scan <folder> [--min-size BYTES] [--json]  (or --gui)"""
import argparse, json
from .core import human_size, scan

def main(argv=None):
    p = argparse.ArgumentParser(prog="dupesweep", description="Duplicate file finder (read-only)")
    p.add_argument("--gui", action="store_true")
    sub = p.add_subparsers(dest="cmd")
    s = sub.add_parser("scan", help="Scan a folder for duplicates")
    s.add_argument("folder"); s.add_argument("--min-size", type=int, default=1)
    s.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    if a.gui:
        from .gui import run_gui; return run_gui()
    if not a.cmd:
        p.print_help(); return 0
    result = scan(a.folder, min_size=a.min_size)
    if a.json:
        print(json.dumps(result, indent=2)); return 0
    print(f"Scanned {result['files_scanned']} files in {result['root']}")
    for g in result["duplicate_groups"]:
        print(f"\n{g['count']} copies x {human_size(g['size_bytes'])} "
              f"(reclaim {human_size(g['reclaimable_bytes'])})  sha256:{g['sha256'][:12]}...")
        for f in g["files"]:
            print(f"  {f}")
    print(f"\n{result['total_duplicate_files']} duplicate file(s), "
          f"{human_size(result['total_reclaimable_bytes'])} reclaimable. "
          "DupeSweep never deletes - review and remove copies yourself.")
    return 0
