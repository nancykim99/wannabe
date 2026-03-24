from __future__ import annotations

import argparse
import asyncio
import importlib.util
import sys
from collections.abc import Callable
from pathlib import Path
from threading import Lock
from typing import Protocol
from uuid import UUID

from ai.apps.serve_pose.clip_provider import ClipProvider, PlaceholderClipProvider
from ai.apps.serve_pose.pipeline.reference import ensure_analysis_workspace
from ai.apps.serve_pose.schemas import (
    ClipUploadForm,
    DetectedServeClip,
    TotalAnalysisStartRequest,
    WannabeHandedness,
)
from ai.apps.serve_pose.service import _download_input_video_from_s3
from ai.apps.serve_pose.upload_client import (
    CompletedPart,
    MultipartStartResult,
    ServePoseUploadClient,
)
from ai.core.config import get_settings
from ai.core.logging import get_logger

logger = get_logger(__name__)

# total 분석 원본 영상을 워크스페이스에 저장할 고정 파일명.
_TOTAL_INPUT_VIDEO_NAME = "input_total.mp4"
_DETECT_SERVE_MODULE_NAME = "ai.apps.serve_pose._detect_serve_runtime"
_DETECT_SERVE_JSON_OUTPUT_NAME = "detect_serve_result.json"
_DETECT_SERVE_CLIPS_DIR_NAME = "serve_clips"
_DETECT_SERVE_WINDOW_SIZE = 30
_DETECT_SERVE_THRESHOLD = 0.98
_DETECT_SERVE_COOLDOWN_FRAMES = 60
_DETECT_SERVE_INPUT_SCALE = "auto"
_AI_ROOT_DIR = Path(__file__).resolve().parents[4]
_DETECT_SERVE_MODULE_PATH = (
    _AI_ROOT_DIR / "temp_pdh" / "tennis-serve-extractor" / "detect_serve.py"
)
_DETECT_SERVE_YOLO_MODEL_PATH = _AI_ROOT_DIR / "weights" / "yolo11n.onnx"
_DETECT_SERVE_MOVENET_MODEL_PATH = (
    _AI_ROOT_DIR / "temp_pdh" / "tennis-serve-extractor" / "movenet.tflite"
)
_DETECT_SERVE_RNN_MODEL_PATH = (
    _AI_ROOT_DIR / "temp_pdh" / "tennis-serve-extractor" / "tennis_rnn.h5"
)

_detect_serve_module: object | None = None
_detect_serve_module_lock = Lock()


class _UploadClientProtocol(Protocol):
    async def get_download_url(self, video_id: UUID) -> object:
        """다운로드 URL 메타데이터를 조회한다.

        목적:
            total 분석 영상의 접근 정보를 조회하는 클라이언트 인터페이스를 정의한다.

        Args:
            video_id: 조회 대상 영상 ID.

        Returns:
            object: 구현체가 정의한 다운로드 URL 응답 객체.

        Raises:
            구현체에 따름.
        """
        ...

    async def start_multipart(
        self,
        form: ClipUploadForm,
        *,
        total_analysis_id: UUID,
    ) -> MultipartStartResult:
        """multipart 업로드 세션을 시작한다.

        목적:
            clip 업로드를 위한 presigned part 정보 조회 인터페이스를 정의한다.

        Args:
            form: 업로드 대상 clip 메타데이터.
            total_analysis_id: clip이 속한 total 분석 ID.

        Returns:
            MultipartStartResult: 업로드 세션 및 part 목록 정보.

        Raises:
            구현체에 따름.
        """
        ...

    async def put_part(self, upload_url: str, part_bytes: bytes) -> str:
        """단일 part 업로드를 수행한다.

        목적:
            presigned URL에 part 데이터를 업로드하는 인터페이스를 정의한다.

        Args:
            upload_url: part 업로드 URL.
            part_bytes: 업로드할 바이너리 데이터.

        Returns:
            str: complete 단계에 사용할 ETag 문자열.

        Raises:
            구현체에 따름.
        """
        ...

    async def complete_multipart(
        self,
        *,
        upload_id: str,
        object_key: str,
        bucket: str,
        parts: list[CompletedPart],
    ) -> object:
        """multipart 업로드 완료를 확정한다.

        목적:
            part 업로드 결과를 취합해 최종 객체 조립을 완료하는 인터페이스를 정의한다.

        Args:
            upload_id: multipart 세션 ID.
            object_key: 최종 객체 키.
            bucket: 대상 버킷명.
            parts: 업로드 완료된 part 목록.

        Returns:
            object: 구현체가 정의한 완료 응답 객체.

        Raises:
            구현체에 따름.
        """
        ...

    async def abort_multipart(
        self,
        *,
        upload_id: str,
        object_key: str,
        bucket: str,
    ) -> None:
        """multipart 세션을 중단한다.

        목적:
            업로드 실패 시 세션을 정리하는 인터페이스를 정의한다.

        Args:
            upload_id: 중단할 multipart 세션 ID.
            object_key: 대상 객체 키.
            bucket: 대상 버킷명.

        Returns:
            None: 중단 요청만 수행한다.

        Raises:
            구현체에 따름.
        """
        ...

    async def notify_upload_complete(self, *, s3_key: str) -> None:
        """업로드 완료 이벤트를 통지한다.

        목적:
            후속 처리 트리거를 위해 업로드 완료 통지 인터페이스를 정의한다.

        Args:
            s3_key: 완료된 객체의 S3 키.

        Returns:
            None: 통지 요청만 수행한다.

        Raises:
            구현체에 따름.
        """
        ...


