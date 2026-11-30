"""Environment configuration and Gemini client construction."""

from __future__ import annotations

import os

from dotenv import find_dotenv, load_dotenv
from google import genai

DEFAULT_MODEL = "gemini-4-hydrogen"
DEFAULT_FALLBACK_MODELS = ("gemini-3.5-flash-lite",)
PLACEHOLDER_KEYS = {"your-api-key-here", "your-api-key", "changeme", "replace-me"}


class ConfigError(RuntimeError):
    """Raised when the tool is not configured to call Gemini."""


def _load_env() -> None:
    """Load .env without overriding variables already set in the shell."""
    load_dotenv(override=False)
    cwd_dotenv = find_dotenv(usecwd=True)
    if cwd_dotenv:
        load_dotenv(cwd_dotenv, override=False)


def api_key(explicit: str | None = None) -> str:
    """Return a usable key: form input first, then shell env, then .env."""
    _load_env()
    key = (
        explicit
        or os.environ.get("GEMINI_API_KEY")
        or os.environ.get("GOOGLE_API_KEY")
        or ""
    ).strip()
    if not key or key.lower() in PLACEHOLDER_KEYS:
        raise ConfigError(
            "No Gemini API key found. Add GEMINI_API_KEY to .env "
            "(see .env.example), export it in your shell, or enter it in the web form."
        )
    return key


def has_api_key() -> bool:
    """Report whether a real key is available, without revealing it."""
    try:
        api_key()
    except ConfigError:
        return False
    return True


def model_name() -> str:
    _load_env()
    return os.environ.get("UNSAID_MODEL", DEFAULT_MODEL)


def fallback_models() -> list[str]:
    """Models to try when the primary model returns HTTP 503."""
    _load_env()
    raw = os.environ.get("UNSAID_FALLBACK_MODELS")
    if raw is None:
        return list(DEFAULT_FALLBACK_MODELS)
    return [name.strip() for name in raw.split(",") if name.strip()]


def make_client(key: str | None = None) -> genai.Client:
    return genai.Client(api_key=api_key(key))
