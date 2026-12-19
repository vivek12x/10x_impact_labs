from http.client import HTTPConnection
from socketserver import ThreadingTCPServer
from threading import Thread
from unittest import TestCase

from server import Handler


class ServerTest(TestCase):
    def test_only_local_preview_is_served(self):
        with ThreadingTCPServer(("127.0.0.1", 0), Handler) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            try:
                for path, headers, status in [
                    ("/", {}, 200),
                    ("/.git/config", {}, 404),
                    ("/samples/expected.csv", {}, 404),
                    ("/", {"Origin": "https://example.org"}, 403),
                    ("/", {"Host": "example.org"}, 403),
                ]:
                    with self.subTest(path=path, headers=headers):
                        conn = HTTPConnection(*server.server_address, timeout=3)
                        self.addCleanup(conn.close)
                        conn.request("GET", path, headers=headers)
                        response = conn.getresponse()
                        self.assertEqual(response.status, status)
                        if status == 200:
                            self.assertIn(b"Hillpath Skills Trust", response.read())
            finally:
                server.shutdown()
