"""Turn texts into vectors that represent their meaning."""

import hashlib
from typing import Protocol

from zambeel.ollama import OLLAMA_URL, Ollama
from zambeel.storage import EmbeddingModel

BATCH_SIZE = 16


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


class OllamaEmbedder:
    """An embedder that uses a model in Ollama, on the CPU."""

    def __init__(self, model_name: str, url: str = OLLAMA_URL):
        self.ollama = Ollama(model_name, url)
        self.model = EmbeddingModel(
            name=self.ollama.name,
            version=self.ollama.version,
            dimensions=len(self.embed(["test"])[0]),
        )

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for first in range(0, len(texts), BATCH_SIZE):
            batch = texts[first : first + BATCH_SIZE]
            answer = self.ollama.call(
                "/api/embed",
                read_vectors,
                {
                    "model": self.ollama.name,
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


def read_vectors(answer: dict) -> list[list[float]]:
    return [[float(number) for number in vector] for vector in answer["embeddings"]]
