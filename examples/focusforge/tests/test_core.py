import tempfile, unittest
from datetime import date, timedelta
from pathlib import Path
from focusforge.core import FocusLog, Timer

class TestFocusLog(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.log = FocusLog(Path(self.dir.name) / "data.json")
    def tearDown(self): self.dir.cleanup()
    def test_stats_and_streak(self):
        today = date.today()
        self.log.record(25, "writing", when=today)
        self.log.record(50, "coding", when=today - timedelta(days=1))
        self.log.record(25, "reading", when=today - timedelta(days=2))
        self.log.record(10, "abandoned", completed=False, when=today)
        st = self.log.stats(today=today)
        self.assertEqual(st["today_minutes"], 25)
        self.assertEqual(st["week_minutes"], 100)
        self.assertEqual(st["streak_days"], 3)
        self.assertEqual(st["total_sessions"], 3)
        reopened = FocusLog(self.log.path)
        self.assertEqual(reopened.stats(today=today), st)
    def test_validation(self):
        with self.assertRaises(ValueError): self.log.record(0)
        with self.assertRaises(ValueError): Timer(-5)
    def test_timer(self):
        t = Timer(1); self.assertEqual(t.display, "01:00")
        t.tick(10); self.assertEqual(t.display, "01:00")
        t.start(); self.assertFalse(t.tick(59)); self.assertEqual(t.display, "00:01")
        self.assertTrue(t.tick(1)); self.assertTrue(t.finished); self.assertFalse(t.running)

if __name__ == "__main__": unittest.main()