PartPayloadLoader = Callable[[ClipUploadForm, MultipartStartResult], list[bytes]]


def _build_clip_provider() -> ClipProvider:
    """클립 업로드 폼 생성기를 구성한다.

    목적:
        total 분석 요청에서 sub clip 폼을 만들 수 있는 provider 인스턴스를 반환한다.

    Args:
        없음.

    Returns:
        ClipProvider: 현재 설정된 clip provider 구현체.

    Raises:
        없음.
    """
    # TODO: Replace PlaceholderClipProvider with the real clipping service adapter.
    return PlaceholderClipProvider()


def _is_form_only_mode() -> bool:
    """폼 생성 전용 모드 여부를 조회한다.

    목적:
        실제 multipart 업로드를 건너뛸지 결정하기 위한 설정 플래그를 읽는다.

    Args:
        없음.

    Returns:
        bool: form-only 모드가 활성화되어 있으면 ``True``를 반환한다.

    Raises:
        없음.
    """
    return bool(get_settings().serve_pose_form_only_mode)


def _build_upload_client() -> ServePoseUploadClient:
    """설정값을 사용해 업로드 클라이언트를 생성한다.

    목적:
        BE 기본 URL 검증 후 multipart API 호출에 사용할 클라이언트를 준비한다.

    Args:
        없음.

    Returns:
        ServePoseUploadClient: 설정이 반영된 업로드 클라이언트 인스턴스.

    Raises:
        ValueError: ``SERVE_POSE_BE_BASE_URL`` 설정이 비어 있으면 발생한다.
    """
    settings = get_settings()
    be_base_url = settings.serve_pose_be_base_url
    if be_base_url is None or not be_base_url.strip():
        raise ValueError("SERVE_POSE_BE_BASE_URL is not configured")
    return ServePoseUploadClient(base_url=be_base_url)


def _build_total_input_video_path(total_analysis_id: UUID) -> Path:
    """total 분석 입력 원본 영상의 고정 로컬 경로를 계산한다.

    목적:
        전체 영상 다운로드 경로를 total_analysis_id 단위 워크스페이스 하위로 고정해
        후속 clip 추출/정리 단계에서 일관된 위치를 사용한다.

    Args:
        total_analysis_id: total 분석 ID.

    Returns:
        Path: 워크스페이스 기준 원본 입력 영상 경로.

    Raises:
        없음.
    """
    workspace = ensure_analysis_workspace(total_analysis_id)
    return workspace / _TOTAL_INPUT_VIDEO_NAME


