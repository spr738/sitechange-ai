"""Local dashboard for simulated review workflows."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from engine import Engine, Store
from domain import STEPS, TITLE

PAGE = Path(__file__).with_name("ui.html")


def handler_for(engine):
    class Handler(BaseHTTPRequestHandler):
        def send(self, status, body, mime="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def json(self, status, data):
            self.send(status, json.dumps(data).encode())

        def do_GET(self):
            path = urlsplit(self.path).path
            try:
                if path == "/":
                    self.send(200, PAGE.read_text(encoding="utf-8").replace("__TITLE__", TITLE).encode(),
                              "text/html; charset=utf-8")
                elif path == "/api/runs":
                    self.json(200, engine.store.list())
                elif path.startswith("/api/runs/") and len(path.split("/")) == 4:
                    self.json(200, engine.store.get(path.split("/")[3]))
                else:
                    self.json(404, {"error": "Not found"})
            except KeyError:
                self.json(404, {"error": "Run not found"})

        def do_POST(self):
            parts = urlsplit(self.path).path.split("/")
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 <= size <= 8192:
                    self.json(413, {"error": "Request too large"})
                    return
                data = json.loads(self.rfile.read(size) or b"{}")
                if not isinstance(data, dict):
                    raise ValueError("Expected a JSON object")
                if parts == ["", "api", "runs"]:
                    self.json(201, engine.create(data.get("scenario", "normal")))
                elif len(parts) == 5 and parts[1:3] == ["api", "runs"]:
                    if parts[4] == "repair":
                        self.json(200, engine.repair(parts[3]))
                    elif parts[4] == "review":
                        self.json(200, engine.review(parts[3], data.get("decision"), data.get("note", "")))
                    else:
                        self.json(404, {"error": "Not found"})
                else:
                    self.json(404, {"error": "Not found"})
            except KeyError:
                self.json(404, {"error": "Run not found"})
            except (ValueError, UnicodeError) as exc:
                self.json(400, {"error": str(exc)})
    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", default="data/runs.sqlite3")
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler_for(Engine(Store(args.db), STEPS)))
    print(f"{TITLE} at http://127.0.0.1:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

