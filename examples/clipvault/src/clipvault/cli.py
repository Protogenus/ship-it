"""CLI: python -m clipvault add|list|search|pin|delete ...  (or --gui)"""
import argparse, os
from .core import EntryStore
def main(argv=None):
    p = argparse.ArgumentParser(prog="clipvault"); p.add_argument("--gui", action="store_true")
    p.add_argument("--data", default=os.path.join(os.path.expanduser("~"), ".clipvault.json"))
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("add").add_argument("text"); sub.add_parser("list")
    s = sub.add_parser("search"); s.add_argument("query")
    for c in ("pin", "delete"): sub.add_parser(c).add_argument("id")
    a = p.parse_args(argv)
    if a.gui or not a.cmd:
        if a.gui:
            from .gui import run_gui; return run_gui()
        p.print_help(); return 0
    store = EntryStore(a.data)
    if a.cmd == "add": print(store.add(a.text)["id"])
    elif a.cmd == "list":
        for e in store.search(): print(e["id"], "📌" if e["pinned"] else " ", e["text"])
    elif a.cmd == "search":
        for e in store.search(a.query): print(e["id"], e["text"])
    elif a.cmd == "pin": print(store.toggle_pin(a.id))
    elif a.cmd == "delete": store.delete(a.id); print("deleted")
    return 0
