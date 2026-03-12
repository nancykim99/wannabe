from __future__ import annotations

import json
from pathlib import Path
from uuid import UUID

import httpx

from ai.apps.serve_pose.pipeline.align import SLOW_DEBUG_NAME_SUFFIX, align_videos
from ai.apps.serve_pose.pipeline.dtw import build_dtw_path
from ai.apps.serve_pose.pipeline.phase import (
    detect_phase_markers,
    ms_to_ts,
    save_phase_json,
    serialize_phase_markers,
)
from ai.apps.serve_pose.pipeline.pose_extract import (
    build_pose_debug_output_paths,
    extract_dense_pose,
    extract_pose_from_slow_video,
    render_pose_debug_video,
)
from ai.apps.serve_pose.pipeline.reference import (
    ensure_analysis_workspace,
    get_reference_video_path,
)
from ai.apps.serve_pose.pipeline.result_builder import build_analysis_result
from ai.apps.serve_pose.pipeline.score import run_scoring_analysis
from ai.apps.serve_pose.pipeline.video import read_video_metadata, slow_video
from ai.apps.serve_pose.schemas import AnalysisCallbackPayload
from ai.core.callback import send_callback_async
from ai.core.config import get_settings
from ai.core.logging import get_logger

logger = get_logger(__name__)

DEFAULT_HANDEDNESS = "right"


async def _download_video(video_url: str, output_path: Path) -> Path:
    """사용자 영상을 분석 작업 디렉터리로 다운로드한다."""
    settings = get_settings()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    logger.info("사용자 영상 다운로드 시작: url=%s output=%s", video_url, output_path)

    async with httpx.AsyncClient(timeout=settings.download_timeout) as client:
        response = await client.get(video_url, follow_redirects=True)
        response.raise_for_status()

    output_path.write_bytes(response.content)
    logger.info(
        "사용자 영상 다운로드 완료: output=%s size_kb=%d",
        output_path,
        output_path.stat().st_size // 1024,
    )
    return output_path


def _save_json(path: Path, payload: object) -> None:
    """분석 작업 디렉터리에 JSON 산출물을 저장한다."""
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("JSON 산출물 저장 완료: path=%s", path)


