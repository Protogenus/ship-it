"""Application archetypes: real, working starter templates (not placeholders).

Each archetype returns {relative_path: file_content}. Python archetypes run and
test anywhere; .NET/WinUI/Tauri/native templates are complete starter projects
that build on a Windows machine with the relevant SDK (see `shipit doctor`).
"""
from __future__ import annotations
import json
from .util import pascal, slugify

ARCHETYPES = {
    "utility":      {"stack": "Python (stdlib) + Tkinter", "build": "python"},
    "offline-first":{"stack": "Python (stdlib) + Tkinter + local JSON/SQLite", "build": "python"},
    "game":         {"stack": "Python (stdlib) + Tkinter", "build": "python"},
    "dotnet":       {"stack": ".NET 8 / C# / WinForms", "build": "dotnet"},
    "winui":        {"stack": "WinUI 3 / Windows App SDK / C#", "build": "dotnet"},
    "tauri":        {"stack": "Tauri 2 / Rust + HTML/JS", "build": "cargo"},
    "native":       {"stack": "C++ / Win32 / CMake", "build": "cmake"},
}

def select_archetype(idea: str, requested: str | None = None) -> str:
    if requested:
        if requested not in ARCHETYPES:
            from .util import ShipItError
            raise ShipItError(f"Unknown archetype '{requested}'. Choose: {', '.join(ARCHETYPES)}", "invalid_archetype")
        return requested
    t = idea.lower()
    if any(k in t for k in ("game", "snake", "puzzle", "arcade", "minesweeper")): return "game"
    if any(k in t for k in ("winui", "fluent", "windows app sdk")): return "winui"
    if any(k in t for k in ("tauri", "rust")): return "tauri"
    if any(k in t for k in ("c++", "native", "win32", "driver", "system tray service")): return "native"
    if any(k in t for k in ("c#", ".net", "dotnet", "wpf", "winforms")): return "dotnet"
    if any(k in t for k in ("offline", "sync", "notes", "journal", "local-first")): return "offline-first"
    return "utility"