def _load_detect_serve_module() -> object:
    """temp_pdh의 detect_serve 모듈을 로드하고 캐시해서 재사용한다.

    목적:
        detect_serve 스크립트를 동적으로 로드하되, 반복 호출 시에는 캐시된 모듈을
        재사용해 불필요한 재로딩을 방지한다.

    Args:
        없음.

    Returns:
        object: 로드된 detect_serve 모듈 객체.

    Raises:
        FileNotFoundError: detect_serve.py 파일이 존재하지 않으면 발생한다.
        RuntimeError: import spec 생성/로딩에 실패하면 발생한다.
    """
    global _detect_serve_module

    # 이미 로드된 경우 즉시 재사용한다.
    if _detect_serve_module is not None:
        return _detect_serve_module

    # 동시 로드 경쟁을 피하기 위해 잠금을 사용한다.
    with _detect_serve_module_lock:
        if _detect_serve_module is not None:
            return _detect_serve_module

        if not _DETECT_SERVE_MODULE_PATH.exists():
            raise FileNotFoundError(f"detect_serve module not found: {_DETECT_SERVE_MODULE_PATH}")

        spec = importlib.util.spec_from_file_location(
            _DETECT_SERVE_MODULE_NAME,
            _DETECT_SERVE_MODULE_PATH,
        )
        if spec is None or spec.loader is None:
            raise RuntimeError(
                f"Failed to load detect_serve module spec: path={_DETECT_SERVE_MODULE_PATH}"
            )

        module = importlib.util.module_from_spec(spec)
        # 재호출 시 재사용 가능하도록 sys.modules에 등록한다.
        sys.modules[_DETECT_SERVE_MODULE_NAME] = module
        spec.loader.exec_module(module)
        _detect_serve_module = module
        return module


def _build_detect_serve_args(
    *,
    input_video_path: Path,
    workspace: Path,
    left_handed: bool,
) -> argparse.Namespace:
    """Build argparse.Namespace consumed by detect_serve.run_detection()."""
    return argparse.Namespace(
        video=str(input_video_path),
        yolo=str(_DETECT_SERVE_YOLO_MODEL_PATH),
        movenet=str(_DETECT_SERVE_MOVENET_MODEL_PATH),
        rnn=str(_DETECT_SERVE_RNN_MODEL_PATH),
        json_out=str(workspace / _DETECT_SERVE_JSON_OUTPUT_NAME),
        serve_clips_dir=str(workspace / _DETECT_SERVE_CLIPS_DIR_NAME),
        debug_video_out="",
        debug_crop_video_out="",
        window_size=_DETECT_SERVE_WINDOW_SIZE,
        threshold=_DETECT_SERVE_THRESHOLD,
        cooldown_frames=_DETECT_SERVE_COOLDOWN_FRAMES,
        left_handed=left_handed,
        input_scale=_DETECT_SERVE_INPUT_SCALE,
    )


def _run_detect_serve(args: argparse.Namespace) -> dict[str, object]:
    """Execute detect_serve.run_detection and validate the result envelope type."""
    module = _load_detect_serve_module()
    run_detection = getattr(module, "run_detection", None)
    if not callable(run_detection):
        raise RuntimeError("detect_serve module does not expose callable run_detection(args)")

    result = run_detection(args)
    if not isinstance(result, dict):
        raise RuntimeError("detect_serve run_detection must return a dict")
    return result


def _collect_valid_detected_clips(
    detect_result: dict[str, object],
) -> tuple[list[DetectedServeClip], int]:
    """Extract valid serve clips where clip_path exists and skipped_reason is empty."""
    raw_serve_clips = detect_result.get("serve_clips")
    if not isinstance(raw_serve_clips, list):
        raise RuntimeError("detect_serve result must include 'serve_clips' as a list")

    valid_detected_clips: list[DetectedServeClip] = []
    for index, raw_clip in enumerate(raw_serve_clips):
        if not isinstance(raw_clip, dict):
            raise RuntimeError(f"detect_serve serve_clips[{index}] must be a JSON object")

        raw_clip_path = raw_clip.get("clip_path")
        clip_path = str(raw_clip_path).strip() if raw_clip_path is not None else ""
        raw_skipped_reason = raw_clip.get("skipped_reason")
        skipped_reason = str(raw_skipped_reason).strip() if raw_skipped_reason is not None else ""

        if clip_path and not skipped_reason:
            valid_detected_clips.append(
                DetectedServeClip(
                    file_name=Path(clip_path).name,
                    local_clip_path=clip_path,
                )
            )

    return valid_detected_clips, len(raw_serve_clips)


def _load_placeholder_part_payloads(
    clip_form: ClipUploadForm,
    start_result: MultipartStartResult,
) -> list[bytes]:
    """placeholder 환경에서 part payload 로더의 미구현 상태를 명시한다.

    목적:
        실제 clip chunking 연동 전에는 업로드 payload 생성이 불가능함을 명확히 실패시킨다.

    Args:
        clip_form: 업로드 대상 clip 메타데이터.
        start_result: multipart 시작 응답 정보.

    Returns:
        list[bytes]: 생성된 part payload 목록.

    Raises:
        NotImplementedError: 실제 clip chunking 구현이 연결되지 않은 상태에서 항상 발생한다.
    """
    del clip_form
    del start_result
    # TODO: Integrate real clip-to-multipart chunking once clipping service is connected.
    raise NotImplementedError("Multipart payload loader is not wired to the real clip service yet")


