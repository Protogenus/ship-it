"""CLI: passforge password|passphrase|strength  (or --gui)"""
import argparse
from .core import CLASSES, generate_passphrase, generate_password, strength

def main(argv=None):
    p = argparse.ArgumentParser(prog="passforge", description="Offline password generator")
    p.add_argument("--gui", action="store_true")
    sub = p.add_subparsers(dest="cmd")
    pw = sub.add_parser("password", help="Generate a password")
    pw.add_argument("--length", type=int, default=20)
    pw.add_argument("--classes", default="lower,upper,digits,symbols",
                    help="Comma-separated: " + ",".join(CLASSES))
    pw.add_argument("--count", type=int, default=1)
    pp = sub.add_parser("passphrase", help="Generate a passphrase")
    pp.add_argument("--words", type=int, default=5); pp.add_argument("--count", type=int, default=1)
    st = sub.add_parser("strength", help="Estimate strength of a secret (not stored)")
    st.add_argument("secret")
    a = p.parse_args(argv)
    if a.gui:
        from .gui import run_gui; return run_gui()
    if not a.cmd:
        # Default action: one strong password.
        secret = generate_password(); print(secret)
        s = strength(secret); print(f"({s['label']}, ~{s['entropy_bits']} bits)")
        return 0
    if a.cmd == "password":
        for _ in range(a.count):
            secret = generate_password(a.length, tuple(a.classes.split(",")))
            s = strength(secret); print(f"{secret}  ({s['label']}, ~{s['entropy_bits']} bits)")
    elif a.cmd == "passphrase":
        for _ in range(a.count):
            secret = generate_passphrase(a.words)
            s = strength(secret); print(f"{secret}  ({s['label']}, ~{s['entropy_bits']} bits)")
    elif a.cmd == "strength":
        s = strength(a.secret)
        print(f"{s['label']}: ~{s['entropy_bits']} bits, {s['length']} characters")
    return 0
