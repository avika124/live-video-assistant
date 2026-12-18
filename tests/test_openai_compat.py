"""The HTTP model adapter, against a local stand-in server."""

from __future__ import annotations

import base64
import io
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from PIL import Image

from lva.models import load_model
from lva.models.openai_compat import ModelRequestError, OpenAICompatModel
from lva.testing import frame_picture, read_frame_number
from lva.video import Frame


class _ChatHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        server = self.server
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        server.seen.append({"path": self.path, "auth": self.headers.get("Authorization"), **body})
        if server.fail_next:
            status = server.fail_next.pop(0)
            payload = json.dumps({"error": {"message": "try later"}}).encode()
        else:
            status = 200
            payload = json.dumps(server.reply).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


@pytest.fixture
def chat_server():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _ChatHandler)
    server.seen, server.fail_next = [], []
    server.reply = {
        "choices": [{"message": {"role": "assistant", "content": " B \n"}}],
        "usage": {"prompt_tokens": 321, "completion_tokens": 1},
    }
    server.base_url = f"http://127.0.0.1:{server.server_port}/v1"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


FRAMES = [Frame(t=0.0, image=frame_picture(3)), Frame(t=2.5, image=frame_picture(28))]


def test_request_carries_frames_then_the_prompt(chat_server, monkeypatch):
    monkeypatch.delenv("LVA_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    model = OpenAICompatModel("tiny-vlm", chat_server.base_url + "/")
    answer = model.generate(FRAMES, "Which number?", max_new_tokens=4)
    assert answer.text == "B" and answer.prompt_tokens == 321 and answer.completion_tokens == 1
    assert answer.seconds > 0
    sent = chat_server.seen[0]
    assert sent["path"] == "/v1/chat/completions" and sent["auth"] is None
    assert (sent["model"], sent["max_tokens"], sent["temperature"]) == ("tiny-vlm", 4, 0)
    content = sent["messages"][0]["content"]
    assert [part["type"] for part in content] == ["image_url", "image_url", "text"]
    assert content[-1]["text"] == "Which number?"
    numbers = []
    for part in content[:2]:
        prefix, _, encoded = part["image_url"]["url"].partition(",")
        assert prefix == "data:image/jpeg;base64"
        numbers.append(read_frame_number(Image.open(io.BytesIO(base64.b64decode(encoded)))))
    assert numbers == [3, 28]  # the pictures arrive intact and in time order


def test_no_frames_and_time_labels(chat_server):
    model = OpenAICompatModel("m", chat_server.base_url, label_times=True)
    model.generate([], "Just text")
    assert chat_server.seen[0]["messages"][0]["content"] == [{"type": "text", "text": "Just text"}]
    model.generate(FRAMES, "Q")
    content = chat_server.seen[1]["messages"][0]["content"]
    assert [part.get("text") for part in content] == [
        "Frame at 0.0 s:", None, "Frame at 2.5 s:", None, "Q",
    ]  # fmt: skip


def test_the_key_is_sent_but_never_described(chat_server, monkeypatch):
    monkeypatch.setenv("LVA_API_KEY", "secret-token")
    model = load_model("openai:m", base_url=chat_server.base_url)
    model.generate([], "hi")
    assert chat_server.seen[0]["auth"] == "Bearer secret-token"
    assert "secret-token" not in json.dumps(model.describe())
    assert model.describe()["kind"] == "openai-compatible"


def test_busy_servers_are_retried_and_bad_requests_are_not(chat_server, monkeypatch):
    monkeypatch.setattr("time.sleep", lambda seconds: None)
    model = OpenAICompatModel("m", chat_server.base_url, retries=3)
    chat_server.fail_next = [503, 429]
    assert model.generate([], "hi").text == "B"
    assert len(chat_server.seen) == 3
    chat_server.fail_next = [400]
    with pytest.raises(ModelRequestError, match="HTTP 400"):
        model.generate([], "hi")
    assert len(chat_server.seen) == 4  # no retry after a bad request
    chat_server.fail_next = [500] * 4
    with pytest.raises(ModelRequestError, match="HTTP 500"):
        model.generate([], "hi")
    chat_server.reply = {"unexpected": True}
    with pytest.raises(ModelRequestError, match="unexpected reply"):
        model.generate([], "hi")


def test_model_specs():
    assert load_model("constant:Yes").generate([], "q").text == "Yes"
    with pytest.raises(ValueError, match="base-url"):
        load_model("openai:m")
    with pytest.raises(ValueError, match="unknown model spec"):
        load_model("llama")
