import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from tools.video.bht_intake import ollama_unload, ollama_uses_gpu


def serve(size_vram):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, payload):
            data = json.dumps(payload).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            self._send({"done": True})

        def do_GET(self):
            self._send({"models": [{"name": "qwen3:4b", "model": "qwen3:4b", "size_vram": size_vram}]})

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


@pytest.mark.parametrize("size_vram, expected", [(0, False), (2_500_000_000, True)])
def test_a_model_left_on_the_cpu_is_noticed(size_vram, expected):
    server = serve(size_vram)
    try:
        assert ollama_uses_gpu(f"http://127.0.0.1:{server.server_port}", "qwen3:4b") is expected
    finally:
        server.shutdown()


def test_no_ollama_means_unknown():
    assert ollama_uses_gpu("http://127.0.0.1:9", "qwen3:4b") is None


def test_unload_asks_ollama_to_free_the_model_now():
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)))))
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"{}")

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        ollama_unload(f"http://127.0.0.1:{server.server_port}", "qwen3:4b")
    finally:
        server.shutdown()
    assert seen == [{"model": "qwen3:4b", "keep_alive": 0}]


def test_unload_without_ollama_is_harmless():
    ollama_unload("http://127.0.0.1:9", "qwen3:4b")
