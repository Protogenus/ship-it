"""CLI: python -m guessquest [--level easy|normal|hard]"""
import argparse
from .core import Game
def main(argv=None):
    p = argparse.ArgumentParser(prog="guessquest"); p.add_argument("--level", default="normal", choices=list(Game.LEVELS))
    p.add_argument("--gui", action="store_true"); a = p.parse_args(argv)
    if a.gui:
        from .gui import run_gui; return run_gui()
    g = Game(a.level); print(f"GuessQuest: guess 1..{g.max_n}")
    while not g.won:
        try: v = int(input("guess> "))
        except (ValueError, EOFError): print("Enter a whole number."); continue
        print(g.guess(v))
    print(f"Won in {g.attempts} attempts. Score {g.score}"); return 0
