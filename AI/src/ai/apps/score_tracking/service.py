"""Business logic for score tracking (placeholder)."""

from __future__ import annotations

from ai.apps.score_tracking.schemas import ScoreTrackingResult
from ai.core.callback import send_callback_async
from ai.core.logging import get_logger

logger = get_logger(__name__)


async def run_analysis(task_id: str, video_path: str, callback_url: str, fps: float) -> None:
    """Execute score tracking and send result via callback.

    This function is meant to be called from ``BackgroundTasks``.
    """
    logger.info("Starting score tracking: task_id=%s video=%s fps=%.1f", task_id, video_path, fps)

    try:
        # ── TODO: 실제 score tracking pipeline 호출 ──────────────────────────
        output_path = f"outputs/{task_id}/scores.json"  # placeholder
        logger.info("Score tracking completed: task_id=%s output=%s", task_id, output_path)

        result = ScoreTrackingResult(
            task_id=task_id,
            status="completed",
            output_path=output_path,
        )

    except Exception as exc:
        logger.exception("Score tracking failed: task_id=%s", task_id)
        result = ScoreTrackingResult(
            task_id=task_id,
            status="failed",
            error=str(exc),
        )

    await send_callback_async(callback_url, result.model_dump())
