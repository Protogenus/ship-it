"""Lightweight local dashboard (stdlib http.server, no dependencies)."""
from __future__ import annotations
import html, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

CSS = """body{font-family:system-ui,Segoe UI,sans-serif;margin:2rem;background:#0f1115;color:#e8eaed}
a{color:#6cb6ff}.card{background:#1a1e26;border:1px solid #2a303c;border-radius:12px;padding:1rem;margin:.6rem 0}
.badge{background:#243b53;border-radius:999px;padding:.1rem .6rem;font-size:.8rem}
table{border-collapse:collapse}td,th{padding:.35rem .8rem;border-bottom:1px solid #2a303c;text-align:left}
pre{white-space:pre-wrap;background:#11141a;padding:1rem;border-radius:8px;overflow:auto}"""

def _page(ws, path):
    reg = ws.registry
    if path.startswith("/project/"):
        slug = path.split("/", 2)[2]
        p = reg.get(slug); hist = reg.history(slug, limit=30)
        rows = "".join(f"<tr><td>{html.escape(h['created_at'])}</td><td>{html.escape(h['kind'])}</td>"
                       f"<td>{html.escape(h['status'])}</td><td><pre>{html.escape(json.dumps(h['detail'],indent=1))}</pre></td></tr>"
                       for h in hist)
        return f"""<h1>{html.escape(p['name'])} <span class=badge>{html.escape(p['status'])}</span></h1>
<p>{html.escape(p['description'] or '')}</p>
<p>Archetype: {html.escape(p['archetype'])} · Stack: {html.escape(p['stack'])} · Version {html.escape(p['version'])}</p>
<p>Source: <code>{html.escape(p['source_dir'])}</code></p><h2>History</h2>
<table><tr><th>When</th><th>Kind</th><th>Status</th><th>Detail</th></tr>{rows}</table>
<p><a href="/">← all projects</a></p>"""
    cards = "".join(
        f"""<div class=card><a href="/project/{html.escape(p['slug'])}"><b>{html.escape(p['name'])}</b></a>
        <span class=badge>{html.escape(p['status'])}</span>
        <div>{html.escape(p['description'] or '')}</div>
        <small>{html.escape(p['archetype'])} · v{html.escape(p['version'])} · updated {html.escape(p['updated_at'])}</small></div>"""
        for p in reg.list()) or "<p>No projects yet. Run <code>shipit create \"My App\"</code>.</p>"
    activity = "".join(f"<li>{html.escape(a['created_at'])} — {html.escape(a['message'])}</li>"
                       for a in reg.activity(15))
    return f"<h1>🚢 SHIP IT</h1>{cards}<h2>Recent activity</h2><ul>{activity}</ul>"

def serve(ws, host="127.0.0.1", port=8765):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = urlparse(self.path).path
            try:
                if path == "/api/projects":
                    body, ctype = json.dumps(ws.registry.list(), indent=2), "application/json"
                elif path == "/api/activity":
                    body, ctype = json.dumps(ws.registry.activity(50), indent=2), "application/json"
                else:
                    body = f"<!doctype html><html><head><meta charset=utf-8><title>SHIP IT</title><style>{CSS}</style></head><body>{_page(ws, path)}</body></html>"
                    ctype = "text/html; charset=utf-8"
                code = 200
            except Exception as e:
                body, ctype, code = f"<h1>Error</h1><pre>{html.escape(str(e))}</pre>", "text/html", 404
            data = body.encode()
            self.send_response(code); self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data))); self.end_headers()
            self.wfile.write(data)
        def log_message(self, *args): pass
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"SHIP IT dashboard: http://{host}:{port}  (Ctrl+C to stop)")
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    return {"ok": True}
