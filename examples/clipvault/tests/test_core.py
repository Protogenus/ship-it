import tempfile, unittest
from pathlib import Path
from clipvault.core import EntryStore
class TestStore(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.store = EntryStore(Path(self.dir.name) / "data.json")
    def tearDown(self): self.dir.cleanup()
    def test_add_search_pin_persist(self):
        a = self.store.add("Buy milk", ["groceries"]); self.store.add("Call Sam")
        self.assertEqual(len(self.store.search("milk")), 1)
        self.store.toggle_pin(a["id"])
        self.assertEqual(self.store.search("")[0]["id"], a["id"])  # pinned first
        reopened = EntryStore(self.store.path); self.assertEqual(len(reopened.entries), 2)
    def test_validation_and_delete(self):
        with self.assertRaises(ValueError): self.store.add("  ")
        e = self.store.add("temp"); self.store.delete(e["id"]); self.assertEqual(self.store.entries, [])
        with self.assertRaises(KeyError): self.store.delete("missing")
if __name__ == "__main__": unittest.main()
