"""Talk to Ollama, the program that runs the AI models on this computer."""

import json
from collections.abc import Callable
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

OLLAMA_URL = "http://127.0.0.1:11434"
TIMEOUT_SECONDS = 300


class NoRedirects(HTTPRedirectHandler):
    """Refuses to be sent on to another address."""

    def redirect_request(self, *args):
        return None


class Ollama:
    """A connection to one model. Texts never leave this computer."""

    def __init__(self, model_name: str, url: str = OLLAMA_URL):
        if urlsplit(url).hostname != "127.0.0.1":
            raise ValueError(f"{url} is not on this computer")
        self.url = url
        # Ollama treats "bge-m3" and "bge-m3:latest" as the same model.
        self.name = model_name if ":" in model_name else f"{model_name}:latest"
        # Texts must go straight to Ollama: no proxies and no redirects.
        self.opener = build_opener(ProxyHandler({}), NoRedirects)
        # The fingerprint that Ollama gives this exact model.
        self.version = self.call("/api/tags", self._read_version)

    def _read_version(self, answer: dict) -> str:
        for model in answer["models"]:
            if model["name"] == self.name:
                if model.get("remote_host") or model.get("remote_model"):
                    raise RuntimeError(f"{self.name} does not run on this computer")
                return model["digest"]
        raise RuntimeError(
            f"the model {self.name} is missing, get it with: ollama pull {self.name}"
        )

    def call[T](
        self, path: str, read: Callable[[dict], T], body: dict | None = None
    ) -> T:
        """Send a request to Ollama. "read" takes what is needed from the answer."""
        data = None if body is None else json.dumps(body).encode()
        request = Request(
            self.url + path, data, headers={"Content-Type": "application/json"}
        )
        try:
            with self.opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                return read(json.load(response))
        except HTTPError as error:
            message = error.read().decode(errors="replace")
            raise RuntimeError(f"Ollama reported an error: {message}") from error
        except TimeoutError as error:
            raise RuntimeError("Ollama took too long to answer") from error
        except (OSError, HTTPException) as error:
            raise RuntimeError(
                "Ollama cannot be reached, start it with: ollama serve"
            ) from error
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise RuntimeError("Ollama gave an unexpected answer") from error