# ---------------------------------------------------------------- python app
def _python_files(name, slug, desc, kind):
    pkg = slug.replace("-", "_")
    if kind == "game":
        core = f'''"""{name} core game logic (headless, fully testable)."""
import random

class Game:
    """Number-guessing game with streaks and difficulty levels."""
    LEVELS = {{"easy": 20, "normal": 100, "hard": 1000}}
    def __init__(self, level="normal", rng=None):
        self.level = level; self.max_n = self.LEVELS[level]
        self.rng = rng or random.Random()
        self.secret = self.rng.randint(1, self.max_n)
        self.attempts = 0; self.won = False; self.history = []
    def guess(self, value):
        if self.won: return "already_won"
        if not isinstance(value, int) or not 1 <= value <= self.max_n:
            raise ValueError(f"Guess must be an integer in 1..{{self.max_n}}")
        self.attempts += 1; self.history.append(value)
        if value == self.secret: self.won = True; return "correct"
        return "too_low" if value < self.secret else "too_high"
    @property
    def score(self):
        return max(0, 1000 - 75 * (self.attempts - 1)) if self.won else 0
'''
        tests = f'''import random, unittest
from {pkg}.core import Game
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
'''
        gui_body = '''        _label(root, f"I'm thinking of a number from 1 to {self.game.max_n}",
               size=12, color=MUTED).pack(pady=(6, 14))
        self.entry = _entry(root, width=12, justify="center")
        self.entry.config(font=(FONT, 28, "bold")); self.entry.pack(ipady=8)
        self.entry.bind("<Return>", lambda _e: self._guess()); self.entry.focus_set()
        self.status = _label(root, "Make your first guess", size=12)
        self.status.pack(pady=16)
        _btn(root, "Guess", self._guess, primary=True).pack()
    def _guess(self):
        try: result = self.game.guess(int(self.entry.get()))
        except ValueError as e: self.status.config(text=str(e), fg="#FCA5A5"); return
        self.entry.delete(0, "end")
        self.status.config(text={"correct": f"🎉 Correct! Score {self.game.score}",
            "too_low": "Too low — go higher ↑", "too_high": "Too high — go lower ↓"}.get(result, result))'''
        gui_init = "        self.game = Game()\n"
        cli = f'''"""CLI: python -m {pkg} [--level easy|normal|hard]"""
import argparse
from .core import Game
def main(argv=None):
    p = argparse.ArgumentParser(prog="{slug}"); p.add_argument("--level", default="normal", choices=list(Game.LEVELS))
    p.add_argument("--gui", action="store_true"); a = p.parse_args(argv)
    if a.gui:
        from .gui import run_gui; return run_gui()
    g = Game(a.level); print(f"{name}: guess 1..{{g.max_n}}")
    while not g.won:
        try: v = int(input("guess> "))
        except (ValueError, EOFError): print("Enter a whole number."); continue
        print(g.guess(v))
    print(f"Won in {{g.attempts}} attempts. Score {{g.score}}"); return 0
'''
    else:
        core = f'''"""{name} core: searchable, pinnable entries persisted as JSON (offline-first)."""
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
        e = {{"id": uuid.uuid4().hex[:12], "text": text, "tags": list(tags or []),
              "pinned": False, "created_at": time.time()}}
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
'''
        tests = f'''import tempfile, unittest
from pathlib import Path
from {pkg}.core import EntryStore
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
'''
        gui_body = '''        row = tk.Frame(root, bg=BG); row.pack(fill="x", padx=24)
        self.entry = _entry(row, width=42)
        self.entry.pack(side="left", fill="x", expand=True, ipady=6)
        self.entry.bind("<Return>", lambda _e: self._add())
        _btn(row, "Add", self._add, primary=True).pack(side="left", padx=(8, 0))
        frame = tk.Frame(root, bg=SURFACE, highlightthickness=1, highlightbackground=BORDER)
        frame.pack(fill="both", expand=True, padx=24, pady=14)
        self.listbox = tk.Listbox(frame, bg=SURFACE, fg=TEXT, relief="flat", bd=0,
                                  font=(FONT, 11), selectbackground=ACCENT,
                                  selectforeground="white", activestyle="none",
                                  highlightthickness=0)
        self.listbox.pack(fill="both", expand=True, padx=8, pady=8)
        _btn(root, "Pin / unpin", self._pin).pack(pady=(0, 20))
        self._refresh()
    def _refresh(self):
        self.listbox.delete(0, "end")
        for e in self.store.search(): self.listbox.insert("end", ("📌  " if e["pinned"] else "      ") + e["text"])
    def _add(self):
        if self.entry.get().strip(): self.store.add(self.entry.get()); self.entry.delete(0, "end"); self._refresh()
    def _pin(self):
        sel = self.listbox.curselection()
        if sel: self.store.toggle_pin(self.store.search()[sel[0]]["id"]); self._refresh()'''
        gui_init = "        from .core import EntryStore\n        import os\n        self.store = EntryStore(os.path.join(os.path.expanduser('~'), '.%s.json'))\n" % slug
        cli = f'''"""CLI: python -m {pkg} add|list|search|pin|delete ...  (or --gui)"""
import argparse, os
from .core import EntryStore
def main(argv=None):
    p = argparse.ArgumentParser(prog="{slug}"); p.add_argument("--gui", action="store_true")
    p.add_argument("--data", default=os.path.join(os.path.expanduser("~"), ".{slug}.json"))
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("add").add_argument("text"); sub.add_parser("list")
    s = sub.add_parser("search"); s.add_argument("query")
    for c in ("pin", "delete"): sub.add_parser(c).add_argument("id")
    a = p.parse_args(argv)
    if a.gui or not a.cmd:
        if a.gui:
            from .gui import run_gui; return run_gui()
        p.print_help(); return 0
    store = EntryStore(a.data)
    if a.cmd == "add": print(store.add(a.text)["id"])
    elif a.cmd == "list":
        for e in store.search(): print(e["id"], "📌" if e["pinned"] else " ", e["text"])
    elif a.cmd == "search":
        for e in store.search(a.query): print(e["id"], e["text"])
    elif a.cmd == "pin": print(store.toggle_pin(a.id))
    elif a.cmd == "delete": store.delete(a.id); print("deleted")
    return 0
'''
    accent = "#8B5CF6" if kind == "game" else "#0EA5E9"
    accent_dark = "#6D28D9" if kind == "game" else "#0369A1"
    gui = f'''"""{name} desktop GUI — dark theme. Import-safe on headless machines."""
{("from .core import Game" if kind=="game" else "")}
BG = "#0B1220"; SURFACE = "#151E32"; SURFACE2 = "#1C2942"; BORDER = "#26355A"
TEXT = "#F1F5F9"; MUTED = "#94A3B8"; ACCENT = "{accent}"; ACCENT_DARK = "{accent_dark}"
FONT = "Segoe UI"; MONO = "Consolas"

def _btn(parent, text, command, primary=False):
    import tkinter as tk
    return tk.Button(parent, text=text, command=command, relief="flat", bd=0,
                     cursor="hand2", font=(FONT, 10, "bold" if primary else "normal"),
                     bg=ACCENT if primary else SURFACE2, fg="white" if primary else TEXT,
                     activebackground=ACCENT_DARK if primary else BORDER,
                     activeforeground="white", padx=16, pady=8)

def _entry(parent, width=40, justify="left"):
    import tkinter as tk
    return tk.Entry(parent, width=width, justify=justify, relief="flat", bd=0,
                    bg=SURFACE2, fg=TEXT, insertbackground=TEXT, font=(FONT, 11),
                    highlightthickness=1, highlightbackground=BORDER,
                    highlightcolor=ACCENT)

def _label(parent, text, size=11, color=TEXT, bold=False):
    import tkinter as tk
    return tk.Label(parent, text=text, bg=BG, fg=color,
                    font=(FONT, size, "bold" if bold else "normal"))

def _header(parent, title, subtitle):
    import tkinter as tk
    _label(parent, title, size=22, bold=True).pack(anchor="w", padx=24, pady=(20, 0))
    _label(parent, subtitle, size=10, color=MUTED).pack(anchor="w", padx=24, pady=(2, 12))
    tk.Frame(parent, bg=ACCENT, height=3).pack(fill="x", padx=24, pady=(0, 16))

def run_gui():
    import tkinter as tk
    root = tk.Tk(); root.title("{name}"); root.geometry("560x520"); root.configure(bg=BG)
    app = _App(root); root.mainloop(); return 0

class _App:
    def __init__(self, root):
        import tkinter as tk
        _header(root, "{name}", "{desc}")
{gui_init}{gui_body}
'''
    return {
        f"src/{pkg}/__init__.py": f'"""{name} — {desc}"""\n__version__ = "1.0.0"\n',
        f"src/{pkg}/core.py": core,
        f"src/{pkg}/cli.py": cli,
        f"src/{pkg}/gui.py": gui,
        f"src/{pkg}/__main__.py": "from .cli import main\nimport sys\nif __name__ == '__main__': sys.exit(main())\n",
        "tests/test_core.py": tests,
        "pyproject.toml": f'''[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"
[project]
name = "{slug}"
version = "1.0.0"
description = {json.dumps(desc)}
requires-python = ">=3.10"
[project.scripts]
{slug} = "{pkg}.cli:main"
[tool.setuptools.packages.find]
where = ["src"]
''',
    }

