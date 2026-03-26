from __future__ import annotations

import time
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from ai.apps.serve_pose.schemas import (
    SubAnalysisStartAccepted,
    SubAnalysisStartRequest,
    TotalAnalysisStartAccepted,
    TotalAnalysisStartRequest,
)
from ai.apps.serve_pose.service import run_analysis
from ai.apps.serve_pose.total_service import run_total_analysis
from ai.core.logging import get_logger
from ai.core.time_utils import elapsed_ms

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
    return _schedule_sub_analysis(
        payload,
        background_tasks,
        route_path="/analyses/sub/start",
    )


@router.post(
    "/analyses/sub/{sub_analysis_id}/start",
    response_model=SubAnalysisStartAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
async def start_sub_analysis_with_path(
    sub_analysis_id: UUID,
    payload: SubAnalysisStartRequest,
    background_tasks: BackgroundTasks,
) -> SubAnalysisStartAccepted:
    if sub_analysis_id != payload.sub_analysis_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Path sub_analysis_id must match payload.sub_analysis_id",
        )
    return _schedule_sub_analysis(
        payload,
        background_tasks,
        route_path="/analyses/sub/{sub_analysis_id}/start",
    )


@router.post(
    "/analyses/total/start",
    response_model=TotalAnalysisStartAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
async def start_total_analysis(
    payload: TotalAnalysisStartRequest,
    background_tasks: BackgroundTasks,
) -> TotalAnalysisStartAccepted:
    request_started = time.perf_counter()
    logger.info(
        "Accepted serve-pose total analysis: total_analysis_id=%s s3_bucket=%s s3_key=%s",
        payload.total_analysis_id,
        payload.s3_bucket,
        payload.s3_key,
    )

    # TODO: 이벤트 루프 블로킹 주의
    enqueue_started = time.perf_counter()
    background_tasks.add_task(
        run_total_analysis,
        total_analysis_id=payload.total_analysis_id,
        s3_bucket=payload.s3_bucket,
        s3_key=payload.s3_key,
        player_info=payload.player_info,
        wannabe_id=payload.wannabe_id,
        wannabe_name=payload.wannabe_name,
        wannabe_handedness=payload.wannabe_handedness,
    )
    logger.info(
        "serve-pose perf: cycle=total route=/analyses/total/start stage=enqueue_background_task "
        "status=ok total_analysis_id=%s duration_ms=%.3f",
        payload.total_analysis_id,
        elapsed_ms(enqueue_started),
    )
    logger.info(
        "serve-pose perf: cycle=total route=/analyses/total/start stage=response_202 "
        "status=ok total_analysis_id=%s duration_ms=%.3f",
        payload.total_analysis_id,
        elapsed_ms(request_started),
    )
    return TotalAnalysisStartAccepted(total_analysis_id=payload.total_analysis_id)


def _schedule_sub_analysis(
    payload: SubAnalysisStartRequest,
    background_tasks: BackgroundTasks,
    *,
    route_path: str,
) -> SubAnalysisStartAccepted:
    request_started = time.perf_counter()
    logger.info(
        "Accepted serve-pose sub analysis: route=%s sub_analysis_id=%s s3_bucket=%s s3_key=%s",
        route_path,
        payload.sub_analysis_id,
        payload.s3_bucket,
        payload.s3_key,
    )

    enqueue_started = time.perf_counter()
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
    logger.info(
        "serve-pose perf: cycle=sub route=%s stage=enqueue_background_task status=ok "
        "sub_analysis_id=%s total_analysis_id=%s duration_ms=%.3f",
        route_path,
        payload.sub_analysis_id,
        payload.total_analysis_id,
        elapsed_ms(enqueue_started),
    )
    logger.info(
        "serve-pose perf: cycle=sub route=%s stage=response_202 status=ok "
        "sub_analysis_id=%s total_analysis_id=%s duration_ms=%.3f",
        route_path,
        payload.sub_analysis_id,
        payload.total_analysis_id,
        elapsed_ms(request_started),
    )
    return SubAnalysisStartAccepted(sub_analysis_id=payload.sub_analysis_id)
