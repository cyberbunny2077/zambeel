"""Tests for creating embeddings."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Event, Thread

import pytest

from zambeel import ollama
from zambeel.config import Config
from zambeel.embeddings import FakeEmbedder, OllamaEmbedder


def distance(a, b):
    """Return the cosine distance, which the storage uses too."""
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return 1 - dot / (sum(x * x for x in a) * sum(y * y for y in b)) ** 0.5


MODELS = [
    {"name": "small:latest", "digest": "abc"},
    {"name": "online:latest", "digest": "def", "remote_host": "https://example.com"},
]


class OllamaStandIn(BaseHTTPRequestHandler):
    """Answers like Ollama. The vector of a text holds only its length."""

    def do_GET(self):
        self.answer(200, {"models": MODELS})

    def do_POST(self):
        length = int(self.headers["Content-Length"])
        body = json.loads(self.rfile.read(length))
        self.server.requests.append(body)
        if "too long" in body["input"]:
            self.answer(400, {"error": "the input length exceeds the context length"})
        elif "not JSON" in body["input"]:
            self.answer(200, "<html>", raw=True)
        elif "wrong JSON" in body["input"]:
            self.answer(200, {"something": "else"})
        elif "wrong vectors" in body["input"]:
            self.answer(200, {"embeddings": [None]})
        elif "vector missing" in body["input"]:
            self.answer(200, {"embeddings": []})
        elif "redirect" in body["input"]:
            self.answer(302, {}, location=f"{self.server.url}/elsewhere")
        elif "slow" in body["input"]:
            self.server.stop_waiting.wait()
        elif "disconnect" in body["input"]:
            pass
        else:
            self.answer(200, {"embeddings": [[len(t), 1.0] for t in body["input"]]})

    def answer(self, status, content, raw=False, location=None):
        self.send_response(status)
        if location:
            self.send_header("Location", location)
        self.end_headers()
        self.wfile.write((content if raw else json.dumps(content)).encode())

    def log_message(self, *args):
        pass


@pytest.fixture
def server():
    with HTTPServer(("127.0.0.1", 0), OllamaStandIn) as server:
        server.requests = []
        server.stop_waiting = Event()
        server.url = f"http://127.0.0.1:{server.server_port}"
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        yield server
        server.stop_waiting.set()
        server.shutdown()
        thread.join()


def test_fake_is_predictable_and_prefers_shared_words():
    texts = ["the rent is due", "pets need consent", ""]
    rent, pets, empty = FakeEmbedder().embed(texts)
    question = FakeEmbedder().embed(["when is the rent due"])[0]

    assert FakeEmbedder().embed(texts) == [rent, pets, empty]
    assert {len(rent), len(pets), len(empty)} == {FakeEmbedder.model.dimensions}
    assert distance(question, rent) < distance(question, pets)


def test_ollama_model_is_described(server):
    model = OllamaEmbedder("small", server.url).model
    assert (model.name, model.version, model.dimensions) == (
        "small:latest",
        "abc",
        2,
    )


def test_many_texts_keep_their_order(server):
    texts = ["x" * length for length in range(1, 41)]
    vectors = OllamaEmbedder("small", server.url).embed(texts)

    assert [vector[0] for vector in vectors] == list(range(1, 41))
    # The first request finds out the vector length, the others hold the texts.
    assert [len(body["input"]) for body in server.requests] == [1, 16, 16, 8]


def test_ollama_must_use_the_cpu_and_not_cut_texts(server):
    OllamaEmbedder("small", server.url)
    for body in server.requests:
        assert body["truncate"] is False
        assert body["options"] == {"num_gpu": 0}


@pytest.mark.parametrize(
    "text, message",
    [
        ("too long", "exceeds the context length"),
        ("not JSON", "unexpected answer"),
        ("wrong JSON", "unexpected answer"),
        ("wrong vectors", "unexpected answer"),
        ("vector missing", "one vector per text"),
        ("redirect", "reported an error"),
        ("disconnect", "cannot be reached"),
        ("slow", "too long to answer"),
    ],
)
def test_problems_with_ollama_are_reported(server, monkeypatch, text, message):
    embedder = OllamaEmbedder("small", server.url)
    monkeypatch.setattr(ollama, "TIMEOUT_SECONDS", 0.5)
    with pytest.raises(RuntimeError, match=message):
        embedder.embed([text])


def test_texts_are_not_sent_to_a_proxy(server, monkeypatch):
    # Nothing answers at this proxy address, so using it would fail.
    monkeypatch.setenv("http_proxy", "http://127.0.0.1:0")
    monkeypatch.delenv("no_proxy", raising=False)
    monkeypatch.delenv("NO_PROXY", raising=False)
    assert OllamaEmbedder("small", server.url).embed(["abc"]) == [[3, 1.0]]


def test_online_model_is_refused_before_texts_are_sent(server):
    with pytest.raises(RuntimeError, match="does not run on this computer"):
        OllamaEmbedder("online", server.url)
    assert server.requests == []


def test_missing_model_is_reported(server):
    with pytest.raises(RuntimeError, match="ollama pull other"):
        OllamaEmbedder("other", server.url)


def test_other_computer_is_refused():
    with pytest.raises(ValueError, match="is not on this computer"):
        OllamaEmbedder("small", "http://192.168.0.2:11434")


def test_stopped_ollama_is_reported():
    # Nothing can listen on port 0, so this connection always fails.
    with pytest.raises(RuntimeError, match="ollama serve"):
        OllamaEmbedder("small", "http://127.0.0.1:0")


@pytest.mark.ollama
def test_real_model_finds_the_meaning_on_the_cpu():
    embedder = OllamaEmbedder(Config().embedding_model)
    question, pets, rent, haustiere = embedder.embed(
        [
            "Am I allowed to have a dog?",
            "Keeping pets requires consent.",
            "The rent is due monthly.",
            "Die Haltung von Haustieren bedarf der Zustimmung.",
        ]
    )
    assert embedder.model.dimensions == 1024
    assert distance(question, pets) < distance(question, rent)
    assert distance(question, haustiere) < distance(question, rent)

    loaded = embedder.ollama.call("/api/ps", lambda answer: answer["models"])
    assert [m["size_vram"] for m in loaded if m["name"] == embedder.model.name] == [0]
