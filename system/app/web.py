"""Local web application (standard library only).

    python -m app.web            # http://127.0.0.1:8000
    python -m app.web --port 9000

Routes
    GET  /               single page interface (app/static/index.html)
    GET  /api/state      species, links, baseline food web (SVG), impact ranking
    POST /api/remove     {"species": ["wolf"]}                  what-if removal
    POST /api/assert     {"eater": "wolf", "eaten": "aspen"}    natural-law check
    GET  /api/ask?what=apex|competes|sole_control|indirect&arg=wolf
"""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from kb import UnknownSpeciesError
from . import service

INDEX = Path(__file__).resolve().parent / "static" / "index.html"


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, payload) -> None:
        self._send(code, json.dumps(payload).encode("utf-8"))

    def _guard(self, fn):
        try:
            self._json(200, fn())
        except UnknownSpeciesError as e:
            self._json(400, {"error": "Unknown species: %s" % e.args[0]})
        except (ValueError, KeyError, TypeError) as e:
            self._json(400, {"error": str(e)})

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            self._send(200, INDEX.read_bytes(), "text/html")
        elif url.path == "/api/state":
            self._guard(service.state)
        elif url.path == "/api/ask":
            q = parse_qs(url.query)
            self._guard(lambda: service.run_ask(q.get("what", [""])[0], (q.get("arg") or [None])[0]))
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        url = urlparse(self.path)
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except json.JSONDecodeError:
            return self._json(400, {"error": "invalid JSON"})
        if url.path == "/api/remove":
            self._guard(lambda: service.run_remove(list(data.get("species", []))))
        elif url.path == "/api/assert":
            self._guard(lambda: service.run_assert(data.get("eater", ""), data.get("eaten", "")))
        else:
            self._json(404, {"error": "not found"})

    def log_message(self, *args):  # keep the terminal quiet
        pass


def make_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), Handler)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args(argv)
    srv = make_server(args.host, args.port)
    print("Yellowstone knowledge-based system on http://%s:%d  (Ctrl+C to stop)" % (args.host, args.port))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main()