# ---------------------------------------------------------------- other stacks
def _dotnet_files(name, slug, desc, winui=False):
    P = pascal(name)
    if winui:
        csproj = f'''<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>WinExe</OutputType><TargetFramework>net8.0-windows10.0.19041.0</TargetFramework>
    <UseWinUI>true</UseWinUI><Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings>
    <WindowsPackageType>None</WindowsPackageType>
  </PropertyGroup>
  <ItemGroup><PackageReference Include="Microsoft.WindowsAppSDK" Version="1.5.240802000" /></ItemGroup>
</Project>
'''
        files = {
          f"{P}.csproj": csproj,
          "App.xaml": '<Application x:Class="%s.App" xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"/>\n' % P,
          "App.xaml.cs": f"using Microsoft.UI.Xaml;\nnamespace {P};\npublic partial class App : Application {{\n  private Window? _window;\n  protected override void OnLaunched(LaunchActivatedEventArgs args) {{\n    _window = new MainWindow(); _window.Activate();\n  }}\n}}\n",
          "MainWindow.xaml": f'<Window x:Class="{P}.MainWindow" xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"><Grid><StackPanel HorizontalAlignment="Center" VerticalAlignment="Center" Spacing="12"><TextBlock Text="{name}" FontSize="28"/><TextBlock Text="{desc}" TextWrapping="Wrap"/><Button x:Name="ActionButton" Content="Get started" Click="OnAction"/></StackPanel></Grid></Window>\n',
          "MainWindow.xaml.cs": f"using Microsoft.UI.Xaml;\nnamespace {P};\npublic sealed partial class MainWindow : Window {{\n  public MainWindow() => InitializeComponent();\n  private void OnAction(object sender, RoutedEventArgs e) => ActionButton.Content = \"Working!\";\n}}\n",
        }
    else:
        files = {
          f"{P}.csproj": f'''<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>WinExe</OutputType><TargetFramework>net8.0-windows</TargetFramework>
    <UseWindowsForms>true</UseWindowsForms><Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
</Project>
''',
          "Program.cs": f'''namespace {P};
static class Program {{
    [STAThread] static void Main() {{ ApplicationConfiguration.Initialize(); Application.Run(new MainForm()); }}
}}
public sealed class MainForm : Form {{
    public MainForm() {{
        Text = "{name}"; Width = 720; Height = 480;
        var label = new Label {{ Text = "{desc}", Dock = DockStyle.Top, AutoSize = true, Padding = new Padding(16) }};
        var button = new Button {{ Text = "Get started", Dock = DockStyle.Top, Height = 40 }};
        button.Click += (_, _) => button.Text = "Working!";
        Controls.Add(button); Controls.Add(label);
    }}
}}
''',
        }
    files["tests/README.md"] = "Add an xUnit project here; `shipit test` runs `dotnet test` when a test project exists.\n"
    return files

