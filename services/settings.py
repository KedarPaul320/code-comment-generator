"""Configuration loader with safe fallback when local config.py is absent."""

from __future__ import annotations

import os
from dataclasses import dataclass

try:
    import config as _user_config  # type: ignore[import-not-found]
except ImportError:
    _user_config = None


@dataclass(frozen=True)
class AppSettings:
    ollama_url: str
    ollama_model: str
    request_timeout_seconds: int
    max_code_chars: int


def load_settings() -> AppSettings:
    """Load runtime settings from config.py, falling back to environment defaults."""
    default_url = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
    default_model = os.environ.get("OLLAMA_MODEL", "llama3:latest")
    default_timeout = int(os.environ.get("REQUEST_TIMEOUT_SECONDS", "90"))
    default_max_chars = int(os.environ.get("MAX_CODE_CHARS", "20000"))

    if _user_config is None:
        return AppSettings(
            ollama_url=default_url,
            ollama_model=default_model,
            request_timeout_seconds=default_timeout,
            max_code_chars=default_max_chars,
        )

    return AppSettings(
        ollama_url=str(getattr(_user_config, "OLLAMA_URL", default_url)),
        ollama_model=str(getattr(_user_config, "OLLAMA_MODEL", default_model)),
        request_timeout_seconds=int(
            getattr(_user_config, "REQUEST_TIMEOUT_SECONDS", default_timeout)
        ),
        max_code_chars=int(getattr(_user_config, "MAX_CODE_CHARS", default_max_chars)),
    )


SETTINGS = load_settings()
OLLAMA_URL = SETTINGS.ollama_url
OLLAMA_MODEL = SETTINGS.ollama_model
REQUEST_TIMEOUT_SECONDS = SETTINGS.request_timeout_seconds
MAX_CODE_CHARS = SETTINGS.max_code_chars
