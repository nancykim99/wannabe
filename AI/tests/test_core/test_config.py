"""Tests for ai.core.config."""

from __future__ import annotations

from ai.core.config import Settings, get_settings


def test_settings_defaults() -> None:
    """Default settings should load without errors."""
    settings = Settings()
    assert settings.app_env == "dev"
    assert settings.log_level == "INFO"
    assert settings.callback_timeout == 30
    assert settings.callback_max_retries == 3


def test_get_settings_returns_instance() -> None:
    """get_settings() should return a Settings instance."""
    get_settings.cache_clear()  # ensure fresh
    settings = get_settings()
    assert isinstance(settings, Settings)
