from __future__ import annotations

import json
import math
from collections.abc import Callable
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request
from urllib.request import urlopen as stdlib_urlopen


OLLAMA_CAPABILITY_TIMEOUT_SECONDS = 15
OLLAMA_REQUEST_TIMEOUT_SECONDS = 180
OLLAMA_EMBEDDING_MODEL = "nomic-embed-text:v1.5"


class OllamaEmbeddingError(RuntimeError):
    """Ollama could not provide valid embeddings."""


def embed_ollama_texts(
    configured_url: str,
    texts: list[str],
    *,
    open_url: Callable[..., Any] = stdlib_urlopen,
) -> list[list[float]]:
    api_url = local_ollama_url(configured_url) + "/api/embed"
    payload = json.dumps(
        {"model": OLLAMA_EMBEDDING_MODEL, "input": texts, "truncate": False}
    ).encode("utf-8")
    request = Request(api_url, data=payload, headers={"Content-Type": "application/json"})
    try:
        with open_url(request, timeout=OLLAMA_REQUEST_TIMEOUT_SECONDS) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        detail = error.read(1000).decode("utf-8", errors="replace").strip()
        raise OllamaEmbeddingError(
            f"Ollama returned HTTP {error.code} for memory embeddings"
            + (f": {detail}" if detail else ".")
        ) from error
    except (URLError, TimeoutError, OSError) as error:
        raise OllamaEmbeddingError(f"Could not generate memory embeddings: {error}") from error
    except (UnicodeDecodeError, ValueError) as error:
        raise OllamaEmbeddingError("Ollama returned invalid JSON for memory embeddings.") from error
    embeddings = result.get("embeddings") if isinstance(result, dict) else None
    if not isinstance(embeddings, list) or len(embeddings) != len(texts):
        raise OllamaEmbeddingError("Ollama returned an unexpected number of memory embeddings.")
    vectors: list[list[float]] = []
    for vector in embeddings:
        if (
            not isinstance(vector, list)
            or not vector
            or any(
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                for value in vector
            )
        ):
            raise OllamaEmbeddingError("Ollama returned an invalid memory embedding.")
        try:
            values = [float(value) for value in vector]
        except OverflowError as error:
            raise OllamaEmbeddingError("Ollama returned an invalid memory embedding.") from error
        if not all(math.isfinite(value) for value in values):
            raise OllamaEmbeddingError("Ollama returned an invalid memory embedding.")
        norm = math.hypot(*values)
        if not math.isfinite(norm) or norm == 0:
            raise OllamaEmbeddingError("Ollama returned an invalid memory embedding.")
        vectors.append([value / norm for value in values])
    if vectors and any(len(vector) != len(vectors[0]) for vector in vectors):
        raise OllamaEmbeddingError("Ollama returned inconsistent memory embedding dimensions.")
    return vectors


def local_ollama_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "http" or parsed.hostname not in {
        "localhost",
        "127.0.0.1",
        "::1",
    }:
        raise ValueError("Ollama URL must use http://localhost, 127.0.0.1, or ::1.")
    return url.rstrip("/")


def list_ollama_models(
    configured_url: str,
    *,
    open_url: Callable[..., Any] = stdlib_urlopen,
) -> list[str]:
    api_url = local_ollama_url(configured_url) + "/api/tags"
    try:
        with open_url(
            api_url, timeout=OLLAMA_CAPABILITY_TIMEOUT_SECONDS
        ) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise RuntimeError(
            f"Ollama returned HTTP {error.code} while listing installed models."
        ) from error
    except URLError as error:
        raise RuntimeError(
            f"Could not list installed Ollama models at {api_url}: {error.reason}."
        ) from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RuntimeError(
            "Ollama returned invalid JSON while listing models."
        ) from error
    if not isinstance(result, dict) or not isinstance(result.get("models"), list):
        raise RuntimeError("Ollama returned an unexpected model list.")
    names = []
    for model in result["models"]:
        if not isinstance(model, dict) or not isinstance(model.get("name"), str):
            raise RuntimeError("Ollama returned an invalid model in its model list.")
        name = model["name"].strip()
        if not name:
            raise RuntimeError("Ollama returned an empty model name.")
        names.append(name)
    return sorted(set(names), key=str.casefold)


def load_ollama_model(
    configured_url: str,
    model: str,
    *,
    open_url: Callable[..., Any] = stdlib_urlopen,
) -> None:
    api_url = local_ollama_url(configured_url) + "/api/generate"
    payload = json.dumps(
        {"model": model, "prompt": "", "stream": False, "keep_alive": "5m"}
    ).encode("utf-8")
    request = Request(
        api_url, data=payload, headers={"Content-Type": "application/json"}
    )
    try:
        with open_url(request, timeout=OLLAMA_REQUEST_TIMEOUT_SECONDS) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        detail = error.read(1000).decode("utf-8", errors="replace").strip()
        message = f"Ollama returned HTTP {error.code} while loading {model}."
        if detail:
            message += f"\n{detail}"
        raise RuntimeError(message) from error
    except URLError as error:
        raise RuntimeError(
            f"Could not load {model} from Ollama at {api_url}: {error.reason}."
        ) from error
    except json.JSONDecodeError as error:
        raise RuntimeError(
            "Ollama returned invalid JSON while loading the model."
        ) from error
    if not isinstance(result, dict):
        raise RuntimeError(
            "Ollama returned an unexpected response while loading the model."
        )
    if result.get("error"):
        raise RuntimeError(f"Ollama error while loading {model}: {result['error']}")


def ollama_model_capabilities(
    configured_url: str,
    model: str,
    *,
    open_url: Callable[..., Any] = stdlib_urlopen,
) -> frozenset[str]:
    api_url = local_ollama_url(configured_url) + "/api/show"
    payload = json.dumps({"model": model}).encode("utf-8")
    request = Request(
        api_url, data=payload, headers={"Content-Type": "application/json"}
    )
    try:
        with open_url(
            request, timeout=OLLAMA_CAPABILITY_TIMEOUT_SECONDS
        ) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        detail = error.read(1000).decode("utf-8", errors="replace").strip()
        message = (
            f"Ollama returned HTTP {error.code} while checking {model} capabilities."
        )
        if detail:
            message += f"\n{detail}"
        raise RuntimeError(message) from error
    except URLError as error:
        raise RuntimeError(
            f"Could not check {model} capabilities at {api_url}: {error.reason}."
        ) from error
    except json.JSONDecodeError as error:
        raise RuntimeError(
            "Ollama returned invalid JSON while checking model capabilities."
        ) from error
    if not isinstance(result, dict):
        raise RuntimeError(
            "Ollama returned an unexpected response while checking model capabilities."
        )
    capabilities = result.get("capabilities")
    if not isinstance(capabilities, list) or not all(
        isinstance(capability, str) for capability in capabilities
    ):
        raise RuntimeError(
            "Ollama did not provide model capabilities. Update Ollama and try again."
        )
    return frozenset(capability.lower() for capability in capabilities)


def ollama_http_error_message(
    api_url: str, status: int, response_body: str
) -> str:
    try:
        error_data = json.loads(response_body)
    except json.JSONDecodeError:
        error_data = {}
    error_text = json.dumps(error_data).lower()
    if (
        status == 400
        and "multimodal data provided" in error_text
        and "model does not support multimodal requests" in error_text
    ):
        return (
            "Ollama rejected the screenshot because the selected model does not "
            "support images. Change the model to one that supports both vision "
            "and tool calling and retry."
        )

    message = f"Ollama returned HTTP {status} at {api_url}."
    if response_body:
        message += f"\n{response_body}"
    return message
