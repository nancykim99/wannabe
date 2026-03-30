"""Application-level settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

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
    serve_pose_pose_stabilization_mode: Literal["conservative", "hybrid", "aggressive"] = (
        "hybrid"
    )
    serve_pose_pose_ratio_min: float = Field(default=0.5, gt=0)
    serve_pose_pose_ratio_max: float = Field(default=1.5, gt=0)
    serve_pose_pose_joint_delta_max: float = Field(default=0.25, gt=0)
    serve_pose_pose_interp_max_gap: int = Field(default=6, ge=0)
    serve_pose_pose_ema_alpha: float = Field(default=0.35, ge=0, le=1)
    serve_pose_pose_relax_enabled: bool = True
    serve_pose_pose_relax_backswing_tail_ratio: float = Field(default=0.30, ge=0, le=1)
    serve_pose_pose_relax_joint_delta_multiplier: float = Field(default=3.0, ge=1)
    serve_pose_pose_relax_disable_ratio_check: bool = True
    serve_pose_pose_relax_ema_alpha: float = Field(default=0.85, ge=0, le=1)
    s3_endpoint_url: str | None = None
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    s3_region_name: str = "us-east-1"
    s3_addressing_style: str = "path"
    serve_pose_slow_factor: float | None = Field(default=None, gt=0)
    serve_pose_proportion_normalization_enabled: bool = True
    serve_pose_proportion_ratio_min: float = Field(default=0.5, gt=0)
    serve_pose_proportion_ratio_max: float = Field(default=2.0, gt=0)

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
