"""Turn texts into vectors that represent their meaning."""

import hashlib
import json
from http.client import HTTPException
from typing import Protocol
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from zambeel.storage import EmbeddingModel

OLLAMA_URL = "http://127.0.0.1:11434"
BATCH_SIZE = 16
TIMEOUT_SECONDS = 300


class Embedder(Protocol):
    """What the rest of Zambeel may expect from any embedder."""

    model: EmbeddingModel

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per text, in the same order."""


class FakeEmbedder:
    """An embedder for tests. It compares words, not meaning."""

    model = EmbeddingModel(name="fake", version="1", dimensions=64)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_text(text) for text in texts]

    def _embed_text(self, text: str) -> list[float]:
        # The small start value keeps the vector of an empty text usable.
        vector = [0.01] * self.model.dimensions
        for word in text.lower().split():
            digest = hashlib.sha256(word.encode()).digest()
            vector[digest[0] % self.model.dimensions] += 1.0
        return vector


class NoRedirects(HTTPRedirectHandler):
    """Refuses to be sent on to another address."""

    def redirect_request(self, *args):
        return None


class OllamaEmbedder:
    """An embedder that uses a model in Ollama, on the CPU."""

    def __init__(self, model_name: str, url: str = OLLAMA_URL):
        self.url = url
        # Ollama treats "bge-m3" and "bge-m3:latest" as the same model.
        self.name = model_name if ":" in model_name else f"{model_name}:latest"
        # Texts must go straight to Ollama: no proxies and no redirects.
        self.opener = build_opener(ProxyHandler({}), NoRedirects)
        self.model = EmbeddingModel(
            name=self.name,
            version=self._find_version(),
            dimensions=len(self.embed(["test"])[0]),
        )

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for first in range(0, len(texts), BATCH_SIZE):
            batch = texts[first : first + BATCH_SIZE]
            answer = self._call(
                "/api/embed",
                "embeddings",
                {
                    "model": self.name,
                    "input": batch,
                    # Report texts that are too long instead of cutting them.
                    "truncate": False,
                    # Put no part of the model on the graphics card.
                    "options": {"num_gpu": 0},
                },
            )
            if len(answer) != len(batch):
                raise RuntimeError("Ollama did not return one vector per text")
            vectors += answer
        return vectors

    def _find_version(self) -> str:
        """Return the fingerprint that Ollama gives this exact model."""
        for model in self._call("/api/tags", "models"):
            if model["name"] == self.name:
                if model.get("remote_host") or model.get("remote_model"):
                    raise RuntimeError(f"{self.name} does not run on this computer")
                return model["digest"]
        raise RuntimeError(
            f"the model {self.name} is missing, get it with: ollama pull {self.name}"
        )

    def _call(self, path: str, key: str, body: dict | None = None) -> list:
        """Send a request to Ollama and return this part of its answer."""
        data = None if body is None else json.dumps(body).encode()
        request = Request(
            self.url + path, data, headers={"Content-Type": "application/json"}
        )
        try:
            with self.opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                return json.load(response)[key]
        except HTTPError as error:
            message = error.read().decode(errors="replace")
            raise RuntimeError(f"Ollama reported an error: {message}") from error
        except TimeoutError as error:
            raise RuntimeError("Ollama took too long to answer") from error
        except (OSError, HTTPException) as error:
            raise RuntimeError(
                "Ollama cannot be reached, start it with: ollama serve"
            ) from error
        except (ValueError, KeyError, TypeError) as error:
            raise RuntimeError("Ollama gave an unexpected answer") from error
