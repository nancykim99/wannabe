"""CLI worker for score tracking.

Usage::

    python -m ai.workers.score_tracking_worker \\
        --video path/to/match.mp4 \\
        --callback-url http://spring-boot:8080/api/callback/score
"""

from __future__ import annotations

import argparse
import sys
import uuid

from ai.apps.score_tracking.schemas import ScoreTrackingResult
from ai.core.callback import send_callback
from ai.core.logging import get_logger

logger = get_logger(__name__)


def main(args: list[str] | None = None) -> None:
    """Entrypoint for the score-tracking worker."""
    parser = argparse.ArgumentParser(description="Score Tracking Worker")
    parser.add_argument("--video", required=True, help="Path to input video")
    parser.add_argument("--callback-url", required=True, help="Spring Boot callback URL")
    parser.add_argument("--fps", type=float, default=30.0, help="Target FPS")
    parsed = parser.parse_args(args)

    task_id = uuid.uuid4().hex
    logger.info("Worker started: task_id=%s video=%s", task_id, parsed.video)

    try:
        # ── TODO: 실제 score tracking pipeline 호출 ──────────────────────────
        output_path = f"outputs/{task_id}/scores.json"  # placeholder
        logger.info("Worker completed: task_id=%s output=%s", task_id, output_path)

        result = ScoreTrackingResult(
            task_id=task_id,
            status="completed",
            output_path=output_path,
        )
    except Exception as exc:
        logger.exception("Worker failed: task_id=%s", task_id)
        result = ScoreTrackingResult(
            task_id=task_id,
            status="failed",
            error=str(exc),
        )

    success = send_callback(parsed.callback_url, result.model_dump())
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
