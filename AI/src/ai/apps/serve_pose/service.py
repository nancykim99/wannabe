"""Business logic for serve pose analysis."""

from __future__ import annotations

from ai.apps.serve_pose.schemas import ServePoseResult
from ai.core.callback import send_callback_async
from ai.core.logging import get_logger

logger = get_logger(__name__)


async def run_analysis(task_id: str, video_path: str, callback_url: str, fps: float) -> None:
    """Execute pose extraction and send result via callback.

    This function is meant to be called from ``BackgroundTasks`` so it runs
    after the 202 response has already been returned to Spring Boot.
    """
    logger.info("Starting pose analysis: task_id=%s video=%s fps=%.1f", task_id, video_path, fps)

    try:
        # ── TODO: 실제 pose extraction pipeline 호출 ─────────────────────────
        # result = run_serve_pose_pipeline(video_path=video_path, fps=fps)
        output_path = f"outputs/{task_id}/result.json"  # placeholder
        logger.info("Pose analysis completed: task_id=%s output=%s", task_id, output_path)

        result = ServePoseResult(
            task_id=task_id,
            status="completed",
            output_path=output_path,
        )

    except Exception as exc:
        logger.exception("Pose analysis failed: task_id=%s", task_id)
        result = ServePoseResult(
            task_id=task_id,
            status="failed",
            error=str(exc),
        )

    # ── Spring Boot 콜백 ─────────────────────────────────────────────────────
    await send_callback_async(callback_url, result.model_dump())
