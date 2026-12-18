"""Shared test helpers: synthetic videos and a small local web server."""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from lva.testing import write_test_video

DATA = Path(__file__).parent / "data"


@pytest.fixture(autouse=True)
def _no_proxy_for_localhost(monkeypatch):
    """Local test servers must be reached directly, whatever proxy the machine uses."""
    for name in ("NO_PROXY", "no_proxy"):
        monkeypatch.setenv(name, "127.0.0.1,localhost")


@pytest.fixture
def make_video(tmp_path):
    """Write a synthetic video (frame k shows the number k) and return its path."""

    def factory(name: str = "clock.mp4", **options) -> Path:
        options.setdefault("seconds", 12)
        path = tmp_path / "videos" / name
        write_test_video(path, **options)
        return path

    return factory


class _FileHandler(BaseHTTPRequestHandler):
    """Serves byte ranges, signed redirects that can expire, and scripted failures."""

    def log_message(self, *args):  # keep test output quiet
        pass

    def do_GET(self):
        server = self.server
        server.requests.append((self.path, self.headers.get("Range")))
        if server.fail_next:
            self.send_error(server.fail_next.pop(0))
            return
        kind, _, rest = self.path.lstrip("/").partition("/")
        if kind == "redirect":
            self.send_response(302)
            self.send_header("Location", f"/signed/{server.valid_token}/{rest}")
            self.end_headers()
            return
        if kind == "signed":
            token, _, rest = rest.partition("/")
            if int(token) != server.valid_token:
                self.send_error(403)
                return
        body = server.files.get(rest)
        if body is None:
            self.send_error(404)
            return
        header = self.headers.get("Range")
        if header is None or server.ignore_ranges:
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        first, last = header.removeprefix("bytes=").split("-")
        start, end = int(first), min(int(last), len(body) - 1) + 1
        piece = body[start:end]
        self.send_response(206)
        self.send_header("Content-Range", f"bytes {start}-{end - 1}/{len(body)}")
        self.send_header("Content-Length", str(len(piece)))
        self.end_headers()
        if server.cut_next:
            server.cut_next -= 1
            self.wfile.write(piece[: len(piece) // 2])
            self.wfile.flush()
            self.connection.close()
            return
        self.wfile.write(piece)


@pytest.fixture
def file_server():
    """A local server; put bytes in ``server.files[name]`` and read ``server.url(name)``."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), _FileHandler)
    server.files = {}
    server.requests = []
    server.fail_next = []  # HTTP statuses to answer the next requests with
    server.cut_next = 0  # how many of the next range replies to cut short
    server.valid_token = 1  # bump to make earlier signed addresses expire
    server.ignore_ranges = False
    server.url = lambda name, kind="files": f"http://127.0.0.1:{server.server_port}/{kind}/{name}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server
    server.shutdown()
    server.server_close()
