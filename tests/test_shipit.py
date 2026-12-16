"""SHIP IT framework tests. Run: PYTHONPATH=src python3 -m unittest discover -s tests -v"""
import json, sys, tempfile, unittest, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from shipit.archetypes import select_archetype, template_files
from shipit.build import build_app, test_app
from shipit.config import Workspace
from shipit.factory import run_factory
from shipit.generator import create_app
from shipit.mcp_server import handle
from shipit.packaging import package_app, validate_package
from shipit.repair import repair_app
from shipit.store import publish_app
from shipit.util import ShipItError, safe_join

class ShipItTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Workspace(Path(self.tmp.name)); self.ws.init()
    def tearDown(self): self.tmp.cleanup()

    def test_archetype_selection(self):
        self.assertEqual(select_archetype("a snake game"), "game")
        self.assertEqual(select_archetype("fluent winui app"), "winui")
        self.assertEqual(select_archetype("offline notes with sync"), "offline-first")
        self.assertEqual(select_archetype("anything", "tauri"), "tauri")
        with self.assertRaises(ShipItError): select_archetype("x", "nope")

    def test_all_templates_generate(self):
        for arch in ("utility", "offline-first", "game", "dotnet", "winui", "tauri", "native"):
            files = template_files(arch, "Demo App", "demo")
            self.assertTrue(files, arch)
            for rel, content in files.items():
                self.assertTrue(content.strip(), f"{arch}:{rel} is empty")

    def test_end_to_end_pipeline(self):
        p = create_app(self.ws, "ClipVault", idea="clipboard manager with searchable history and pinned entries")
        self.assertTrue((Path(p["path"]) / "spec.json").exists())
        self.assertTrue(build_app(self.ws, "clipvault")["ok"])
        self.assertTrue(test_app(self.ws, "clipvault")["ok"])
        pkg = package_app(self.ws, "clipvault")
        self.assertTrue(pkg["validation"]["ok"], pkg["validation"])
        self.assertTrue(validate_package(pkg["package"])["ok"])
        with zipfile.ZipFile(pkg["package"]) as z:
            self.assertIn("AppxManifest.xml", z.namelist())
            self.assertIn("AppxBlockMap.xml", z.namelist())
        bundle = publish_app(self.ws, "clipvault", dry_run=True)
        self.assertEqual(bundle["state"], "package_validated")
        self.assertTrue(Path(bundle["bundle_zip"]).exists())
        # Registry persisted history
        kinds = [h["kind"] for h in self.ws.registry.history("clipvault")]
        for k in ("build", "test", "package", "publish"): self.assertIn(k, kinds)

    def test_game_app_and_factory_isolation(self):
        create_app(self.ws, "GuessQuest", idea="a guessing game")
        create_app(self.ws, "BrokenWinUI", archetype="winui")  # no dotnet here -> isolated failure
        result = run_factory(self.ws, concurrency=2)
        self.assertTrue(result["projects"]["guessquest"]["ok"])
        self.assertFalse(result["projects"]["brokenwinui"]["ok"])  # honest failure, others unaffected

    def test_repair_hands_off_to_freebuff(self):
        p = create_app(self.ws, "FixMe", idea="utility")
        core = Path(p["path"]) / "src" / "fixme" / "core.py"
        core.write_text(core.read_text() + "\nthis is not python (\n")
        result = repair_app(self.ws, "fixme", max_attempts=2)
        self.assertFalse(result["ok"])
        self.assertTrue(result.get("needs_freebuff"))
        self.assertTrue(Path(result["brief"]).exists())

    def test_mcp_protocol(self):
        init = handle(self.ws, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init["result"]["serverInfo"]["name"], "shipit")
        tools = handle(self.ws, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [t["name"] for t in tools["result"]["tools"]]
        self.assertIn("shipit_create_app", names); self.assertIn("shipit_publish", names)
        call = handle(self.ws, {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                "params": {"name": "shipit_list_projects", "arguments": {}}})
        self.assertFalse(call["result"]["isError"])
        bad = handle(self.ws, {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                               "params": {"name": "shipit_build", "arguments": {"project": "ghost"}}})
        self.assertTrue(bad["result"]["isError"])  # never fake success

    def test_game_gui_imports_game_at_module_level(self):
        # Regression: Game was imported inside run_gui() but used by _App -> NameError.
        gui = template_files("game", "Demo", "demo")["src/demo/gui.py"]
        self.assertLess(gui.index("from .core import Game"), gui.index("class _App"))

    def test_path_traversal_guard(self):
        with self.assertRaises(ShipItError):
            safe_join(Path(self.tmp.name), "..", "escape")

    def test_duplicate_project_rejected(self):
        create_app(self.ws, "Once", idea="utility")
        with self.assertRaises(ShipItError):
            create_app(self.ws, "Once", idea="utility")

if __name__ == "__main__":
    unittest.main()
