"""ClipVault core: searchable, pinnable entries persisted as JSON (offline-first)."""
import json, time, uuid
from pathlib import Path

class EntryStore:
    def __init__(self, path):
        self.path = Path(path); self.entries = []
        if self.path.exists():
            self.entries = json.loads(self.path.read_text(encoding="utf-8"))
    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.entries, indent=2), encoding="utf-8")
    def add(self, text, tags=None):
        text = (text or "").strip()
        if not text: raise ValueError("Entry text must not be empty")
        e = {"id": uuid.uuid4().hex[:12], "text": text, "tags": list(tags or []),
              "pinned": False, "created_at": time.time()}
        self.entries.insert(0, e); self._save(); return e
    def search(self, query=""):
        q = query.lower()
        hits = [e for e in self.entries if q in e["text"].lower()
                or any(q in t.lower() for t in e["tags"])]
        return sorted(hits, key=lambda e: (not e["pinned"], -e["created_at"]))
    def toggle_pin(self, entry_id):
        for e in self.entries:
            if e["id"] == entry_id:
                e["pinned"] = not e["pinned"]; self._save(); return e
        raise KeyError(entry_id)
    def delete(self, entry_id):
        before = len(self.entries)
        self.entries = [e for e in self.entries if e["id"] != entry_id]
        if len(self.entries) == before: raise KeyError(entry_id)
        self._save()
