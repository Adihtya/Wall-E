"""wall-e configuration.

Data home (WALLE_HOME) defaults to ~/Library/Application Support/wall-e on macOS.
Secrets come from a gitignored `.env` in the repo root; real environment
variables override the file. Nothing here prints secrets in clear text.
"""

from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


def default_walle_home() -> Path:
    override = os.environ.get("WALLE_HOME")
    if override:
        return Path(override).expanduser()
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "wall-e"
    return Path.home() / ".local" / "share" / "wall-e"


def get_walle_home() -> Path:
    return default_walle_home()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="WALLE_",
        extra="ignore",
    )

    # Brain (OpenAI-compatible endpoint)
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: SecretStr | None = None
    llm_model: str | None = None

    # Voice
    whisper_model_path: str | None = None
    wake_word_enabled: bool = True

    # Daemon (localhost only)
    daemon_host: str = "127.0.0.1"
    daemon_port: int = 8765
    daemon_token: SecretStr | None = None

    # GitHub / Home Assistant
    github_auto_comment: bool = False
    ha_url: str | None = None
    ha_token: SecretStr | None = None

    # Proactivity
    quiet_hours: str = "22:00-07:00"
    proactive_enabled: bool = True

    def resolved_whisper_model(self) -> Path:
        if self.whisper_model_path:
            return Path(self.whisper_model_path).expanduser()
        return get_walle_home() / "models" / "ggml-small.en.bin"

    def db_path(self) -> Path:
        return get_walle_home() / "wall-e.db"


def get_settings() -> Settings:
    """Fresh settings each call (env changes in tests take effect)."""
    return Settings()


def ensure_walle_home() -> Path:
    home = get_walle_home()
    for sub in ("models", "artifacts", "logs"):
        (home / sub).mkdir(parents=True, exist_ok=True)
    return home


def mask_secret(secret: SecretStr | None) -> str:
    """Redacted display value: 'not set' or '••••last4'."""
    if secret is None:
        return "not set"
    value = secret.get_secret_value()
    if not value:
        return "not set"
    return f"…{value[-4:]}" if len(value) >= 4 else "…"
