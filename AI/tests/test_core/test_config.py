from __future__ import annotations

import pytest
from pydantic import ValidationError

from ai.core.config import Settings, get_settings


def test_settings_defaults() -> None:
    """Default settings should load without errors."""
    settings = Settings()
    assert settings.app_env == "dev"
    assert settings.log_level == "INFO"
    assert settings.download_timeout == 120
    assert settings.callback_timeout == 30
    assert settings.callback_max_retries == 3
    assert settings.serve_pose_slow_factor is None
    assert settings.ai_api_key is None


def test_get_settings_returns_instance() -> None:
    """get_settings() should return a Settings instance."""
    get_settings.cache_clear()
    settings = get_settings()
    assert isinstance(settings, Settings)


def test_settings_rejects_non_positive_serve_pose_slow_factor(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SERVE_POSE_SLOW_FACTOR", "0")

    try:
        Settings()
    except ValidationError:
        pass
    else:
        raise AssertionError("Expected ValidationError for non-positive slow factor")
