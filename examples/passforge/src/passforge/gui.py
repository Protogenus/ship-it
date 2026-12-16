"""PassForge desktop GUI (Tkinter). Import-safe on headless machines."""
from .core import generate_passphrase, generate_password, strength

def run_gui():
    import tkinter as tk
    root = tk.Tk(); root.title("PassForge"); root.geometry("520x300")
    _App(root, tk); root.mainloop(); return 0

class _App:
    def __init__(self, root, tk):
        self.tk = tk; self.root = root
        tk.Label(root, text="PassForge", font=("Segoe UI", 20)).pack(pady=10)
        self.output = tk.Entry(root, width=56, font=("Consolas", 12), justify="center")
        self.output.pack(pady=6)
        self.meter = tk.Label(root, text=""); self.meter.pack()
        row = tk.Frame(root); row.pack(pady=10)
        tk.Button(row, text="New password", command=self._password).pack(side="left", padx=4)
        tk.Button(row, text="New passphrase", command=self._passphrase).pack(side="left", padx=4)
        tk.Button(row, text="Copy", command=self._copy).pack(side="left", padx=4)
        self._password()
    def _show(self, secret):
        self.output.delete(0, "end"); self.output.insert(0, secret)
        s = strength(secret)
        self.meter.config(text=f"{s['label']} - ~{s['entropy_bits']} bits of entropy")
    def _password(self): self._show(generate_password())
    def _passphrase(self): self._show(generate_passphrase())
    def _copy(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.output.get())
        self.meter.config(text="Copied to clipboard")
