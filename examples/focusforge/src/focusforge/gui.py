"""FocusForge desktop GUI — dark theme."""
import os
from .core import PRESETS, FocusLog, Timer

BG = "#0B1220"; SURFACE = "#151E32"; SURFACE2 = "#1C2942"; BORDER = "#26355A"
TEXT = "#F1F5F9"; MUTED = "#94A3B8"; ACCENT = "#F97316"; ACCENT_DARK = "#C2410C"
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
    root = tk.Tk(); root.title("FocusForge"); root.geometry("540x520"); root.configure(bg=BG)
    _App(root, tk); root.mainloop(); return 0

class _App:
    def __init__(self, root, tk):
        self.tk = tk; self.root = root
        self.log = FocusLog(os.path.join(os.path.expanduser("~"), ".focusforge.json"))
        self.minutes = PRESETS["pomodoro"]; self.timer = Timer(self.minutes)
        _header(root, "FocusForge", "One session at a time. Build the streak.")
        card = tk.Frame(root, bg=SURFACE, highlightthickness=1, highlightbackground=BORDER)
        card.pack(fill="x", padx=24, pady=(2, 16))
        self.display = tk.Label(card, text=self.timer.display, bg=SURFACE, fg=TEXT,
                                font=(FONT, 64, "bold"))
        self.display.pack(pady=(18, 4))
        self.state = tk.Label(card, text="Ready", bg=SURFACE, fg=MUTED, font=(FONT, 11))
        self.state.pack(pady=(0, 18))
        row = tk.Frame(root, bg=BG); row.pack()
        for name, mins in PRESETS.items():
            _btn(row, f"{name} · {mins}m", lambda m=mins: self._preset(m)).pack(side="left", padx=3)
        row2 = tk.Frame(root, bg=BG); row2.pack(pady=14)
        self.toggle = _btn(row2, "▶  Start focus", self._toggle, primary=True)
        self.toggle.pack(side="left", padx=4)
        _btn(row2, "Reset", lambda: self._preset(self.minutes)).pack(side="left", padx=4)
        self.status = _label(root, self._stats_text(), size=10, color=MUTED)
        self.status.pack(pady=4)
        self.root.after(1000, self._tick)
    def _stats_text(self):
        st = self.log.stats()
        return f"Today {st['today_minutes']} min  ·  Week {st['week_minutes']} min  ·  🔥 {st['streak_days']} day streak"
    def _preset(self, minutes):
        self.minutes = minutes; self.timer = Timer(minutes)
        self.display.config(text=self.timer.display)
        self.state.config(text="Ready"); self.toggle.config(text="▶  Start focus")
    def _toggle(self):
        if self.timer.running:
            self.timer.pause(); self.toggle.config(text="▶  Resume")
            self.state.config(text="Paused")
        else:
            self.timer.start(); self.toggle.config(text="⏸  Pause")
            self.state.config(text="Focusing...")
    def _tick(self):
        if self.timer.tick():
            self.log.record(self.minutes, "focus session")
            self.state.config(text="🎉 Session complete!")
            self.toggle.config(text="▶  Start focus")
            self.status.config(text=self._stats_text())
        self.display.config(text=self.timer.display)
        self.root.after(1000, self._tick)
