"""Prompt construction and Ollama HTTP client using Python standard library."""

from __future__ import annotations

import json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from services.settings import OLLAMA_MODEL, OLLAMA_URL, REQUEST_TIMEOUT_SECONDS


class OllamaConnectionError(ConnectionError):
    """Raised when the local Ollama endpoint cannot be reached."""


class OllamaTimeoutError(TimeoutError):
    """Raised when Ollama does not respond within the configured timeout."""


class OllamaAPIError(RuntimeError):
    """Raised when Ollama returns a non-success HTTP status or malformed payload."""


@dataclass(frozen=True)
class OllamaHealth:
    reachable: bool
    detail: str
    models: tuple[str, ...] = ()


_STYLE_GUIDANCE: dict[str, str] = {
    "concise": (
        "Keep comments concise: add a short header comment above each class or function "
        "and brief inline notes only on non-obvious logic."
    ),
    "balanced": (
        "Write a comment above each class, function, or module explaining its purpose and inputs/outputs. "
        "Add brief block comments above logical sections and crisp single-line comments for key statements."
    ),
    "detailed": (
        "Write thorough header comments above every module, class, and function including parameters, "
        "return values, and edge cases. Add clear block comments for each logical step and explanatory "
        "inline comments for individual operations."
    ),
}


def build_prompt(code: str, language: str, style: str = "balanced") -> str:
    """Build the instruction prompt sent to Ollama."""
    guidance = _STYLE_GUIDANCE.get(style, _STYLE_GUIDANCE["balanced"])
    return (
        f"Add comments to the following {language} code:\n"
        "Add clear, descriptive comments to explain exactly what each part does without making "
        "any changes to existing code lines, indentation, or overall structure.\n"
        f"{guidance}\n"
        "Use the standard comment style for the given programming language and return only the commented code.\n"
        "Code:\n"
        f"{code}"
    )


def strip_code_fence(text: str) -> str:
    """Models often wrap their reply in ```lang ... ``` — strip that if present."""
    cleaned = text.strip()
    match = re.match(r"^```[a-zA-Z0-9+#\-_]*\r?\n([\s\S]*?)\r?\n?```$", cleaned)
    return match.group(1) if match else cleaned


def call_ollama(
    prompt: str,
    *,
    url: str | None = None,
    model: str | None = None,
    timeout: int | None = None,
) -> str:
    """Send a prompt to the local Ollama generate API and return its raw text response."""
    endpoint = url or OLLAMA_URL
    model_name = model or OLLAMA_MODEL
    timeout_s = timeout if timeout is not None else REQUEST_TIMEOUT_SECONDS

    payload = json.dumps(
        {"model": model_name, "prompt": prompt, "stream": False}
    ).encode("utf-8")

    request = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as resp:
            raw_body = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        body_preview = exc.read().decode("utf-8", errors="replace")[:200]
        raise OllamaAPIError(f"Ollama returned HTTP {exc.code}: {body_preview}") from exc
    except urllib.error.URLError as exc:
        reason = exc.reason
        if isinstance(reason, (socket.timeout, TimeoutError)):
            raise OllamaTimeoutError("Ollama request timed out.") from exc
        raise OllamaConnectionError(f"Unable to reach Ollama at {endpoint}.") from exc
    except (socket.timeout, TimeoutError) as exc:
        raise OllamaTimeoutError("Ollama request timed out.") from exc

    try:
        data = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise OllamaAPIError("Ollama returned invalid JSON.") from exc

    return str(data.get("response", ""))


def check_ollama_status(url: str | None = None, timeout: float = 2.0) -> OllamaHealth:
    """Ping Ollama's /api/tags endpoint to report live connectivity and installed models."""
    endpoint = url or OLLAMA_URL
    parsed = urllib.parse.urlsplit(endpoint)
    tags_url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, "/api/tags", "", ""))

    request = urllib.request.Request(tags_url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
    except (urllib.error.URLError, TimeoutError, socket.timeout, OSError):
        return OllamaHealth(
            reachable=False,
            detail=f"No Ollama daemon detected at {parsed.netloc or endpoint}.",
        )
    except json.JSONDecodeError:
        return OllamaHealth(
            reachable=False,
            detail=f"Endpoint {tags_url} responded with unexpected content.",
        )

    models = tuple(
        str(item.get("name", ""))
        for item in payload.get("models", [])
        if isinstance(item, dict) and item.get("name")
    )
    if models:
        return OllamaHealth(
            reachable=True,
            detail=f"Connected to {parsed.netloc} with {len(models)} model(s) ready.",
            models=models,
        )
    return OllamaHealth(
        reachable=True,
        detail=f"Connected to {parsed.netloc}, but no local models are pulled yet.",
    )
