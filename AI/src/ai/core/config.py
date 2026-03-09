"""Application-level settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Global application settings.

    Values are loaded from environment variables (or an ``.env`` file).
    """

    # ── General ──────────────────────────────────────────────────────────────
    app_env: str = "dev"
    log_level: str = "INFO"

    # ── Paths ────────────────────────────────────────────────────────────────
    data_dir: str = "data"
    weights_dir: str = "weights"

    # ── Callback ─────────────────────────────────────────────────────────────
    callback_timeout: int = 30  # seconds
    callback_max_retries: int = 3

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings singleton."""
    return Settings()
