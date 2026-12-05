"""Dashboard + JSON API on the standard library (zero extra dependencies)."""
from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from . import service

INDEX = Path(__file__).parent / "static" / "index.html"


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str = "application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj):
        self._send(code, json.dumps(obj, default=str).encode())

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path == "/":
                return self._send(200, INDEX.read_bytes(), "text/html; charset=utf-8")
            if u.path == "/api/sample":
                return self._json(200, service.sample_table())
            if u.path == "/api/benchmark":
                return self._json(200, service.benchmark(min(int(q.get("n", 20000)), 200000)))
            if u.path == "/healthz":
                return self._json(200, {"ok": True})
            self._json(404, {"error": "not found"})
        except (ValueError, KeyError) as e:
            self._json(400, {"error": str(e)})

    def do_POST(self):
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/api/price":
                return self._json(200, service.price_request(req))
            if self.path == "/api/elasticity":
                return self._json(200, service.elasticity_request(req))
            self._json(404, {"error": "not found"})
        except (ValueError, KeyError, json.JSONDecodeError, ArithmeticError) as e:
            self._json(400, {"error": f"{type(e).__name__}: {e}"})

    def log_message(self, *a):
        pass


def serve(host: str = "127.0.0.1", port: int = 8000):
    print(f"Dashboard: http://{host}:{port}   (Ctrl+C to stop)")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
