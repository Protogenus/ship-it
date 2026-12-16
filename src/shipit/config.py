"""Workspace configuration. Credentials are read from the environment only."""
from __future__ import annotations
import os
from pathlib import Path
from .registry import Registry
from .util import read_json, write_json

DEFAULTS = {"publisher": "CN=SHIP IT Developer", "publisher_display_name": "SHIP IT Developer",
            "concurrency": 2, "repair_max_attempts": 3, "architecture": "x64"}

class Workspace:
    """A SHIP IT workspace: config + registry + apps/ + artifacts/."""
    def __init__(self, root: Path):
        self.root = Path(root).expanduser().resolve()
        self.config_path = self.root / ".shipit" / "config.json"
        self.config = {**DEFAULTS, **(read_json(self.config_path, {}) or {})}
        self._registry = None

    @classmethod
    def discover(cls, start=None):
        """Walk up from start (or cwd / $SHIPIT_HOME) looking for .shipit/."""
        env = os.environ.get("SHIPIT_HOME")
        if env: return cls(Path(env))
        cur = Path(start or os.getcwd()).resolve()
        for d in [cur, *cur.parents]:
            if (d / ".shipit" / "config.json").exists(): return cls(d)
        return cls(cur)

    @property
    def registry(self) -> Registry:
        if self._registry is None:
            self._registry = Registry(self.root / ".shipit" / "registry.db")
        return self._registry

    @property
    def apps_dir(self): return self.root / "apps"
    @property
    def artifacts_dir(self): return self.root / "artifacts"

    def init(self):
        for d in [self.root / ".shipit", self.apps_dir, self.artifacts_dir]:
            d.mkdir(parents=True, exist_ok=True)
        if not self.config_path.exists(): write_json(self.config_path, self.config)
        _ = self.registry  # creates DB
        return {"workspace": str(self.root), "config": self.config}

    def save_config(self, **updates):
        self.config.update(updates); write_json(self.config_path, self.config); return self.config

    def project_dir(self, project) -> Path:
        return Path(project["source_dir"])
