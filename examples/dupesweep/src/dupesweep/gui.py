"""DupeSweep desktop GUI (Tkinter). Import-safe on headless machines."""
from .core import human_size, scan

def run_gui():
    import tkinter as tk
    root = tk.Tk(); root.title("DupeSweep"); root.geometry("720x520")
    _App(root, tk); root.mainloop(); return 0

class _App:
    def __init__(self, root, tk):
        self.tk = tk; self.root = root
        tk.Label(root, text="DupeSweep - duplicate file finder (read-only)",
                 font=("Segoe UI", 14)).pack(pady=10)
        row = tk.Frame(root); row.pack()
        self.folder = tk.Entry(row, width=56); self.folder.pack(side="left", padx=4)
        tk.Button(row, text="Browse...", command=self._browse).pack(side="left")
        tk.Button(row, text="Scan", command=self._scan).pack(side="left", padx=4)
        self.out = tk.Text(root, width=88, height=24); self.out.pack(pady=10)
    def _browse(self):
        from tkinter import filedialog
        chosen = filedialog.askdirectory()
        if chosen:
            self.folder.delete(0, "end"); self.folder.insert(0, chosen)
    def _scan(self):
        self.out.delete("1.0", "end")
        try:
            result = scan(self.folder.get() or ".")
        except ValueError as e:
            self.out.insert("end", str(e)); return
        self.out.insert("end", f"Scanned {result['files_scanned']} files. "
                        f"{result['total_duplicate_files']} duplicates, "
                        f"{human_size(result['total_reclaimable_bytes'])} reclaimable.\n\n")
        for g in result["duplicate_groups"]:
            self.out.insert("end", f"{g['count']} copies x {human_size(g['size_bytes'])}:\n")
            for f in g["files"]:
                self.out.insert("end", f"  {f}\n")
