"""GuessQuest desktop GUI (Tkinter). Import-safe on headless machines."""
def run_gui():
    import tkinter as tk
    from .core import Game
    root = tk.Tk(); root.title("GuessQuest"); root.geometry("520x420")
    app = _App(root); root.mainloop(); return 0

class _App:
    def __init__(self, root):
        import tkinter as tk
        self.game = Game()
        tk.Label(root, text=f"Guess a number 1..{self.game.max_n}").pack(pady=8)
        self.entry = tk.Entry(root); self.entry.pack()
        self.status = tk.Label(root, text=""); self.status.pack(pady=8)
        tk.Button(root, text="Guess", command=self._guess).pack()
    def _guess(self):
        try: result = self.game.guess(int(self.entry.get()))
        except ValueError as e: self.status.config(text=str(e)); return
        self.status.config(text={"correct": f"Correct! Score {self.game.score}",
            "too_low": "Too low", "too_high": "Too high"}.get(result, result))