def _analyze_video(
    user_video_path: Path,
    *,
    analysis_id: UUID,
    video_url: str,
    reference_video_path: Path,
    emit_slow_debug_artifacts: bool = False,
) -> dict[str, object]:
    """전체 serve-pose 파이프라인을 실행하고 callback JSON을 반환한다."""
    workspace = ensure_analysis_workspace(analysis_id)
    reference_metadata = read_video_metadata(reference_video_path)
    user_metadata = read_video_metadata(user_video_path)
    if round(reference_metadata.fps, 3) != round(user_metadata.fps, 3):
        raise RuntimeError(
            "Reference/user FPS mismatch: "
            f"reference={reference_metadata.fps:.3f} user={user_metadata.fps:.3f}"
        )

    reference_slow_path = workspace / "reference_slow.mp4"
    user_slow_path = workspace / "user_slow.mp4"
    slow_video(reference_video_path, reference_slow_path)
    slow_video(user_video_path, user_slow_path)

    reference_pose_frames = extract_pose_from_slow_video(reference_slow_path)
    user_pose_frames = extract_pose_from_slow_video(user_slow_path)
    _save_json(workspace / "ref_pose.json", reference_pose_frames)
    _save_json(workspace / "user_pose.json", user_pose_frames)
    if emit_slow_debug_artifacts:
        pose_debug_output_paths = build_pose_debug_output_paths(workspace)
        render_pose_debug_video(
            reference_slow_path,
            reference_pose_frames,
            pose_debug_output_paths.reference_pose_debug_path,
            label="reference_slow_pose",
        )
        render_pose_debug_video(
            user_slow_path,
            user_pose_frames,
            pose_debug_output_paths.user_pose_debug_path,
            label="user_slow_pose",
        )

    reference_phase_markers, reference_timestamps = detect_phase_markers(
        reference_pose_frames,
        fps=reference_metadata.fps,
        handed=DEFAULT_HANDEDNESS,
    )
    user_phase_markers, user_timestamps = detect_phase_markers(
        user_pose_frames,
        fps=user_metadata.fps,
        handed=DEFAULT_HANDEDNESS,
    )
    reference_phases = serialize_phase_markers(reference_phase_markers, reference_timestamps)
    user_phases = serialize_phase_markers(user_phase_markers, user_timestamps)
    save_phase_json(reference_phases, workspace / "ref_phases.json")
    save_phase_json(user_phases, workspace / "user_phases.json")
    reference_phases_on_original_timeline = _convert_phase_timestamps_to_original_time(
        reference_phases,
        original_fps=reference_metadata.fps,
    )
    user_phases_on_original_timeline = _convert_phase_timestamps_to_original_time(
        user_phases,
        original_fps=user_metadata.fps,
    )

    alignment = align_videos(
        reference_phases_on_original_timeline,
        reference_video_path,
        user_phases_on_original_timeline,
        user_video_path,
        workspace,
        fps=user_metadata.fps,
    )
    if emit_slow_debug_artifacts:
        slow_metadata = read_video_metadata(user_slow_path)
        align_videos(
            reference_phases,
            reference_slow_path,
            user_phases,
            user_slow_path,
            workspace,
            fps=slow_metadata.fps,
            name_suffix=SLOW_DEBUG_NAME_SUFFIX,
        )
    dtw_path = build_dtw_path(reference_pose_frames, user_pose_frames)
    similarity_report = run_scoring_analysis(
        reference_pose_frames,
        user_pose_frames,
        dtw_path,
        phase_info=alignment.phase_info,
        fps=user_metadata.fps,
    )

    dense_pose_frames = extract_dense_pose(alignment.user_aligned_path)
    result = build_analysis_result(
        video_url=video_url,
        similarity_report=similarity_report,
        phase_info=alignment.phase_info,
        dense_pose_frames=dense_pose_frames,
        aligned_user_video_path=alignment.user_aligned_path,
    )
    _save_json(workspace / "analysis_report.json", result.model_dump())
    return result.model_dump()


def _convert_phase_timestamps_to_original_time(
    phases: dict[str, dict[str, float | str]],
    *,
    original_fps: float,
) -> dict[str, dict[str, float | str]]:
    """Convert slow-video phase timestamps back into the original video time base."""
    converted: dict[str, dict[str, float | str]] = {}
    for phase_name, payload in phases.items():
        original_ms = float(payload["timestamp_ms"]) / original_fps
        converted[phase_name] = {
            "timestamp": ms_to_ts(original_ms, original_fps),
            "timestamp_ms": original_ms,
        }
    return converted


async def run_analysis(
    analysis_id: UUID,
    video_url: str,
    callback_url: str,
    wannabe_id: UUID,
) -> None:
    """serve-pose 분석을 수행하고 callback 결과를 전송한다."""
    logger.info(
        "serve-pose 분석 시작: analysis_id=%s video_url=%s wannabe_id=%s",
        analysis_id,
        video_url,
        wannabe_id,
    )

    workspace = ensure_analysis_workspace(analysis_id)
    download_path = workspace / "input.mp4"

    try:
        local_video_path = await _download_video(video_url, download_path)
        reference_video_path = get_reference_video_path(wannabe_id)
        result_json = _analyze_video(
            local_video_path,
            analysis_id=analysis_id,
            video_url=video_url,
            reference_video_path=reference_video_path,
        )
        logger.info(
            "serve-pose 분석 완료: analysis_id=%s local_video=%s workspace=%s",
            analysis_id,
            local_video_path,
            workspace,
        )
        payload = AnalysisCallbackPayload.success(result_json)
    except Exception as exc:
        logger.exception(
            "serve-pose 분석 실패: analysis_id=%s workspace=%s",
            analysis_id,
            workspace,
        )
        payload = AnalysisCallbackPayload.failure(str(exc))

    await send_callback_async(callback_url, payload.model_dump(exclude_none=True))
