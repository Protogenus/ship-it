import tempfile, unittest
from pathlib import Path
from dupesweep.core import human_size, scan

class TestDupeSweep(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        root = Path(self.dir.name)
        (root / "a.txt").write_bytes(b"hello world" * 100)
        (root / "sub").mkdir()
        (root / "sub" / "copy.txt").write_bytes(b"hello world" * 100)
        (root / "sub" / "copy2.txt").write_bytes(b"hello world" * 100)
        (root / "unique.txt").write_bytes(b"something else entirely")
        (root / "same-size-diff.txt").write_bytes(b"X" * 1100)
        self.root = root
    def tearDown(self): self.dir.cleanup()
    def test_finds_duplicates_only(self):
        r = scan(self.root)
        self.assertEqual(r["files_scanned"], 5)
        self.assertEqual(len(r["duplicate_groups"]), 1)
        g = r["duplicate_groups"][0]
        self.assertEqual(g["count"], 3)
        self.assertEqual(r["total_duplicate_files"], 2)
        self.assertEqual(r["total_reclaimable_bytes"], 1100 * 2)
    def test_min_size_and_validation(self):
        self.assertEqual(scan(self.root, min_size=99999)["duplicate_groups"], [])
        with self.assertRaises(ValueError): scan(self.root / "a.txt")
    def test_human_size(self):
        self.assertEqual(human_size(512), "512 B")
        self.assertEqual(human_size(2048), "2.0 KB")
        self.assertEqual(human_size(5 * 1024 * 1024), "5.0 MB")

if __name__ == "__main__": unittest.main()
