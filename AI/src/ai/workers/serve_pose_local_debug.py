"""CLI entrypoint for local serve-pose debugging without callbacks."""

from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path
from uuid import UUID

from ai.apps.serve_pose.pipeline.align import (
    SLOW_DEBUG_NAME_SUFFIX,
    build_alignment_output_paths,
)
from ai.apps.serve_pose.pipeline.pose_extract import build_pose_debug_output_paths
from ai.apps.serve_pose.pipeline.reference import ensure_analysis_workspace
from ai.apps.serve_pose.service import _analyze_video
from ai.core.logging import get_logger

logger = get_logger(__name__)


def _resolve_input_file(path_value: str, *, label: str) -> Path:
    """Resolve a local input file and fail fast when it is missing."""
    path = Path(path_value).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"{label} not found: {path}")
    return path.resolve()


def main(args: list[str] | None = None) -> int:
    """Run serve-pose analysis directly against local video files."""
    parser = argparse.ArgumentParser(description="Serve Pose Local Debug")
    parser.add_argument("--user-video", required=True, help="Path to the local user serve video")
    parser.add_argument(
        "--reference-video",
        required=True,
        help="Path to the local reference video",
    )
    parser.add_argument(
        "--analysis-id",
        type=UUID,
        help="Analysis UUID to reuse an existing workspace",
    )
    parsed = parser.parse_args(args)

    analysis_id = parsed.analysis_id or uuid.uuid4()

    try:
        user_video_path = _resolve_input_file(parsed.user_video, label="User video")
        reference_video_path = _resolve_input_file(
            parsed.reference_video,
            label="Reference video",
        )
        workspace = ensure_analysis_workspace(analysis_id)
        _analyze_video(
            user_video_path,
            analysis_id=analysis_id,
            video_url=user_video_path.as_uri(),
            reference_video_path=reference_video_path,
            emit_slow_debug_artifacts=True,
        )
        report_path = (workspace / "analysis_report.json").resolve()
        slow_debug_output_paths = build_alignment_output_paths(
            workspace,
            name_suffix=SLOW_DEBUG_NAME_SUFFIX,
        )
        pose_debug_output_paths = build_pose_debug_output_paths(workspace)
    except Exception as exc:
        logger.exception("Local serve-pose debug run failed: analysis_id=%s", analysis_id)
        print(str(exc), file=sys.stderr)
        return 1

    print(f"analysis_id={analysis_id}")
    print(f"workspace={workspace.resolve()}")
    print(f"analysis_report={report_path}")
    print(f"user_aligned_slow_debug={slow_debug_output_paths.user_aligned_path.resolve()}")
    print(
        f"reference_aligned_slow_debug={slow_debug_output_paths.reference_aligned_path.resolve()}"
    )
    print(f"aligned_timestamps_slow_debug={slow_debug_output_paths.phase_info_path.resolve()}")
    print(f"user_pose_slow_debug={pose_debug_output_paths.user_pose_debug_path.resolve()}")
    print(
        f"reference_pose_slow_debug={pose_debug_output_paths.reference_pose_debug_path.resolve()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
