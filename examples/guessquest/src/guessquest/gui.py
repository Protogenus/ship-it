"""GuessQuest desktop GUI — dark theme."""
from .core import Game

BG = "#0B1220"; SURFACE = "#151E32"; SURFACE2 = "#1C2942"; BORDER = "#26355A"
TEXT = "#F1F5F9"; MUTED = "#94A3B8"; ACCENT = "#8B5CF6"; ACCENT_DARK = "#6D28D9"
FONT = "Segoe UI"; MONO = "Consolas"

def _btn(parent, text, command, primary=False):
    import tkinter as tk
    return tk.Button(parent, text=text, command=command, relief="flat", bd=0,
                     cursor="hand2", font=(FONT, 10, "bold" if primary else "normal"),
                     bg=ACCENT if primary else SURFACE2, fg="white" if primary else TEXT,
                     activebackground=ACCENT_DARK if primary else BORDER,
                     activeforeground="white", padx=16, pady=8)

def _entry(parent, width=40, mono=False, justify="left"):
    import tkinter as tk
    return tk.Entry(parent, width=width, justify=justify, relief="flat", bd=0,
                    bg=SURFACE2, fg=TEXT, insertbackground=TEXT,
                    font=(MONO if mono else FONT, 11),
                    highlightthickness=1, highlightbackground=BORDER,
                    highlightcolor=ACCENT)

def _label(parent, text, size=11, color=TEXT, bold=False, bg=None):
    import tkinter as tk
    return tk.Label(parent, text=text, bg=bg or BG, fg=color,
                    font=(FONT, size, "bold" if bold else "normal"))

def _header(parent, title, subtitle):
    import tkinter as tk
    _label(parent, title, size=22, bold=True).pack(anchor="w", padx=24, pady=(20, 0))
    _label(parent, subtitle, size=10, color=MUTED).pack(anchor="w", padx=24, pady=(2, 12))
    tk.Frame(parent, bg=ACCENT, height=3).pack(fill="x", padx=24, pady=(0, 16))

def run_gui():
    import tkinter as tk
    root = tk.Tk(); root.title("GuessQuest"); root.geometry("460x480"); root.configure(bg=BG)
    _App(root, tk); root.mainloop(); return 0

class _App:
    def __init__(self, root, tk):
        self.tk = tk; self.game = Game()
        _header(root, "GuessQuest", "Crack the number. Fewer guesses, bigger score.")
        self.prompt = _label(root, f"I'm thinking of a number from 1 to {self.game.max_n}",
                             size=12, color=MUTED)
        self.prompt.pack(pady=(6, 14))
        self.entry = _entry(root, width=12, justify="center")
        self.entry.config(font=(FONT, 28, "bold"))
        self.entry.pack(ipady=8)
        self.entry.bind("<Return>", lambda _e: self._guess())
        self.entry.focus_set()
        self.status = _label(root, "Make your first guess", size=12)
        self.status.pack(pady=16)
        row = tk.Frame(root, bg=BG); row.pack()
        _btn(row, "Guess", self._guess, primary=True).pack(side="left", padx=4)
        _btn(row, "New game", self._reset).pack(side="left", padx=4)
        self.meta = _label(root, "Attempts: 0", size=10, color=MUTED)
        self.meta.pack(pady=14)
    def _reset(self):
        self.game = Game(); self.entry.delete(0, "end")
        self.status.config(text="Make your first guess", fg=TEXT)
        self.meta.config(text="Attempts: 0"); self.entry.focus_set()
    def _guess(self):
        try:
            result = self.game.guess(int(self.entry.get()))
        except ValueError as e:
            self.status.config(text=str(e), fg="#FCA5A5"); return
        self.entry.delete(0, "end")
        messages = {"correct": (f"🎉 Correct! Score {self.game.score}", "#6EE7B7"),
                    "too_low": ("Too low — go higher ↑", TEXT),
                    "too_high": ("Too high — go lower ↓", TEXT),
                    "already_won": ("You already won — start a new game", MUTED)}
        text, color = messages.get(result, (result, TEXT))
        self.status.config(text=text, fg=color)
        self.meta.config(text=f"Attempts: {self.game.attempts}")
