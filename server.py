import csv
import json
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler
from socketserver import ThreadingTCPServer
from pathlib import Path

from report import prepare, report, suggest


class Handler(BaseHTTPRequestHandler):
    def allowed(self):
        host = f"127.0.0.1:{self.server.server_address[1]}"
        if self.headers.get("Host") != host or self.headers.get("Origin", f"http://{host}") != f"http://{host}":
            self.send_error(403)
            return False
        return True

    def reply(self, value, status=200, mime="application/json"):
        body = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.allowed():
            return
        assets = {"/": ("index.html", "text/html"), "/styles.css": ("styles.css", "text/css"),
                  "/app.js": ("app.js", "text/javascript")}
        root = Path(__file__).parent
        if self.path == "/sample":
            self.reply(dict(csv=(root/"samples/register.csv").read_text(),
                            notes=(root/"samples/updates.txt").read_text()))
        elif self.path in assets:
            name, mime = assets[self.path]
            self.reply((root/name).read_bytes(), mime=mime)
        else:
            self.send_error(404)

    def do_POST(self):
        if not self.allowed():
            return
        if self.path not in ("/prepare", "/suggest", "/report"):
            return self.send_error(404)
        if self.headers.get_content_type() != "application/json":
            return self.send_error(415)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1000000:
                return self.reply({"error": "Keep the batch under 1 MB."}, 413)
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("Expected a batch.")
            batch = prepare(data)
            if self.path == "/report":
                return self.reply(report(batch, data.get("decisions")))
        except (csv.Error, ValueError, RecursionError) as error:
            return self.reply({"error": str(error)}, 400)
        if self.path == "/suggest":
            try:
                return self.reply(suggest(batch))
            except (OSError, HTTPException, ValueError, KeyError, TypeError):
                return self.reply({"error": "AI unavailable or invalid response. Continue manually."}, 503)
        self.reply(batch)

    def log_request(self, code="-", size="-"):
        # Keep query strings out of local logs.
        self.log_message("%s %s", self.command, code)


if __name__ == "__main__":
    ThreadingTCPServer.allow_reuse_address = True
    with ThreadingTCPServer(("127.0.0.1", 8000), Handler) as server:
        print("Impact Analysis running at http://127.0.0.1:8000/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
