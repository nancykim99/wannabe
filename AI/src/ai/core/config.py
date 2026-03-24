"""Application-level settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Global application settings.

    Values are loaded from environment variables (or an ``.env`` file).
    """

    app_env: str = "dev"
    log_level: str = "INFO"

    data_dir: str = "data"
    weights_dir: str = "weights"
    serve_pose_reference_dir: str = "serve_pose/references"
    serve_pose_analysis_dir: str = "serve_pose/analyses"
    serve_pose_callback_base_url: str | None = None
    serve_pose_be_base_url: str | None = None
    serve_pose_form_only_mode: bool = True
    serve_pose_upload_timeout: int = 30
    s3_endpoint_url: str | None = None
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    s3_region_name: str = "us-east-1"
    s3_addressing_style: str = "path"
    serve_pose_slow_factor: float | None = Field(default=None, gt=0)

    # TODO: 추후 변경 필요
    download_timeout: int = 120  # seconds
    callback_timeout: int = 30  # seconds
    callback_max_retries: int = 3
    ai_api_key: str | None = None

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings singleton."""
    return Settings()