def _tauri_files(name, slug, desc):
    return {
      "package.json": json.dumps({"name": slug, "version": "1.0.0", "private": True,
        "scripts": {"tauri": "tauri"}}, indent=2) + "\n",
      "src/index.html": f'<!doctype html><html><head><meta charset="utf-8"><title>{name}</title></head><body><h1>{name}</h1><p>{desc}</p><button id="go">Get started</button><script src="main.js"></script></body></html>\n',
      "src/main.js": "document.getElementById('go').addEventListener('click', async () => {\n  const { invoke } = window.__TAURI__.core;\n  document.getElementById('go').textContent = await invoke('greet');\n});\n",
      "src-tauri/Cargo.toml": f'[package]\nname = "{slug}"\nversion = "1.0.0"\nedition = "2021"\n[dependencies]\ntauri = {{ version = "2", features = [] }}\nserde = {{ version = "1", features = ["derive"] }}\n[build-dependencies]\ntauri-build = {{ version = "2", features = [] }}\n',
      "src-tauri/build.rs": "fn main() { tauri_build::build() }\n",
      "src-tauri/src/main.rs": f'#[tauri::command]\nfn greet() -> String {{ "{name} is working!".into() }}\nfn main() {{\n    tauri::Builder::default().invoke_handler(tauri::generate_handler![greet])\n        .run(tauri::generate_context!()).expect("error running {name}");\n}}\n',
      "src-tauri/tauri.conf.json": json.dumps({"productName": name, "version": "1.0.0",
        "identifier": f"com.shipit.{slug.replace('-','')}",
        "build": {"frontendDist": "../src"},
        "app": {"windows": [{"title": name, "width": 900, "height": 640}]},
        "bundle": {"active": True, "targets": ["msi", "nsis"]}}, indent=2) + "\n",
    }

def _native_files(name, slug, desc):
    return {
      "CMakeLists.txt": f'cmake_minimum_required(VERSION 3.20)\nproject({pascal(name)} CXX)\nset(CMAKE_CXX_STANDARD 17)\nadd_executable({pascal(name)} WIN32 src/main.cpp)\ntarget_link_libraries({pascal(name)} user32 gdi32)\n',
      "src/main.cpp": f'''// {name} — {desc}
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
static LRESULT CALLBACK WndProc(HWND h, UINT m, WPARAM w, LPARAM l) {{
    if (m == WM_DESTROY) {{ PostQuitMessage(0); return 0; }}
    if (m == WM_PAINT) {{ PAINTSTRUCT ps; HDC dc = BeginPaint(h, &ps);
        TextOutW(dc, 24, 24, L"{name}", {len(name)}); EndPaint(h, &ps); return 0; }}
    return DefWindowProcW(h, m, w, l);
}}
int WINAPI wWinMain(HINSTANCE inst, HINSTANCE, PWSTR, int show) {{
    WNDCLASSW wc{{}}; wc.lpfnWndProc = WndProc; wc.hInstance = inst; wc.lpszClassName = L"{pascal(name)}";
    RegisterClassW(&wc);
    HWND h = CreateWindowExW(0, wc.lpszClassName, L"{name}", WS_OVERLAPPEDWINDOW,
        CW_USEDEFAULT, CW_USEDEFAULT, 900, 640, nullptr, nullptr, inst, nullptr);
    ShowWindow(h, show); MSG msg;
    while (GetMessageW(&msg, nullptr, 0, 0)) {{ TranslateMessage(&msg); DispatchMessageW(&msg); }}
    return 0;
}}
''',
    }

def template_files(archetype, name, description):
    slug = slugify(name)
    if archetype in ("utility", "offline-first", "game"):
        return _python_files(name, slug, description, archetype)
    if archetype == "dotnet": return _dotnet_files(name, slug, description)
    if archetype == "winui": return _dotnet_files(name, slug, description, winui=True)
    if archetype == "tauri": return _tauri_files(name, slug, description)
    if archetype == "native": return _native_files(name, slug, description)
    from .util import ShipItError
    raise ShipItError(f"Unknown archetype: {archetype}", "invalid_archetype")
