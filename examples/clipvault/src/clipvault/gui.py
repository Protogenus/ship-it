"""ClipVault desktop GUI — dark theme."""
import os
from .core import EntryStore

BG = "#0B1220"; SURFACE = "#151E32"; SURFACE2 = "#1C2942"; BORDER = "#26355A"
TEXT = "#F1F5F9"; MUTED = "#94A3B8"; ACCENT = "#0EA5E9"; ACCENT_DARK = "#0369A1"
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
    root = tk.Tk(); root.title("ClipVault"); root.geometry("560x580"); root.configure(bg=BG)
    _App(root, tk); root.mainloop(); return 0

class _App:
    def __init__(self, root, tk):
        self.tk = tk
        self.store = EntryStore(os.path.join(os.path.expanduser("~"), ".clipvault.json"))
        _header(root, "ClipVault", "Searchable clipboard history · pin what matters")
        row = tk.Frame(root, bg=BG); row.pack(fill="x", padx=24)
        self.entry = _entry(row, width=42); self.entry.pack(side="left", fill="x", expand=True, ipady=6)
        self.entry.bind("<Return>", lambda _e: self._add())
        _btn(row, "Add", self._add, primary=True).pack(side="left", padx=(8, 0))
        self.search = _entry(root, width=42)
        self.search.pack(fill="x", padx=24, pady=(10, 0), ipady=6)
        self.search.insert(0, "Search history...")
        self.search.bind("<FocusIn>", lambda _e: self.search.delete(0, "end"))
        self.search.bind("<KeyRelease>", lambda _e: self._refresh())
        frame = tk.Frame(root, bg=SURFACE, highlightthickness=1, highlightbackground=BORDER)
        frame.pack(fill="both", expand=True, padx=24, pady=14)
        self.listbox = tk.Listbox(frame, bg=SURFACE, fg=TEXT, relief="flat", bd=0,
                                  font=(FONT, 11), selectbackground=ACCENT,
                                  selectforeground="white", activestyle="none",
                                  highlightthickness=0)
        self.listbox.pack(fill="both", expand=True, padx=8, pady=8)
        row2 = tk.Frame(root, bg=BG); row2.pack(fill="x", padx=24, pady=(0, 20))
        _btn(row2, "Pin / unpin", self._pin).pack(side="left")
        self.status = _label(row2, "", size=10, color=MUTED); self.status.pack(side="right")
        self._refresh()
    def _query(self):
        q = self.search.get()
        return "" if q == "Search history..." else q
    def _refresh(self):
        self.listbox.delete(0, "end")
        entries = self.store.search(self._query())
        for e in entries:
            self.listbox.insert("end", ("📌  " if e["pinned"] else "      ") + e["text"])
        self.status.config(text=f"{len(entries)} entries")
    def _add(self):
        if self.entry.get().strip():
            self.store.add(self.entry.get()); self.entry.delete(0, "end"); self._refresh()
    def _pin(self):
        sel = self.listbox.curselection()
        if sel:
            self.store.toggle_pin(self.store.search(self._query())[sel[0]]["id"])
            self._refresh()
