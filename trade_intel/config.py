"""Configuration and secret-loading helpers.

Secrets are read from environment variables (optionally loaded from a local `.env`
file via `python-dotenv`) or from Streamlit secrets (`st.secrets`). Keys must never
be hard-coded, logged, or rendered in the UI.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from trade_intel.constants import (
    API_MAX_RETRIES,
    API_MIN_REQUEST_INTERVAL_SECONDS,
    API_TIMEOUT_SECONDS,
    CACHE_TTL_SECONDS,
    COMTRADE_API_URL,
    DEFAULT_MAX_RECORDS,
)

ENV_KEY_NAME = "UN_COMTRADE_API_KEY"
_PLACEHOLDER_VALUES = {
    "",
    "your_subscription_key_here",
    "<your-key>",
    "your_api_key_here",
    "replace_me",
}


@dataclass(frozen=True)
class AppConfig:
    """Runtime configuration for the UN Comtrade client and caching layer."""

    api_key: str | None
    api_url: str = COMTRADE_API_URL
    timeout_seconds: int = API_TIMEOUT_SECONDS
    max_records: int = DEFAULT_MAX_RECORDS
    min_request_interval_seconds: float = API_MIN_REQUEST_INTERVAL_SECONDS
    max_retries: int = API_MAX_RETRIES
    cache_ttl_seconds: int = CACHE_TTL_SECONDS

    @property
    def has_api_key(self) -> bool:
        """Return True when a non-placeholder subscription key is configured."""
        return bool(self.api_key)


def _clean_key(raw_value: object) -> str | None:
    if not isinstance(raw_value, str):
        return None
    cleaned = raw_value.strip()
    if cleaned.lower() in _PLACEHOLDER_VALUES:
        return None
    return cleaned


def _read_streamlit_secret(key_name: str) -> str | None:
    """Safely read a secret from Streamlit without crashing outside Streamlit."""
    try:
        import streamlit as st
        from streamlit.errors import StreamlitSecretNotFoundError

        if key_name in st.secrets:
            return _clean_key(st.secrets[key_name])
    except (ImportError, FileNotFoundError, KeyError, StreamlitSecretNotFoundError, RuntimeError):
        # Running under pytest, CLI, or without secrets.toml configured.
        return None
    return None


def load_api_key() -> str | None:
    """Load the UN Comtrade subscription key from env / .env or Streamlit secrets."""
    load_dotenv(override=False)
    env_key = _clean_key(os.getenv(ENV_KEY_NAME))
    if env_key:
        return env_key
    return _read_streamlit_secret(ENV_KEY_NAME)


def load_config() -> AppConfig:
    """Build the runtime application configuration."""
    return AppConfig(api_key=load_api_key())
