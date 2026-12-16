"""PassForge desktop GUI — dark theme."""
from .core import generate_passphrase, generate_password, strength

BG = "#0B1220"; SURFACE = "#151E32"; SURFACE2 = "#1C2942"; BORDER = "#26355A"
TEXT = "#F1F5F9"; MUTED = "#94A3B8"; ACCENT = "#10B981"; ACCENT_DARK = "#047857"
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
    root = tk.Tk(); root.title("PassForge"); root.geometry("560x420"); root.configure(bg=BG)
    _App(root, tk); root.mainloop(); return 0

class _App:
    def __init__(self, root, tk):
        self.tk = tk; self.root = root
        _header(root, "PassForge", "Strong secrets, generated offline. Nothing stored.")
        card = tk.Frame(root, bg=SURFACE, highlightthickness=1, highlightbackground=BORDER)
        card.pack(fill="x", padx=24)
        self.output = tk.Entry(card, justify="center", relief="flat", bd=0,
                               bg=SURFACE, fg=TEXT, insertbackground=TEXT,
                               font=(MONO, 13), highlightthickness=0)
        self.output.pack(fill="x", padx=16, pady=(18, 10), ipady=6)
        self.bar = tk.Canvas(card, height=8, bg=SURFACE2, highlightthickness=0)
        self.bar.pack(fill="x", padx=16)
        self.meter = tk.Label(card, text="", bg=SURFACE, fg=MUTED, font=(FONT, 10))
        self.meter.pack(pady=(8, 16))
        row = tk.Frame(root, bg=BG); row.pack(pady=16)
        _btn(row, "New password", self._password, primary=True).pack(side="left", padx=4)
        _btn(row, "New passphrase", self._passphrase).pack(side="left", padx=4)
        _btn(row, "Copy", self._copy).pack(side="left", padx=4)
        _label(root, "Generated with a cryptographic RNG (secrets module).",
               size=9, color=MUTED).pack()
        self.root.after(50, self._password)
    def _show(self, secret):
        self.output.delete(0, "end"); self.output.insert(0, secret)
        s = strength(secret)
        self.meter.config(text=f"{s['label'].capitalize()} · ~{s['entropy_bits']} bits of entropy")
        self.bar.delete("all")
        width = max(self.bar.winfo_width(), 480)
        frac = min(s["entropy_bits"] / 160, 1.0)
        color = "#F87171" if frac < 0.35 else "#FBBF24" if frac < 0.6 else ACCENT
        self.bar.create_rectangle(0, 0, width * frac, 8, fill=color, outline="")
    def _password(self): self._show(generate_password())
    def _passphrase(self): self._show(generate_passphrase())
    def _copy(self):
        self.root.clipboard_clear(); self.root.clipboard_append(self.output.get())
        self.meter.config(text="Copied to clipboard ✓")
