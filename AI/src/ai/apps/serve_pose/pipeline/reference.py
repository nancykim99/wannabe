from __future__ import annotations

from pathlib import Path
from uuid import UUID

from ai.core.config import get_settings
from ai.core.logging import get_logger

logger = get_logger(__name__)

REFERENCE_VIDEO_NAME = "reference.mp4"


def ensure_analysis_workspace(analysis_id: UUID) -> Path:
    """단일 분석 요청에 사용할 작업 디렉터리를 생성하고 반환한다."""
    settings = get_settings()
    workspace = Path(settings.data_dir) / settings.serve_pose_analysis_dir / str(analysis_id)
    workspace.mkdir(parents=True, exist_ok=True)
    logger.info("분석 작업 디렉터리 준비 완료: analysis_id=%s path=%s", analysis_id, workspace)
    return workspace


def get_reference_video_path(wannabe_id: UUID) -> Path:
    """wannabe 기준 로컬 레퍼런스 영상 경로를 찾는다."""
    settings = get_settings()
    reference_path = (
        Path(settings.data_dir)
        / settings.serve_pose_reference_dir
        / str(wannabe_id)
        / REFERENCE_VIDEO_NAME
    )
    logger.info(
        "레퍼런스 영상 경로 확인: wannabe_id=%s path=%s",
        wannabe_id,
        reference_path,
    )
    if not reference_path.exists():
        raise FileNotFoundError(f"Reference video not found for wannabe_id={wannabe_id}")
    return reference_path
