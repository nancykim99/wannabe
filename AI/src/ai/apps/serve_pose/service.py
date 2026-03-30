from __future__ import annotations

import contextlib
import json
import time
from pathlib import Path
from uuid import UUID

import httpx

try:
    import boto3
    from botocore.client import BaseClient
    from botocore.config import Config as BotoConfig
    from botocore.exceptions import BotoCoreError, ClientError
except ModuleNotFoundError:  # pragma: no cover - install-time dependency guard
    boto3 = None
    BaseClient = object
    BotoConfig = None
    BotoCoreError = Exception
    ClientError = Exception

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
from ai.apps.serve_pose.pipeline.video import (
    normalize_video_fps,
    read_video_metadata,
    slow_video,
)
from ai.apps.serve_pose.schemas import SubAnalysisCompletePayload, WannabeHandedness
from ai.core.callback import send_callback_async
from ai.core.config import get_settings
from ai.core.logging import get_logger
from ai.core.time_utils import elapsed_ms

logger = get_logger(__name__)

_COMPLETE_CALLBACK_PATH_TEMPLATE = "/api/v1/analyses/sub/{sub_analysis_id}/complete"
_NORMALIZED_USER_VIDEO_NAME = "input_user_normalized.mp4"
_DETECT_SERVE_RESULT_FILE_NAME = "detect_serve_result.json"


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
    emit_slow_debug_artifacts: bool = True,
) -> dict[str, object]:
    """serve-pose 전체 파이프라인을 실행하고 callback 결과 JSON을 반환한다."""
    workspace = ensure_analysis_workspace(analysis_id)
    reference_metadata = read_video_metadata(reference_video_path)
    user_metadata = read_video_metadata(user_video_path)
    effective_user_video_path = user_video_path
    effective_user_metadata = user_metadata
    if round(reference_metadata.fps, 3) != round(user_metadata.fps, 3):
        normalized_user_video_path = workspace / _NORMALIZED_USER_VIDEO_NAME
        effective_user_metadata = normalize_video_fps(
            user_video_path,
            normalized_user_video_path,
            target_fps=reference_metadata.fps,
        )
        effective_user_video_path = normalized_user_video_path
        logger.warning(
            "Reference/user FPS mismatch resolved by normalization: analysis_id=%s "
            "reference_fps=%.3f user_fps=%.3f normalized_fps=%.3f",
            analysis_id,
            reference_metadata.fps,
            user_metadata.fps,
            effective_user_metadata.fps,
        )

    reference_slow_path = workspace / "reference_slow.mp4"
    user_slow_path = workspace / "user_slow.mp4"
    reference_slow_metadata = slow_video(reference_video_path, reference_slow_path)
    user_slow_metadata = slow_video(effective_user_video_path, user_slow_path)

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
        fps=effective_user_metadata.fps,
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
        original_fps=effective_user_metadata.fps,
        slow_factor=user_slow_metadata.slow_factor,
    )

    alignment = align_videos(
        reference_phases_on_original_timeline,
        reference_video_path,
        user_phases_on_original_timeline,
        effective_user_video_path,
        workspace,
        fps=effective_user_metadata.fps,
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
        fps=effective_user_metadata.fps,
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
    """요청 handedness를 파이프라인 내부 표현으로 변환한다."""
    if wannabe_handedness == WannabeHandedness.LEFT:
        return "left"
    return "right"


def _build_complete_callback_url(callback_base_url: str, sub_analysis_id: UUID) -> str:
    """완료 콜백 URL을 고정 경로 규칙으로 조합한다."""
    callback_path = _COMPLETE_CALLBACK_PATH_TEMPLATE.format(sub_analysis_id=sub_analysis_id)
    return f"{callback_base_url.rstrip('/')}{callback_path}"


def _get_required_callback_base_url() -> str:
    """완료 콜백 base URL 환경변수를 읽고 필수값 여부를 검증한다."""
    callback_base_url = get_settings().serve_pose_callback_base_url
    if callback_base_url is None or not callback_base_url.strip():
        raise ValueError("SERVE_POSE_CALLBACK_BASE_URL is not configured")
    return callback_base_url


def _build_s3_client() -> BaseClient:
    """MinIO(S3 API) 요청용 S3 client를 생성한다."""
    if boto3 is None:
        raise RuntimeError("boto3 is not installed")

    settings = get_settings()
    endpoint_url = settings.s3_endpoint_url
    access_key_id = settings.s3_access_key_id
    secret_access_key = settings.s3_secret_access_key
    if endpoint_url is None or not endpoint_url.strip():
        raise ValueError("S3_ENDPOINT_URL is not configured")
    if access_key_id is None or not access_key_id.strip():
        raise ValueError("S3_ACCESS_KEY_ID is not configured")
    if secret_access_key is None or not secret_access_key.strip():
        raise ValueError("S3_SECRET_ACCESS_KEY is not configured")

    return boto3.client(
        "s3",
        endpoint_url=endpoint_url,
        aws_access_key_id=access_key_id,
        aws_secret_access_key=secret_access_key,
        region_name=settings.s3_region_name,
        config=BotoConfig(
            s3={"addressing_style": settings.s3_addressing_style},
        ),
    )


def _download_input_video_from_s3(
    s3_bucket: str,
    s3_key: str,
    destination_path: Path,
) -> None:
    """S3(bucket/key) 영상을 내려받아 input.mp4로 안전하게 교체한다."""
    bucket = s3_bucket.strip()
    key = s3_key.lstrip("/")
    if not bucket:
        raise ValueError("s3_bucket must not be empty")
    if not key:
        raise ValueError("s3_key must not be empty")

    temp_path = Path(f"{destination_path}.part")
    temp_path.parent.mkdir(parents=True, exist_ok=True)
    with contextlib.suppress(FileNotFoundError):
        temp_path.unlink()

    s3_client = _build_s3_client()
    try:
        s3_client.download_file(bucket, key, str(temp_path))
        temp_path.replace(destination_path)
    except (BotoCoreError, ClientError) as exc:
        with contextlib.suppress(FileNotFoundError):
            temp_path.unlink()
        raise RuntimeError(f"Failed to download s3://{bucket}/{key}") from exc

    logger.info(
        "Downloaded input clip from s3: bucket=%s key=%s destination=%s",
        bucket,
        key,
        destination_path,
    )


def _cleanup_input_video_files(
    input_video_path: Path,
    *,
    additional_paths: tuple[Path, ...] = (),
) -> None:
    """콜백 전송 완료 이후 input 영상과 .part 임시 파일을 정리한다."""
    cleanup_targets = (input_video_path, Path(f"{input_video_path}.part"), *additional_paths)
    for path in cleanup_targets:
        try:
            path.unlink()
        except FileNotFoundError:
            continue
        except OSError:
            logger.warning("Failed to cleanup input artifact: path=%s", path)
        else:
            logger.info("Cleaned up input artifact: path=%s", path)


def _load_total_clip_count(total_analysis_id: UUID) -> int | None:
    """total 분석 detect 결과에서 serve_count를 읽어 total_clip_count 값을 계산한다."""
    total_workspace = ensure_analysis_workspace(total_analysis_id)
    detect_result_path = total_workspace / _DETECT_SERVE_RESULT_FILE_NAME
    if not detect_result_path.exists():
        logger.warning(
            "detect_serve result file not found; total_clip_count is null: "
            "total_analysis_id=%s path=%s",
            total_analysis_id,
            detect_result_path,
        )
        return None

    try:
        raw_payload = json.loads(detect_result_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        logger.warning(
            "Failed to read detect_serve result; total_clip_count is null: "
            "total_analysis_id=%s path=%s",
            total_analysis_id,
            detect_result_path,
            exc_info=True,
        )
        return None

    if not isinstance(raw_payload, dict):
        logger.warning(
            "Invalid detect_serve result payload type; total_clip_count is null: "
            "total_analysis_id=%s path=%s payload_type=%s",
            total_analysis_id,
            detect_result_path,
            type(raw_payload).__name__,
        )
        return None

    serve_count = raw_payload.get("serve_count")
    is_valid_count = (
        isinstance(serve_count, int)
        and not isinstance(serve_count, bool)
        and serve_count >= 0
    )
    if not is_valid_count:
        logger.warning(
            "Invalid serve_count in detect_serve result; total_clip_count is null: "
            "total_analysis_id=%s path=%s serve_count=%r",
            total_analysis_id,
            detect_result_path,
            serve_count,
        )
        return None

    return serve_count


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

    message = payload.get("message")
    data = payload.get("data")
    is_valid = (
        payload.get("status") == "OK"
        and payload.get("code") == 200
        and isinstance(message, str)
        and data is None
    )
    if not is_valid:
        logger.warning(
            "complete callback response schema mismatch: status=%r code=%r data_type=%s",
            payload.get("status"),
            payload.get("code"),
            type(data).__name__,
        )
    return is_valid


def _execute_sub_analysis(
    *,
    sub_analysis_id: UUID,
    s3_bucket: str,
    normalized_s3_key: str,
    local_video_path: Path,
    source_video_s3_uri: str,
    wannabe_id: UUID,
    wannabe_handedness: WannabeHandedness,
) -> dict[str, object]:
    """입력 다운로드와 분석 파이프라인 실행을 담당한다."""
    _download_input_video_from_s3(
        s3_bucket=s3_bucket,
        s3_key=normalized_s3_key,
        destination_path=local_video_path,
    )
    reference_video_path = get_reference_video_path(wannabe_id)
    return _analyze_video(
        local_video_path,
        analysis_id=sub_analysis_id,
        video_url=source_video_s3_uri,
        reference_video_path=reference_video_path,
        handedness=_to_pipeline_handedness(wannabe_handedness),
    )


async def run_analysis(
    sub_analysis_id: UUID,
    total_analysis_id: UUID,
    s3_bucket: str,
    s3_key: str,
    wannabe_id: UUID,
    wannabe_name: str,
    wannabe_handedness: WannabeHandedness,
) -> None:
    """서브 분석 단위로 serve-pose를 실행하고 callback payload를 전송한다."""
    cycle_started = time.perf_counter()
    logger.info(
        "serve-pose analysis started: sub_analysis_id=%s total_analysis_id=%s "
        "wannabe_id=%s wannabe_name=%s",
        sub_analysis_id,
        total_analysis_id,
        wannabe_id,
        wannabe_name,
    )

    prepare_started = time.perf_counter()
    callback_base_url = _get_required_callback_base_url()
    complete_callback_url = _build_complete_callback_url(callback_base_url, sub_analysis_id)
    workspace = ensure_analysis_workspace(sub_analysis_id)
    local_video_path = workspace / "input.mp4"
    normalized_user_video_path = workspace / _NORMALIZED_USER_VIDEO_NAME
    normalized_s3_key = s3_key.lstrip("/")
    source_video_s3_uri = f"s3://{s3_bucket}/{normalized_s3_key}"
    logger.info(
        "serve-pose perf: cycle=sub stage=prepare_runtime status=ok "
        "sub_analysis_id=%s total_analysis_id=%s duration_ms=%.3f",
        sub_analysis_id,
        total_analysis_id,
        elapsed_ms(prepare_started),
    )
    total_clip_count = _load_total_clip_count(total_analysis_id)

    analysis_status = "SUCCEEDED"
    execute_started = time.perf_counter()
    try:
        result_json = _execute_sub_analysis(
            sub_analysis_id=sub_analysis_id,
            s3_bucket=s3_bucket,
            normalized_s3_key=normalized_s3_key,
            local_video_path=local_video_path,
            source_video_s3_uri=source_video_s3_uri,
            wannabe_id=wannabe_id,
            wannabe_handedness=wannabe_handedness,
        )
        logger.info(
            "serve-pose analysis completed: sub_analysis_id=%s local_video=%s workspace=%s",
            sub_analysis_id,
            local_video_path,
            workspace,
        )
        payload = SubAnalysisCompletePayload.success(
            result_json,
            total_clip_count=total_clip_count,
        )
    except Exception as exc:
        analysis_status = "FAILED"
        logger.exception(
            "serve-pose analysis failed: sub_analysis_id=%s workspace=%s",
            sub_analysis_id,
            workspace,
        )
        payload = SubAnalysisCompletePayload.failure(
            str(exc),
            total_clip_count=total_clip_count,
        )

    logger.info(
        "serve-pose perf: cycle=sub stage=execute_sub_analysis status=%s "
        "sub_analysis_id=%s total_analysis_id=%s duration_ms=%.3f",
        "ok" if analysis_status == "SUCCEEDED" else "error",
        sub_analysis_id,
        total_analysis_id,
        elapsed_ms(execute_started),
    )
    callback_status = "SKIPPED"
    callback_started = time.perf_counter()
    try:
        callback_succeeded = await send_callback_async(
            complete_callback_url,
            payload.model_dump(by_alias=True),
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
        callback_status = "OK" if callback_succeeded else "FAILED"
    except Exception:
        callback_status = "ERROR"
        raise
    finally:
        logger.info(
            "serve-pose perf: cycle=sub stage=notify_complete_callback status=%s "
            "sub_analysis_id=%s total_analysis_id=%s duration_ms=%.3f",
            callback_status.lower(),
            sub_analysis_id,
            total_analysis_id,
            elapsed_ms(callback_started),
        )
        cleanup_started = time.perf_counter()
        _cleanup_input_video_files(
            local_video_path,
            additional_paths=(normalized_user_video_path,),
        )
        logger.info(
            "serve-pose perf: cycle=sub stage=cleanup_temp_artifacts status=ok "
            "sub_analysis_id=%s total_analysis_id=%s duration_ms=%.3f",
            sub_analysis_id,
            total_analysis_id,
            elapsed_ms(cleanup_started),
        )
        cycle_status = (
            "SUCCEEDED"
            if analysis_status == "SUCCEEDED" and callback_status == "OK"
            else "FAILED"
        )
        logger.info(
            "serve-pose perf: cycle=sub stage=run_analysis_e2e status=%s "
            "sub_analysis_id=%s total_analysis_id=%s callback_status=%s duration_ms=%.3f",
            cycle_status,
            sub_analysis_id,
            total_analysis_id,
            callback_status,
            elapsed_ms(cycle_started),
        )