async def _upload_single_clip_with_abort(
    payload: TotalAnalysisStartRequest,
    clip_form: ClipUploadForm,
    *,
    upload_client: _UploadClientProtocol,
    part_payload_loader: PartPayloadLoader,
) -> None:
    """단일 clip multipart 업로드를 수행하고 실패 시 abort를 보장한다.

    목적:
        start/put/complete/notify 전체 단계를 하나의 트랜잭션처럼 실행하고 예외 시 정리한다.

    Args:
        payload: total 분석 시작 요청 데이터.
        clip_form: 업로드할 sub clip 메타데이터.
        upload_client: 업로드 API 호출 추상화 객체.
        part_payload_loader: part payload 목록을 생성하는 함수.

    Returns:
        None: 업로드 작업만 수행한다.

    Raises:
        ValueError: 생성된 payload 수가 presigned part 수와 다르면 발생한다.
        Exception: 업로드 과정의 예외를 상위로 다시 전파한다.
    """
    start_result = await upload_client.start_multipart(
        clip_form,
        total_analysis_id=payload.total_analysis_id,
    )
    try:
        part_payloads = part_payload_loader(clip_form, start_result)
        if len(part_payloads) != len(start_result.parts):
            raise ValueError(
                "part payload count does not match presigned part count: "
                f"payloads={len(part_payloads)} presigned={len(start_result.parts)}"
            )

        completed_parts: list[CompletedPart] = []
        for multipart_part, part_payload in zip(start_result.parts, part_payloads, strict=True):
            e_tag = await upload_client.put_part(multipart_part.upload_url, part_payload)
            completed_parts.append(
                CompletedPart(
                    part_number=multipart_part.part_number,
                    e_tag=e_tag,
                )
            )

        await upload_client.complete_multipart(
            upload_id=start_result.upload_id,
            object_key=start_result.s3_key,
            bucket=start_result.bucket,
            parts=completed_parts,
        )
        await upload_client.notify_upload_complete(s3_key=start_result.s3_key)
    except Exception:
        try:
            await upload_client.abort_multipart(
                upload_id=start_result.upload_id,
                object_key=start_result.s3_key,
                bucket=start_result.bucket,
            )
        except Exception:
            logger.exception(
                "Failed to abort multipart upload after clip upload failure: "
                "total_analysis_id=%s upload_id=%s bucket=%s object_key=%s",
                payload.total_analysis_id,
                start_result.upload_id,
                start_result.bucket,
                start_result.s3_key,
            )
        raise


async def _orchestrate_clip_uploads(
    payload: TotalAnalysisStartRequest,
    clip_forms: list[ClipUploadForm],
    *,
    upload_client: _UploadClientProtocol,
    part_payload_loader: PartPayloadLoader = _load_placeholder_part_payloads,
) -> None:
    """모든 clip에 대해 순차 multipart 업로드를 조율한다.

    목적:
        total 분석 요청에 대응하는 clip 업로드를 일관된 순서로 수행한다.

    Args:
        payload: total 분석 시작 요청 데이터.
        clip_forms: 업로드 대상 clip 폼 목록.
        upload_client: 업로드 API 호출 추상화 객체.
        part_payload_loader: clip별 part payload 목록 생성 함수.

    Returns:
        None: 업로드 오케스트레이션만 수행한다.

    Raises:
        Exception: 내부 업로드 단계에서 발생한 예외를 상위로 전파한다.
    """
    download_result = await upload_client.get_download_url(payload.total_analysis_id)
    logger.info(
        "Received total-video download URL metadata for upload orchestration: "
        "total_analysis_id=%s metadata_type=%s",
        payload.total_analysis_id,
        type(download_result).__name__,
    )

    for clip_form in clip_forms:
        await _upload_single_clip_with_abort(
            payload,
            clip_form,
            upload_client=upload_client,
            part_payload_loader=part_payload_loader,
        )


