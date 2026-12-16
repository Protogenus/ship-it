"""FocusForge desktop GUI (Tkinter). Import-safe on headless machines."""
import os
from .core import PRESETS, FocusLog, Timer

def run_gui():
    import tkinter as tk
    root = tk.Tk(); root.title("FocusForge"); root.geometry("420x360")
    _App(root, tk); root.mainloop(); return 0

class _App:
    def __init__(self, root, tk):
        self.tk = tk; self.root = root
        self.log = FocusLog(os.path.join(os.path.expanduser("~"), ".focusforge.json"))
        self.minutes = PRESETS["pomodoro"]; self.timer = Timer(self.minutes)
        self.display = tk.Label(root, text=self.timer.display, font=("Segoe UI", 48))
        self.display.pack(pady=16)
        row = tk.Frame(root); row.pack()
        for name, mins in PRESETS.items():
            tk.Button(row, text=f"{name} {mins}m",
                      command=lambda m=mins: self._preset(m)).pack(side="left", padx=2)
        row2 = tk.Frame(root); row2.pack(pady=10)
        tk.Button(row2, text="Start / Pause", command=self._toggle).pack(side="left", padx=2)
        tk.Button(row2, text="Reset", command=lambda: self._preset(self.minutes)).pack(side="left", padx=2)
        self.status = tk.Label(root, text=self._stats_text()); self.status.pack(pady=8)
        self.root.after(1000, self._tick)
    def _stats_text(self):
        st = self.log.stats()
        return (f"Today {st['today_minutes']} min - Week {st['week_minutes']} min - "
                f"Streak {st['streak_days']} day(s)")
    def _preset(self, minutes):
        self.minutes = minutes; self.timer = Timer(minutes)
        self.display.config(text=self.timer.display)
    def _toggle(self):
        self.timer.pause() if self.timer.running else self.timer.start()
    def _tick(self):
        if self.timer.tick():
            self.log.record(self.minutes, "focus session")
            self.status.config(text="Session complete! " + self._stats_text())
        self.display.config(text=self.timer.display)
        self.root.after(1000, self._tick)
