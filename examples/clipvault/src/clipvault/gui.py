"""ClipVault desktop GUI (Tkinter). Import-safe on headless machines."""
def run_gui():
    import tkinter as tk
    
    root = tk.Tk(); root.title("ClipVault"); root.geometry("520x420")
    app = _App(root); root.mainloop(); return 0

class _App:
    def __init__(self, root):
        import tkinter as tk
        from .core import EntryStore
        import os
        self.store = EntryStore(os.path.join(os.path.expanduser('~'), '.clipvault.json'))
        self.entry = tk.Entry(root, width=50); self.entry.pack(pady=6)
        tk.Button(root, text="Add", command=self._add).pack()
        self.listbox = tk.Listbox(root, width=60, height=18); self.listbox.pack(pady=6)
        tk.Button(root, text="Pin / unpin selected", command=self._pin).pack()
        self._refresh()
    def _refresh(self):
        self.listbox.delete(0, "end")
        for e in self.store.search(): self.listbox.insert("end", ("📌 " if e["pinned"] else "") + e["text"])
    def _add(self):
        if self.entry.get().strip(): self.store.add(self.entry.get()); self.entry.delete(0, "end"); self._refresh()
    def _pin(self):
        sel = self.listbox.curselection()
        if sel: self.store.toggle_pin(self.store.search()[sel[0]]["id"]); self._refresh()
