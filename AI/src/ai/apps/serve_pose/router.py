from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, status

from ai.apps.serve_pose.schemas import AnalysisAccepted, AnalysisRequest
from ai.apps.serve_pose.service import run_analysis
from ai.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["serve_pose"])


@router.post(
    "/api/v1/analyses",
    response_model=AnalysisAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
@router.post(
    "/serve-pose/analyze",
    response_model=AnalysisAccepted,
    status_code=status.HTTP_202_ACCEPTED,
    include_in_schema=False,
)
async def analyze(
    payload: AnalysisRequest,
    background_tasks: BackgroundTasks,
) -> AnalysisAccepted:
    """Accept a pose analysis request and return immediately."""
    logger.info(
        "Accepted pose analysis: analysis_id=%s video_url=%s",
        payload.analysis_id,
        payload.video_url,
    )

    background_tasks.add_task(
        run_analysis,
        analysis_id=payload.analysis_id,
        video_url=payload.video_url,
        callback_url=payload.callback_url,
        wannabe_id=payload.wannabe_id,
    )

    return AnalysisAccepted(analysis_id=payload.analysis_id)
