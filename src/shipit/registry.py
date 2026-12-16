"""Persistent SQLite project registry + history + activity log."""
from __future__ import annotations
import json, sqlite3, threading, uuid
from pathlib import Path
from .util import ShipItError, now_iso

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects(
 id TEXT PRIMARY KEY, name TEXT NOT NULL, slug TEXT UNIQUE NOT NULL, description TEXT,
 app_type TEXT, archetype TEXT, stack TEXT, source_dir TEXT, git_repo TEXT,
 version TEXT DEFAULT '1.0.0', status TEXT DEFAULT 'created',
 store_identity TEXT DEFAULT '{}', created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS history(
 id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT, kind TEXT, status TEXT,
 detail TEXT DEFAULT '{}', created_at TEXT);
CREATE TABLE IF NOT EXISTS activity(
 id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT, message TEXT, created_at TEXT);
"""

class Registry:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path); self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()
        self.db.executescript(SCHEMA); self.db.commit()

    @property
    def db(self):
        # One connection per thread: the factory runs projects concurrently.
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(str(self.db_path), timeout=30)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            self._local.conn = conn
        return conn

    def close(self):
        conn = getattr(self._local, "conn", None)
        if conn: conn.close(); self._local.conn = None

    def create_project(self, name, slug, description, app_type, archetype, stack, source_dir, version="1.0.0"):
        pid = uuid.uuid4().hex[:12]; ts = now_iso()
        try:
            self.db.execute("INSERT INTO projects(id,name,slug,description,app_type,archetype,stack,source_dir,version,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                            (pid, name, slug, description, app_type, archetype, stack, str(source_dir), version, ts, ts))
        except sqlite3.IntegrityError:
            raise ShipItError(f"A project named '{slug}' already exists", "duplicate_project")
        self.db.commit(); self.log(pid, f"Project created ({archetype})")
        return self.get(pid)

    def get(self, ref):
        row = self.db.execute("SELECT * FROM projects WHERE id=? OR slug=? OR name=?", (ref, ref, ref)).fetchone()
        if not row: raise ShipItError(f"Project not found: {ref}", "not_found")
        return self._row(row)

    def list(self):
        return [self._row(r) for r in self.db.execute("SELECT * FROM projects ORDER BY created_at")]

    def update(self, ref, **fields):
        p = self.get(ref); allowed = {"name","description","app_type","archetype","stack","source_dir","git_repo","version","status","store_identity"}
        sets = {k: (json.dumps(v) if k == "store_identity" and not isinstance(v, str) else v)
                for k, v in fields.items() if k in allowed}
        if not sets: return p
        sets["updated_at"] = now_iso()
        sql = "UPDATE projects SET " + ",".join(f"{k}=?" for k in sets) + " WHERE id=?"
        self.db.execute(sql, (*sets.values(), p["id"])); self.db.commit()
        return self.get(p["id"])

    def record(self, ref, kind, status, detail=None):
        p = self.get(ref)
        self.db.execute("INSERT INTO history(project_id,kind,status,detail,created_at) VALUES(?,?,?,?,?)",
                        (p["id"], kind, status, json.dumps(detail or {}), now_iso())); self.db.commit()
        self.log(p["id"], f"{kind}: {status}")

    def history(self, ref, kind=None, limit=50):
        p = self.get(ref)
        q = "SELECT * FROM history WHERE project_id=?"
        args = [p["id"]]
        if kind: q += " AND kind=?"; args.append(kind)
        q += " ORDER BY id DESC LIMIT ?"; args.append(limit)
        return [{"kind": r["kind"], "status": r["status"], "detail": json.loads(r["detail"]),
                 "created_at": r["created_at"]} for r in self.db.execute(q, args)]

    def log(self, project_id, message):
        self.db.execute("INSERT INTO activity(project_id,message,created_at) VALUES(?,?,?)",
                        (project_id, message, now_iso())); self.db.commit()

    def activity(self, limit=50):
        return [{"project_id": r["project_id"], "message": r["message"], "created_at": r["created_at"]}
                for r in self.db.execute("SELECT * FROM activity ORDER BY id DESC LIMIT ?", (limit,))]

    @staticmethod
    def _row(r):
        d = dict(r)
        try: d["store_identity"] = json.loads(d.get("store_identity") or "{}")
        except Exception: d["store_identity"] = {}
        return d
