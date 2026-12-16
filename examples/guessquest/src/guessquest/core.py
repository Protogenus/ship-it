"""GuessQuest core game logic (headless, fully testable)."""
import random

class Game:
    """Number-guessing game with streaks and difficulty levels."""
    LEVELS = {"easy": 20, "normal": 100, "hard": 1000}
    def __init__(self, level="normal", rng=None):
        self.level = level; self.max_n = self.LEVELS[level]
        self.rng = rng or random.Random()
        self.secret = self.rng.randint(1, self.max_n)
        self.attempts = 0; self.won = False; self.history = []
    def guess(self, value):
        if self.won: return "already_won"
        if not isinstance(value, int) or not 1 <= value <= self.max_n:
            raise ValueError(f"Guess must be an integer in 1..{self.max_n}")
        self.attempts += 1; self.history.append(value)
        if value == self.secret: self.won = True; return "correct"
        return "too_low" if value < self.secret else "too_high"
    @property
    def score(self):
        return max(0, 1000 - 75 * (self.attempts - 1)) if self.won else 0
