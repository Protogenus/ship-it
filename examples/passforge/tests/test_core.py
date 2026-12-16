import random, string, unittest
from passforge.core import (CLASSES, entropy_bits, generate_passphrase,
                            generate_password, strength)

class TestPassForge(unittest.TestCase):
    def test_password_shape_and_classes(self):
        pw = generate_password(24, rng=random.Random(7))
        self.assertEqual(len(pw), 24)
        self.assertTrue(any(c.islower() for c in pw))
        self.assertTrue(any(c.isupper() for c in pw))
        self.assertTrue(any(c.isdigit() for c in pw))
        self.assertTrue(any(c in CLASSES["symbols"] for c in pw))
        self.assertFalse(set(pw) & set("l1IO0"))  # ambiguous excluded by default
    def test_password_validation(self):
        with self.assertRaises(ValueError): generate_password(4)
        with self.assertRaises(ValueError): generate_password(20, ("emoji",))
        with self.assertRaises(ValueError): generate_password(20, ())
    def test_passphrase(self):
        phrase = generate_passphrase(5, rng=random.Random(3))
        parts = phrase.split("-")
        self.assertEqual(len(parts), 6)  # 5 words + digit group
        self.assertTrue(parts[-1].isdigit())
        with self.assertRaises(ValueError): generate_passphrase(2)
    def test_strength_ordering(self):
        self.assertLess(entropy_bits("abc"), entropy_bits("Abcdefgh1234!@#$"))
        self.assertEqual(strength("abc")["label"], "weak")
        self.assertIn(strength(generate_password(24))["label"], ("strong", "excellent"))

if __name__ == "__main__": unittest.main()
