from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from uuid import UUID

import httpx

from ai.apps.serve_pose.schemas import AnalysisCallbackPayload
from ai.core.callback import send_callback_async
from ai.core.config import get_settings
from ai.core.logging import get_logger

logger = get_logger(__name__)

DEFAULT_ANALYSIS_FPS = 30.0


async def _download_video(video_url: str) -> Path:
    """로컬에 임시 파일로 input video 다운로드"""
    settings = get_settings()
    suffix = Path(urlparse(video_url).path).suffix or ".mp4"

    async with httpx.AsyncClient(timeout=settings.download_timeout) as client:
        response = await client.get(video_url, follow_redirects=True)
        response.raise_for_status()

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
        temp_file.write(response.content)
        return Path(temp_file.name)


def _analyze_video(
    video_path: Path,
    *,
    wannabe_id: UUID | None = None,
) -> dict[str, Any]:
    """자세 분석 파이프라인 실행 및 분석 결과 JSON 반환"""
    # TODO: 실제 pose extraction pipeline 호출
    return {
        "analysis_source": "placeholder",
        "video_file": video_path.name,
        "wannabe_id": str(wannabe_id) if wannabe_id is not None else None,
        "fps": DEFAULT_ANALYSIS_FPS,
    }


def _cleanup_download(path: Path) -> None:
    """다운로드 임시 파일 삭제"""
    try:
        path.unlink(missing_ok=True)
    except OSError:
        logger.warning("Failed to remove temporary video: path=%s", path)


async def run_analysis(
    analysis_id: UUID,
    video_url: str,
    callback_url: str,
    wannabe_id: UUID | None = None,
) -> None:
    """자세 분석 실행 및 callback으로 결과 전송"""
    logger.info(
        "Starting pose analysis: analysis_id=%s video_url=%s wannabe_id=%s",
        analysis_id,
        video_url,
        wannabe_id,
    )

    local_video_path: Path | None = None

    try:
        local_video_path = await _download_video(video_url)
        result_json = _analyze_video(local_video_path, wannabe_id=wannabe_id)
        logger.info(
            "Pose analysis completed: analysis_id=%s local_video=%s",
            analysis_id,
            local_video_path,
        )
        payload = AnalysisCallbackPayload.success(result_json)
    except Exception as exc:
        logger.exception("Pose analysis failed: analysis_id=%s", analysis_id)
        payload = AnalysisCallbackPayload.failure(str(exc))
    finally:
        if local_video_path is not None:
            _cleanup_download(local_video_path)

    await send_callback_async(callback_url, payload.model_dump(exclude_none=True))
