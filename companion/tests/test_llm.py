import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from glasses_companion.config import LlmConfig
from glasses_companion.llm import LlmError, OllamaChat


class FakeOllama(BaseHTTPRequestHandler):
    received = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeOllama.received.append(body)
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()
        for piece in ["Hi", " there"]:
            self.wfile.write((json.dumps({"message": {"content": piece}, "done": False}) + "\n").encode())
        self.wfile.write((json.dumps({"message": {"content": ""}, "done": True}) + "\n").encode())

    def log_message(self, *a):
        pass


@pytest.fixture
def server():
    srv = HTTPServer(("127.0.0.1", 0), FakeOllama)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


def test_streams_and_keeps_history(server):
    FakeOllama.received.clear()
    chat = OllamaChat(LlmConfig(host=server, model="m"))
    assert "".join(chat.ask("hello")) == "Hi there"
    assert "".join(chat.ask("again")) == "Hi there"
    second = FakeOllama.received[1]["messages"]
    assert [m["role"] for m in second] == ["system", "user", "assistant", "user"]
    assert FakeOllama.received[0]["model"] == "m"


def test_unreachable_server_gives_friendly_error():
    chat = OllamaChat(LlmConfig(host="http://127.0.0.1:9"), timeout=2)
    with pytest.raises(LlmError, match="ollama serve"):
        list(chat.ask("hi"))
