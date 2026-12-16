"""CLI: focusforge log|stats|history|presets  (or --gui)"""
import argparse, os
from .core import PRESETS, FocusLog

def main(argv=None):
    p = argparse.ArgumentParser(prog="focusforge", description="Offline-first focus timer")
    p.add_argument("--gui", action="store_true")
    p.add_argument("--data", default=os.path.join(os.path.expanduser("~"), ".focusforge.json"))
    sub = p.add_subparsers(dest="cmd")
    log = sub.add_parser("log", help="Record a completed focus session")
    log.add_argument("minutes", type=int); log.add_argument("label", nargs="?", default="")
    sub.add_parser("stats", help="Today / week / streak / totals")
    sub.add_parser("history", help="Recent sessions")
    sub.add_parser("presets", help="Timer presets")
    a = p.parse_args(argv)
    if a.gui:
        from .gui import run_gui; return run_gui()
    if not a.cmd:
        p.print_help(); return 0
    store = FocusLog(a.data)
    if a.cmd == "log":
        s = store.record(a.minutes, a.label)
        print(f"Logged {s['minutes']} min focus" + (f" - {s['label']}" if s["label"] else ""))
    elif a.cmd == "stats":
        st = store.stats()
        print(f"Today: {st['today_minutes']} min | This week: {st['week_minutes']} min | "
              f"Streak: {st['streak_days']} day(s) | Total: {st['total_minutes']} min "
              f"in {st['total_sessions']} session(s)")
    elif a.cmd == "history":
        for s in store.history():
            print(s["date"], f"{s['minutes']}min", s["label"], "" if s["completed"] else "(abandoned)")
    elif a.cmd == "presets":
        for name, mins in PRESETS.items(): print(f"{name}: {mins} min")
    return 0
