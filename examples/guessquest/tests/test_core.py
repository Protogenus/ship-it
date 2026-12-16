import random, unittest
from guessquest.core import Game
class TestGame(unittest.TestCase):
    def test_win_and_score(self):
        g = Game("easy", rng=random.Random(42)); secret = g.secret
        self.assertEqual(g.guess(secret), "correct"); self.assertTrue(g.won); self.assertEqual(g.score, 1000)
    def test_hints_and_validation(self):
        g = Game("easy", rng=random.Random(1))
        wrong = 1 if g.secret != 1 else 2
        self.assertIn(g.guess(wrong), ("too_low", "too_high"))
        with self.assertRaises(ValueError): g.guess(9999)
if __name__ == "__main__": unittest.main()
