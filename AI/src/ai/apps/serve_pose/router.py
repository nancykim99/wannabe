from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, status

from ai.apps.serve_pose.schemas import SubAnalysisStartAccepted, SubAnalysisStartRequest
from ai.apps.serve_pose.service import run_analysis
from ai.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["serve_pose"])


@router.post(
    "/analyses/sub/start",
    response_model=SubAnalysisStartAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
async def start_sub_analysis(
    payload: SubAnalysisStartRequest,
    background_tasks: BackgroundTasks,
) -> SubAnalysisStartAccepted:
    """포즈 분석 요청을 수락하고 즉시 반환한다."""
    logger.info(
        "Accepted serve-pose sub analysis: sub_analysis_id=%s s3_bucket=%s s3_key=%s",
        payload.sub_analysis_id,
        payload.s3_bucket,
        payload.s3_key,
    )

    background_tasks.add_task(
        run_analysis,
        sub_analysis_id=payload.sub_analysis_id,
        total_analysis_id=payload.total_analysis_id,
        s3_bucket=payload.s3_bucket,
        s3_key=payload.s3_key,
        wannabe_id=payload.wannabe_id,
        wannabe_name=payload.wannabe_name,
        wannabe_handedness=payload.wannabe_handedness,
    )

    return SubAnalysisStartAccepted(sub_analysis_id=payload.sub_analysis_id)