async def run_total_analysis(
    total_analysis_id: UUID,
    s3_bucket: str,
    s3_key: str,
    player_info: dict[str, object],
    wannabe_id: UUID,
    wannabe_name: str,
    wannabe_handedness: WannabeHandedness,
) -> None:
    """total-start 요청을 처리하고 clip 업로드를 실행한다.

    목적:
        total 분석 요청을 내부 스키마로 정규화한 뒤,
        clip 폼 생성 및 업로드 오케스트레이션을 수행한다.

    Args:
        total_analysis_id: total 분석 ID.
        s3_bucket: total 영상이 저장된 S3 버킷.
        s3_key: total 영상의 S3 객체 키.
        player_info: 플레이어 감지 정보(JSON object).
        wannabe_id: 비교 대상 프로(워너비) ID.
        wannabe_name: 비교 대상 프로(워너비) 이름.
        wannabe_handedness: 비교 대상 프로(워너비) 주손 정보.

    Returns:
        None: 작업 수행 후 값을 반환하지 않는다.

    Raises:
        ValueError: 설정값 또는 업로드 입력 검증이 실패하면 발생한다.
        Exception: clip provider/업로드 단계 예외를 상위로 전파한다.
    """
    payload = TotalAnalysisStartRequest(
        total_analysis_id=total_analysis_id,
        s3_bucket=s3_bucket,
        s3_key=s3_key,
        player_info=player_info,
        wannabe_id=wannabe_id,
        wannabe_name=wannabe_name,
        wannabe_handedness=wannabe_handedness,
    )

    if _is_form_only_mode():
        logger.info(
            "Form-only mode enabled; skip total-video download and upload orchestration: "
            "total_analysis_id=%s",
            payload.total_analysis_id,
        )
        return

    # form-only 모드가 아니면 원본 total 영상을 먼저 로컬 워크스페이스로 내려받는다.
    local_total_video_path = _build_total_input_video_path(payload.total_analysis_id)
    # S3 download_file은 blocking I/O라 이벤트 루프 블로킹을 피하려고 worker thread로 위임한다.
    await asyncio.to_thread(
        _download_input_video_from_s3,
        payload.s3_bucket,
        payload.s3_key,
        local_total_video_path,
    )
    logger.info(
        "Downloaded total input video: total_analysis_id=%s path=%s",
        payload.total_analysis_id,
        local_total_video_path,
    )

    # detect_serve 산출물(JSON/클립)은 total 분석 워크스페이스 하위에 고정 저장한다.
    workspace = local_total_video_path.parent
    detect_args = _build_detect_serve_args(
        input_video_path=local_total_video_path,
        workspace=workspace,
        left_handed=(payload.wannabe_handedness == WannabeHandedness.LEFT),
    )
    logger.info(
        "Starting detect_serve after total-video download: total_analysis_id=%s input_video=%s",
        payload.total_analysis_id,
        local_total_video_path,
    )
    try:
        # detect_serve는 CPU/GPU 바운드 + 파일 I/O를 포함하므로 이벤트 루프 밖 스레드에서 실행한다.
        detect_result = await asyncio.to_thread(_run_detect_serve, detect_args)
    except Exception as exc:
        logger.exception(
            "detect_serve execution failed: total_analysis_id=%s input_video=%s",
            payload.total_analysis_id,
            local_total_video_path,
        )
        # 상위 호출자가 total_analysis_id 기준으로 실패 원인을 식별할 수 있도록 메시지를 고정한다.
        raise RuntimeError(
            f"detect_serve failed: total_analysis_id={payload.total_analysis_id}"
        ) from exc

    # detect_serve 결과에서 유효 clip만 추출하고 업로드 폼으로 변환한다.
    detected_clips, total_detected_count = _collect_valid_detected_clips(detect_result)
    clip_provider = _build_clip_provider()
    clip_forms = clip_provider.build_clip_forms(
        payload,
        detected_clips=detected_clips,
        total_video_path=local_total_video_path,
    )
    logger.info(
        "detect_serve completed and clip forms prepared: total_analysis_id=%s "
        "detected_clip_count=%d valid_clip_count=%d clip_form_count=%d",
        payload.total_analysis_id,
        total_detected_count,
        len(detected_clips),
        len(clip_forms),
    )

    # 이번 단계는 업로드 이전 단계이므로, 유효 clip이 없으면 즉시 실패 처리한다.
    if not clip_forms:
        raise RuntimeError(
            f"No valid serve clips detected: total_analysis_id={payload.total_analysis_id}"
        )

    logger.info(
        "Stop before upload orchestration by design: total_analysis_id=%s clip_form_count=%d",
        payload.total_analysis_id,
        len(clip_forms),
    )
    return
