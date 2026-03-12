from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from ai.apps.serve_pose.schemas import SubAnalysisStartAccepted, SubAnalysisStartRequest
from ai.apps.serve_pose.service import run_analysis
from ai.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["serve_pose"])


@router.post(
    "/analyses/sub/{sub_analysis_id}/start",
    response_model=SubAnalysisStartAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
async def start_sub_analysis(
    sub_analysis_id: UUID,
    payload: SubAnalysisStartRequest,
    background_tasks: BackgroundTasks,
) -> SubAnalysisStartAccepted:
    """포즈 분석 요청을 수락하고 즉시 반환한다."""
    if sub_analysis_id != payload.sub_analysis_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Path sub_analysis_id does not match request body sub_analysis_id",
        )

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
        best_worst=payload.best_worst,
        wannabe_id=payload.wannabe_id,
        wannabe_name=payload.wannabe_name,
        wannabe_handedness=payload.wannabe_handedness,
        callback_base_url=payload.callback_base_url,
    )

    return SubAnalysisStartAccepted(sub_analysis_id=payload.sub_analysis_id)
