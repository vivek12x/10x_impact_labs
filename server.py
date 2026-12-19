from http.server import BaseHTTPRequestHandler
from socketserver import ThreadingTCPServer
from pathlib import Path


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        host = f"127.0.0.1:{self.server.server_address[1]}"
        if self.headers.get("Host") != host or self.headers.get("Origin", f"http://{host}") != f"http://{host}":
            self.send_error(403)
            return
        if self.path != "/":
            self.send_error(404)
            return

        page = Path(__file__).with_name("phase-6-design.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def log_request(self, code="-", size="-"):
        # Keep query strings out of local logs.
        self.log_message("%s %s", self.command, code)


if __name__ == "__main__":
    with ThreadingTCPServer(("127.0.0.1", 8000), Handler) as server:
        print("Hillpath running at http://127.0.0.1:8000/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
