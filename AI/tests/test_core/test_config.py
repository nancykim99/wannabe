from __future__ import annotations

import pytest
from pydantic import ValidationError

from ai.core.config import Settings, get_settings


def test_settings_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """Default settings should load without errors."""
    monkeypatch.delenv("SERVE_POSE_CALLBACK_BASE_URL", raising=False)
    monkeypatch.delenv("S3_ENDPOINT_URL", raising=False)
    monkeypatch.delenv("S3_ACCESS_KEY_ID", raising=False)
    monkeypatch.delenv("S3_SECRET_ACCESS_KEY", raising=False)
    monkeypatch.delenv("S3_REGION_NAME", raising=False)
    monkeypatch.delenv("S3_ADDRESSING_STYLE", raising=False)
    monkeypatch.delenv("AI_API_KEY", raising=False)
    settings = Settings(_env_file=None)
    assert settings.app_env == "dev"
    assert settings.log_level == "INFO"
    assert settings.download_timeout == 120
    assert settings.callback_timeout == 30
    assert settings.callback_max_retries == 3
    assert settings.serve_pose_callback_base_url is None
    assert settings.s3_endpoint_url is None
    assert settings.s3_access_key_id is None
    assert settings.s3_secret_access_key is None
    assert settings.s3_region_name == "us-east-1"
    assert settings.s3_addressing_style == "path"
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
