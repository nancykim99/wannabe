"""Score-tracking API router."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, status

from ai.apps.score_tracking.schemas import ScoreTrackingAccepted, ScoreTrackingRequest
from ai.apps.score_tracking.service import run_analysis
from ai.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/score-tracking", tags=["score_tracking"])


@router.post(
    "/analyze",
    response_model=ScoreTrackingAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
async def analyze(
    payload: ScoreTrackingRequest,
    background_tasks: BackgroundTasks,
) -> ScoreTrackingAccepted:
    """Accept a score tracking request and return immediately."""
    task_id = uuid.uuid4().hex
    logger.info("Accepted score tracking: task_id=%s video=%s", task_id, payload.video_path)

    background_tasks.add_task(
        run_analysis,
        task_id=task_id,
        video_path=payload.video_path,
        callback_url=payload.callback_url,
        fps=payload.fps,
    )

    return ScoreTrackingAccepted(task_id=task_id)
