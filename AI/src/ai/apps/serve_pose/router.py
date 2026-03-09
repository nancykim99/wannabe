"""Serve-pose API router."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, status

from ai.apps.serve_pose.schemas import ServePoseAccepted, ServePoseRequest
from ai.apps.serve_pose.service import run_analysis
from ai.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/serve-pose", tags=["serve_pose"])


@router.post(
    "/analyze",
    response_model=ServePoseAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
async def analyze(
    payload: ServePoseRequest,
    background_tasks: BackgroundTasks,
) -> ServePoseAccepted:
    """Accept a pose analysis request and return immediately.

    The actual analysis runs in the background; results are sent via callback.
    """
    task_id = uuid.uuid4().hex
    logger.info("Accepted pose analysis: task_id=%s video=%s", task_id, payload.video_path)

    background_tasks.add_task(
        run_analysis,
        task_id=task_id,
        video_path=payload.video_path,
        callback_url=payload.callback_url,
        fps=payload.fps,
    )

    return ServePoseAccepted(task_id=task_id)
