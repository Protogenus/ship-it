"""DupeSweep desktop GUI — dark theme."""
from .core import human_size, scan

BG = "#0B1220"; SURFACE = "#151E32"; SURFACE2 = "#1C2942"; BORDER = "#26355A"
TEXT = "#F1F5F9"; MUTED = "#94A3B8"; ACCENT = "#F43F5E"; ACCENT_DARK = "#BE123C"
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
    root = tk.Tk(); root.title("DupeSweep"); root.geometry("720x560"); root.configure(bg=BG)
    _App(root, tk); root.mainloop(); return 0

class _App:
    def __init__(self, root, tk):
        self.tk = tk; self.root = root
        _header(root, "DupeSweep", "Find duplicate files by content. Read-only — never deletes.")
        row = tk.Frame(root, bg=BG); row.pack(fill="x", padx=24)
        self.folder = _entry(row, width=48)
        self.folder.pack(side="left", fill="x", expand=True, ipady=6)
        self.folder.insert(0, "Choose a folder to scan...")
        _btn(row, "Browse", self._browse).pack(side="left", padx=(8, 0))
        _btn(row, "Scan", self._scan, primary=True).pack(side="left", padx=(8, 0))
        self.summary = _label(root, "", size=11, bold=True)
        self.summary.pack(anchor="w", padx=24, pady=(14, 6))
        frame = tk.Frame(root, bg=SURFACE, highlightthickness=1, highlightbackground=BORDER)
        frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self.out = tk.Text(frame, bg=SURFACE, fg=TEXT, relief="flat", bd=0,
                           font=(MONO, 10), highlightthickness=0, wrap="none")
        self.out.pack(fill="both", expand=True, padx=12, pady=10)
        self.out.insert("end", "Pick a folder and hit Scan.\nDuplicates are grouped by SHA-256 content hash.")
    def _browse(self):
        from tkinter import filedialog
        chosen = filedialog.askdirectory()
        if chosen:
            self.folder.delete(0, "end"); self.folder.insert(0, chosen)
    def _scan(self):
        folder = self.folder.get()
        if folder.startswith("Choose a folder"):
            folder = "."
        self.out.delete("1.0", "end")
        try:
            result = scan(folder)
        except ValueError as e:
            self.summary.config(text=str(e), fg="#FCA5A5"); return
        self.summary.config(
            text=f"{result['total_duplicate_files']} duplicate(s) · "
                 f"{human_size(result['total_reclaimable_bytes'])} reclaimable · "
                 f"{result['files_scanned']} files scanned", fg=TEXT)
        if not result["duplicate_groups"]:
            self.out.insert("end", "No duplicates found. Clean sweep! 🧹")
        for g in result["duplicate_groups"]:
            self.out.insert("end", f"\n{g['count']} copies × {human_size(g['size_bytes'])}"
                                   f"  (reclaim {human_size(g['reclaimable_bytes'])})\n")
            for f in g["files"]:
                self.out.insert("end", f"    {f}\n")
