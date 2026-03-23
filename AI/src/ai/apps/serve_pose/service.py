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
from ai.apps.serve_pose.schemas import (
    BestWorst,
    SubAnalysisCompletePayload,
    WannabeHandedness,
)
from ai.core.callback import send_callback_async
from ai.core.logging import get_logger

logger = get_logger(__name__)

_COMPLETE_CALLBACK_PATH_TEMPLATE = "/api/v1/analyses/sub/{sub_analysis_id}/complete"


def _save_json(path: Path, payload: object) -> None:
    """분석 워크스페이스에 JSON 산출물을 저장한다."""
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("JSON artifact saved: path=%s", path)


def _analyze_video(
    user_video_path: Path,
    *,
    analysis_id: UUID,
    video_url: str,
    reference_video_path: Path,
    handedness: str = "right",
    emit_slow_debug_artifacts: bool = False,
) -> dict[str, object]:
    """serve-pose 전체 파이프라인을 실행하고 callback 결과 JSON을 반환한다."""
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
    reference_slow_metadata = slow_video(reference_video_path, reference_slow_path)
    user_slow_metadata = slow_video(user_video_path, user_slow_path)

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
        handed=handedness,
    )
    user_phase_markers, user_timestamps = detect_phase_markers(
        user_pose_frames,
        fps=user_metadata.fps,
        handed=handedness,
    )
    reference_phases = serialize_phase_markers(reference_phase_markers, reference_timestamps)
    user_phases = serialize_phase_markers(user_phase_markers, user_timestamps)
    save_phase_json(reference_phases, workspace / "ref_phases.json")
    save_phase_json(user_phases, workspace / "user_phases.json")
    reference_phases_on_original_timeline = _convert_phase_timestamps_to_original_time(
        reference_phases,
        original_fps=reference_metadata.fps,
        slow_factor=reference_slow_metadata.slow_factor,
    )
    user_phases_on_original_timeline = _convert_phase_timestamps_to_original_time(
        user_phases,
        original_fps=user_metadata.fps,
        slow_factor=user_slow_metadata.slow_factor,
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

    dense_pose_reference_frames = extract_dense_pose(alignment.reference_aligned_path)
    dense_pose_user_frames = extract_dense_pose(alignment.user_aligned_path)
    result = build_analysis_result(
        video_url=video_url,
        similarity_report=similarity_report,
        phase_info=alignment.phase_info,
        dense_pose_reference_frames=dense_pose_reference_frames,
        dense_pose_user_frames=dense_pose_user_frames,
        aligned_timeline_video_path=alignment.reference_aligned_path,
    )
    _save_json(workspace / "analysis_report.json", result.model_dump())
    return result.model_dump()


def _convert_phase_timestamps_to_original_time(
    phases: dict[str, dict[str, float | str]],
    *,
    original_fps: float,
    slow_factor: float,
) -> dict[str, dict[str, float | str]]:
    """slow-video phase 타임스탬프를 원본 영상 시간축으로 되돌린다."""
    if slow_factor <= 0:
        raise ValueError(f"slow_factor must be positive: {slow_factor}")

    converted: dict[str, dict[str, float | str]] = {}
    for phase_name, payload in phases.items():
        original_ms = float(payload["timestamp_ms"]) / slow_factor
        converted[phase_name] = {
            "timestamp": ms_to_ts(original_ms, original_fps),
            "timestamp_ms": original_ms,
        }
    return converted


def _to_pipeline_handedness(wannabe_handedness: WannabeHandedness) -> str:
    if wannabe_handedness == WannabeHandedness.LEFT:
        return "left"
    return "right"


def _build_complete_callback_url(callback_base_url: str, sub_analysis_id: UUID) -> str:
    """완료 콜백 URL을 고정 경로 규칙으로 조합한다."""
    callback_path = _COMPLETE_CALLBACK_PATH_TEMPLATE.format(sub_analysis_id=sub_analysis_id)
    return f"{callback_base_url.rstrip('/')}{callback_path}"


def _is_complete_callback_response_valid(response: httpx.Response) -> bool:
    """완료 콜백 응답이 명세와 일치하는지 검증한다."""
    try:
        payload = response.json()
    except httpx.ResponseNotRead:
        # Streaming body가 읽히지 않은 상태에서는 스키마 검증을 진행할 수 없다.
        logger.warning("complete callback response body is unread (streaming response)")
        return False
    except ValueError:
        # json.JSONDecodeError는 ValueError 하위 타입이다.
        logger.warning("complete callback response body is not valid JSON")
        return False

    if not isinstance(payload, dict):
        logger.warning(
            "complete callback response payload must be an object: got=%s",
            type(payload).__name__,
        )
        return False

    data = payload.get("data")
    is_valid = (
        payload.get("status") == "OK"
        and payload.get("code") == 200
        and isinstance(data, str)
        and bool(data.strip())
    )
    if not is_valid:
        logger.warning(
            "complete callback response schema mismatch: status=%r code=%r data_type=%s",
            payload.get("status"),
            payload.get("code"),
            type(data).__name__,
        )
    return is_valid


async def run_analysis(
    sub_analysis_id: UUID,
    total_analysis_id: UUID,
    s3_bucket: str,
    s3_key: str,
    best_worst: BestWorst,
    wannabe_id: UUID,
    wannabe_name: str,
    wannabe_handedness: WannabeHandedness,
    callback_base_url: str,
) -> None:
    """서브 분석 단위로 serve-pose를 실행하고 callback payload를 전송한다."""
    logger.info(
        "serve-pose analysis started: sub_analysis_id=%s total_analysis_id=%s best_worst=%s "
        "wannabe_id=%s wannabe_name=%s",
        sub_analysis_id,
        total_analysis_id,
        best_worst.value,
        wannabe_id,
        wannabe_name,
    )

    workspace = ensure_analysis_workspace(sub_analysis_id)
    local_video_path = workspace / "input.mp4"
    source_video_s3_uri = f"s3://{s3_bucket}/{s3_key.lstrip('/')}"
    complete_callback_url = _build_complete_callback_url(callback_base_url, sub_analysis_id)

    try:
        if not local_video_path.exists():
            raise FileNotFoundError(f"Input clip not found: {local_video_path}")

        reference_video_path = get_reference_video_path(wannabe_id)
        result_json = _analyze_video(
            local_video_path,
            analysis_id=sub_analysis_id,
            video_url=source_video_s3_uri,
            reference_video_path=reference_video_path,
            handedness=_to_pipeline_handedness(wannabe_handedness),
        )
        logger.info(
            "serve-pose analysis completed: sub_analysis_id=%s local_video=%s workspace=%s",
            sub_analysis_id,
            local_video_path,
            workspace,
        )
        payload = SubAnalysisCompletePayload.success(result_json)
    except Exception as exc:
        logger.exception(
            "serve-pose analysis failed: sub_analysis_id=%s workspace=%s",
            sub_analysis_id,
            workspace,
        )
        payload = SubAnalysisCompletePayload.failure(str(exc))

    callback_succeeded = await send_callback_async(
        complete_callback_url,
        payload.model_dump(),
        api_key_header_name="X-AI-Key",
        retry_on_client_errors=False,
        response_validator=_is_complete_callback_response_valid,
    )
    if not callback_succeeded:
        logger.error(
            "serve-pose complete callback failed: sub_analysis_id=%s url=%s",
            sub_analysis_id,
            complete_callback_url,
        )
