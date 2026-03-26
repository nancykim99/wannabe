from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import math
import shutil
import sys
import time
from collections.abc import Callable
from pathlib import Path
from threading import Lock
from typing import Protocol
from uuid import UUID

from ai.apps.serve_pose.clip_provider import ClipProvider, PlaceholderClipProvider
from ai.apps.serve_pose.pipeline.reference import ensure_analysis_workspace
from ai.apps.serve_pose.schemas import (
    ClipUploadForm,
    ClipUploadManifestEntry,
    DetectedServeClip,
    TotalAnalysisCompletePayload,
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
from ai.core.time_utils import elapsed_ms

logger = get_logger(__name__)

_TOTAL_INPUT_VIDEO_NAME = "input_total.mp4"
_DETECT_SERVE_MODULE_NAME = "ai.apps.serve_pose._detect_serve_runtime"
_DETECT_SERVE_JSON_OUTPUT_NAME = "detect_serve_result.json"
_DETECT_SERVE_CLIPS_DIR_NAME = "serve_clips"
_DETECT_SERVE_WINDOW_SIZE = 30
_DETECT_SERVE_THRESHOLD = 0.98
_DETECT_SERVE_COOLDOWN_FRAMES = 60
_DETECT_SERVE_INPUT_SCALE = "auto"
_MULTIPART_PART_SIZE_BYTES = 8 * 1024 * 1024
_CLIP_UPLOAD_MANIFEST_NAME = "clip_upload_manifest.json"
_CLIP_UPLOAD_STATUS_PENDING = "PENDING"
_CLIP_UPLOAD_STATUS_UPLOADING = "UPLOADING"
_CLIP_UPLOAD_STATUS_SUCCEEDED = "SUCCEEDED"
_CLIP_UPLOAD_STATUS_FAILED = "FAILED"
_AI_ROOT_DIR = Path(__file__).resolve().parents[4]
_DETECT_SERVE_MODULE_PATH = _AI_ROOT_DIR / "temp_pdh" / "tennis-serve-extractor" / "detect_serve.py"
_DETECT_SERVE_YOLO_MODEL_PATH = _AI_ROOT_DIR / "weights" / "yolo11n.onnx"
_DETECT_SERVE_MOVENET_MODEL_PATH = (
    _AI_ROOT_DIR / "temp_pdh" / "tennis-serve-extractor" / "movenet.tflite"
)
_DETECT_SERVE_RNN_MODEL_PATH = (
    _AI_ROOT_DIR / "temp_pdh" / "tennis-serve-extractor" / "tennis_rnn.h5"
)

_detect_serve_module: object | None = None
_detect_serve_module_lock = Lock()


def _to_float_or_none(value: object) -> float | None:
    if isinstance(value, (int, float)):
        numeric = float(value)
        if math.isfinite(numeric):
            return numeric
    return None


def _normalize_player_seed(player_info: dict[str, object]) -> dict[str, object] | None:
    """신형 player_info(playerId/playerLabel/bbox/frameTimeMs)를 seed payload로 정규화한다.

    bbox.x/y는 원본 프레임 기준 좌상단(left-top) 픽셀 좌표로 해석한다.
    """
    bbox_raw = player_info.get("bbox")
    frame_time_raw = player_info.get("frameTimeMs")
    if not isinstance(bbox_raw, dict):
        return None

    frame_time_ms = _to_float_or_none(frame_time_raw)
    if frame_time_ms is None or frame_time_ms < 0:
        return None

    bbox_x = _to_float_or_none(bbox_raw.get("x"))
    bbox_y = _to_float_or_none(bbox_raw.get("y"))
    bbox_width = _to_float_or_none(bbox_raw.get("width"))
    bbox_height = _to_float_or_none(bbox_raw.get("height"))
    if (
        bbox_x is None
        or bbox_y is None
        or bbox_width is None
        or bbox_height is None
        or bbox_width <= 0
        or bbox_height <= 0
    ):
        return None

    seed_payload: dict[str, object] = {
        "target_seed_frame_time_ms": frame_time_ms,
        "target_seed_bbox_x": bbox_x,
        "target_seed_bbox_y": bbox_y,
        "target_seed_bbox_width": bbox_width,
        "target_seed_bbox_height": bbox_height,
    }

    player_id = player_info.get("playerId")
    if isinstance(player_id, str) and player_id.strip():
        seed_payload["target_seed_player_id"] = player_id.strip()
    return seed_payload


class _UploadClientProtocol(Protocol):
    async def start_multipart(
        self,
        form: ClipUploadForm,
        *,
        total_analysis_id: UUID,
    ) -> MultipartStartResult:
        """multipart 업로드 세션을 시작한다.

        목적:
            클립 1건의 multipart 업로드 준비 단계를 표준 인터페이스로 고정한다.

        Args:
            form: 업로드 대상 clip 메타데이터.
            total_analysis_id: clip이 속한 total 분석 ID.

        Returns:
            MultipartStartResult: 분석 ID, 버킷, 객체 키, upload_id, part URL 목록.

        Raises:
            구현체에 따름.
        """
        ...

    async def put_part(self, upload_url: str, part_bytes: bytes) -> str:
        """단일 part 업로드를 수행한다.

        목적:
            presigned URL에 part 데이터를 업로드하는 인터페이스를 정의한다.

        Args:
            upload_url: part 업로드용 presigned URL.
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

        간단 설명:
            업로드된 part 목록(번호/ETag)을 전달해 객체 조립을 완료한다.

        목적:
            part 업로드 이후 최종 객체 생성 단계를 표준 인터페이스로 고정한다.

        Args:
            upload_id: multipart 세션 ID.
            object_key: 최종 객체 키.
            bucket: 대상 버킷명.
            parts: 업로드 완료된 part 메타 목록.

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
        """multipart 업로드 세션을 중단한다.

        간단 설명:
            실패한 업로드 세션의 임시 part를 정리한다.

        목적:
            업로드 실패 시 리소스 누수(미완료 part)를 방지한다.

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
        """클립 업로드 완료 이벤트를 BE에 통보한다.

        간단 설명:
            clip multipart complete 이후 `/videos/upload-complete(SUB)`를 호출한다.

        목적:
            BE 후속 분석 파이프라인 트리거를 위한 완료 이벤트를 전달한다.

        Args:
            s3_key: 업로드 완료된 클립 객체 키.

        Returns:
            None: 완료 통보 요청만 수행한다.

        Raises:
            구현체에 따름.
        """
        ...

    async def notify_total_analysis_complete(
        self,
        *,
        total_analysis_id: UUID,
        payload: TotalAnalysisCompletePayload,
    ) -> None:
        """total 분석 완료 상태를 BE에 통보한다.

        간단 설명:
            전체 분석 최종 상태(SUCCEEDED/FAILED)를 BE complete API에 전달한다.

        목적:
            total_analysis 상태 전이를 BE와 동기화한다.

        Args:
            total_analysis_id: 완료 통보 대상 total 분석 ID.
            payload: 완료 상태/진행률/오류 메시지 payload.

        Returns:
            None: 완료 통보 요청만 수행한다.

        Raises:
            구현체에 따름.
        """
        ...


PartPayloadLoader = Callable[[ClipUploadForm, MultipartStartResult], list[bytes]]


def _build_clip_provider() -> ClipProvider:
    """clip 업로드 폼 생성 provider를 구성한다.

    간단 설명:
        total 분석 요청에서 검출 clip을 업로드 폼으로 변환할 provider 인스턴스를 반환한다.

    목적:
        클립 생성/매핑 로직을 서비스 본문에서 분리해 구현체 교체를 쉽게 만든다.

    Args:
        없음.

    Returns:
        ClipProvider: 현재 설정된 clip provider 구현체.

    Raises:
        없음.
    """
    # TODO: real clipping service adapter로 교체
    return PlaceholderClipProvider()


def _is_form_only_mode() -> bool:
    """form-only 모드 여부를 조회한다.

    간단 설명:
        실제 다운로드/검출/업로드 실행을 생략할지 판단한다.

    목적:
        개발/테스트 환경에서 외부 I/O 없이 total 분석 실행 경로를 제어한다.

    Args:
        없음.

    Returns:
        bool: form-only 모드가 활성화되어 있으면 `True`.

    Raises:
        없음.
    """
    return bool(get_settings().serve_pose_form_only_mode)


def _build_upload_client() -> ServePoseUploadClient:
    """BE 업로드/완료 통보 API 클라이언트를 생성한다.

    간단 설명:
        `SERVE_POSE_BE_BASE_URL` 설정을 검증한 뒤 `ServePoseUploadClient`를 초기화한다.

    목적:
        multipart 업로드 및 total complete 통보 호출에 사용할 공통 HTTP 클라이언트를 제공한다.

    Args:
        없음.

    Returns:
        ServePoseUploadClient: 설정이 반영된 업로드 API 클라이언트.

    Raises:
        ValueError: `SERVE_POSE_BE_BASE_URL` 설정이 비어 있으면 발생한다.
    """
    settings = get_settings()
    be_base_url = settings.serve_pose_be_base_url
    if be_base_url is None or not be_base_url.strip():
        raise ValueError("SERVE_POSE_BE_BASE_URL is not configured")
    return ServePoseUploadClient(base_url=be_base_url)


def _build_total_input_video_path(total_analysis_id: UUID) -> Path:
    """total 원본 영상 다운로드 경로를 계산한다.

    간단 설명:
        analysis 워크스페이스 하위에 `input_total.mp4` 고정 경로를 생성해 반환한다.

    목적:
        다운로드/검출/정리 단계가 동일한 파일 위치를 기준으로 동작하도록 표준화한다.

    Args:
        total_analysis_id: total 분석 ID.

    Returns:
        Path: 원본 total 영상 로컬 경로.

    Raises:
        없음.
    """
    workspace = ensure_analysis_workspace(total_analysis_id)
    return workspace / _TOTAL_INPUT_VIDEO_NAME


def _load_detect_serve_module() -> object:
    """detect_serve 모듈을 동적 로드하고 캐시한다.

    간단 설명:
        `temp_pdh/tennis-serve-extractor/detect_serve.py`를 importlib로 로드하고 재사용한다.

    목적:
        detect_serve 런타임 로딩 비용을 줄이고 반복 호출 시 동일 모듈 인스턴스를 사용한다.

    Args:
        없음.

    Returns:
        object: 로드된 detect_serve 모듈 객체.

    Raises:
        FileNotFoundError: detect_serve 파일이 존재하지 않으면 발생한다.
        RuntimeError: 모듈 spec 생성/로딩에 실패하면 발생한다.
    """
    global _detect_serve_module

    if _detect_serve_module is not None:
        return _detect_serve_module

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
        sys.modules[_DETECT_SERVE_MODULE_NAME] = module
        spec.loader.exec_module(module)
        _detect_serve_module = module
        return module


def _build_detect_serve_args(
    *,
    input_video_path: Path,
    workspace: Path,
    left_handed: bool,
    total_analysis_id: UUID | None = None,
    seed_tracking: dict[str, object] | None = None,
) -> argparse.Namespace:
    """`detect_serve.run_detection` 인자를 구성한다.

    간단 설명:
        다운로드한 입력 영상과 모델 경로, 출력 경로, 임계값 옵션을 Namespace로 만든다.

    목적:
        detect_serve 호출 파라미터를 코드 한 곳에서 일관되게 관리한다.

    Args:
        input_video_path: detect 대상 원본 영상 경로.
        workspace: detect 결과(JSON/클립)를 저장할 워크스페이스 경로.
        left_handed: 좌손 여부 플래그.

    Returns:
        argparse.Namespace: detect_serve가 소비하는 인자 객체.

    Raises:
        없음.
    """
    seed_tracking = seed_tracking or {}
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
        crop_person=True,
        crop_width=360,
        crop_height=800,
        target_seed_frame_time_ms=seed_tracking.get("target_seed_frame_time_ms"),
        target_seed_bbox_x=seed_tracking.get("target_seed_bbox_x"),
        target_seed_bbox_y=seed_tracking.get("target_seed_bbox_y"),
        target_seed_bbox_width=seed_tracking.get("target_seed_bbox_width"),
        target_seed_bbox_height=seed_tracking.get("target_seed_bbox_height"),
        target_seed_player_id=seed_tracking.get("target_seed_player_id"),
        analysis_id=str(total_analysis_id) if total_analysis_id is not None else "",
    )


def _run_detect_serve(args: argparse.Namespace) -> dict[str, object]:
    """detect_serve를 실행하고 반환 타입을 검증한다.

    간단 설명:
        로드된 모듈의 `run_detection(args)`를 호출하고 dict 반환 여부를 확인한다.

    목적:
        detect 단계의 런타임 계약(호출 가능/반환 타입)을 강제해 후속 단계 안정성을 높인다.

    Args:
        args: detect_serve 실행 인자.

    Returns:
        dict[str, object]: detect_serve 결과 객체.

    Raises:
        RuntimeError: run_detection 미노출 또는 반환 타입 불일치 시 발생한다.
    """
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
    """유효한 detect clip만 추출한다.

    간단 설명:
        `serve_clips`에서 `clip_path`가 비어 있지 않고 `skipped_reason`이 빈 항목만 수집한다.

    목적:
        업로드 가능한 클립만 선별해 이후 multipart 단계의 실패 가능성을 낮춘다.

    Args:
        detect_result: detect_serve 결과 dict.

    Returns:
        tuple[list[DetectedServeClip], int]:
            유효 clip 목록과 detect가 반환한 원본 clip 총 개수.

    Raises:
        RuntimeError: `serve_clips` 스키마가 예상과 다르면 발생한다.
    """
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


def _resolve_local_clip_path(clip_form: ClipUploadForm) -> Path:
    """클립 업로드 폼의 로컬 경로를 검증하고 Path로 변환한다.

    간단 설명:
        `ClipUploadForm.local_clip_path`를 읽어 비어 있지 않은지/파일이 존재하는지 확인한다.

    목적:
        part_count 계산과 multipart payload 생성이 동일한 파일 경로를 기준으로 동작하게 한다.

    Args:
        clip_form: 업로드 대상 클립 폼.

    Returns:
        Path: 검증된 로컬 클립 파일 경로.

    Raises:
        ValueError: `local_clip_path`가 비어 있으면 발생한다.
        FileNotFoundError: 경로의 파일이 존재하지 않으면 발생한다.
    """
    raw_path = (clip_form.local_clip_path or "").strip()
    if not raw_path:
        raise ValueError(f"local_clip_path is required: file_name={clip_form.file_name}")

    clip_path = Path(raw_path)
    if not clip_path.exists():
        raise FileNotFoundError(f"Clip file not found: path={clip_path}")
    return clip_path


def _calculate_part_count(file_size_bytes: int) -> int:
    """파일 크기 기준 multipart part_count를 계산한다.

    간단 설명:
        part size 8MB 기준으로 `ceil(file_size / 8MB)`를 계산한다.

    목적:
        BE `multipart/start` 요청의 `part_count`를 실제 파일 크기와 맞춘다.

    Args:
        file_size_bytes: 로컬 클립 파일의 크기(바이트).

    Returns:
        int: 최소 1 이상의 part 개수.

    Raises:
        ValueError: 파일 크기가 음수이면 발생한다.
    """
    if file_size_bytes < 0:
        raise ValueError(f"file_size_bytes must be >= 0: {file_size_bytes}")
    return max(1, math.ceil(file_size_bytes / _MULTIPART_PART_SIZE_BYTES))


def _apply_part_count_to_clip_forms(clip_forms: list[ClipUploadForm]) -> list[ClipUploadForm]:
    """클립 파일 크기로 part_count를 재계산한 폼 목록을 반환한다.

    간단 설명:
        각 클립 파일의 `stat().st_size`를 읽어 폼의 `part_count`를 업데이트한다.

    목적:
        multipart presigned URL 개수와 실제 part payload 개수를 일치시킨다.

    Args:
        clip_forms: detect 결과 기반 클립 폼 목록.

    Returns:
        list[ClipUploadForm]: part_count가 파일 크기에 맞게 반영된 새 클립 폼 목록.

    Raises:
        ValueError: 클립 경로가 비어 있거나 파일 크기 계산이 불가능하면 발생한다.
        FileNotFoundError: 클립 파일이 없으면 발생한다.
    """
    resolved_forms: list[ClipUploadForm] = []
    for clip_form in clip_forms:
        clip_path = _resolve_local_clip_path(clip_form)
        part_count = _calculate_part_count(clip_path.stat().st_size)
        resolved_forms.append(clip_form.model_copy(update={"part_count": part_count}))
    return resolved_forms


def _load_part_payloads_from_local_clip(
    clip_form: ClipUploadForm,
    start_result: MultipartStartResult,
) -> list[bytes]:
    """클립 파일을 part payload 목록으로 분할한다.

    간단 설명:
        로컬 클립 파일을 8MB 단위로 읽어 `put_part` 호출에 사용할 바이트 배열 목록을 만든다.

    목적:
        `start_multipart`에서 받은 part 수와 맞는 payload를 준비한다.

    Args:
        clip_form: 업로드 대상 클립 폼.
        start_result: multipart 시작 응답(검증용 part 수 포함).

    Returns:
        list[bytes]: 업로드 순서대로 정렬된 part payload 목록.

    Raises:
        ValueError: part payload 수와 presigned part 수가 다르면 발생한다.
        FileNotFoundError: 클립 파일이 없으면 발생한다.
        OSError: 파일 읽기 중 I/O 에러가 발생하면 전파된다.
    """
    clip_path = _resolve_local_clip_path(clip_form)
    payloads: list[bytes] = []
    with clip_path.open("rb") as clip_file:
        while True:
            chunk = clip_file.read(_MULTIPART_PART_SIZE_BYTES)
            if not chunk:
                break
            payloads.append(chunk)

    if not payloads:
        payloads = [b""]

    if len(payloads) != len(start_result.parts):
        raise ValueError(
            "part payload count does not match presigned part count: "
            f"payloads={len(payloads)} presigned={len(start_result.parts)}"
        )
    return payloads


def _build_manifest_entries(clip_forms: list[ClipUploadForm]) -> list[ClipUploadManifestEntry]:
    """초기 manifest 항목 목록을 생성한다.

    간단 설명:
        클립 수만큼 manifest 항목을 만들고 상태를 `PENDING`으로 초기화한다.

    목적:
        업로드 진행 중 `analysis_id/s3_key/upload_id/status/error`를 누적 기록한다.

    Args:
        clip_forms: 업로드 대상 클립 폼 목록.

    Returns:
        list[ClipUploadManifestEntry]: 초기화된 manifest 항목 목록.

    Raises:
        없음.
    """
    return [
        ClipUploadManifestEntry(
            part_count=clip_form.part_count,
            file_name=clip_form.file_name,
            status=_CLIP_UPLOAD_STATUS_PENDING,
            error=None,
        )
        for clip_form in clip_forms
    ]


def _save_clip_upload_manifest(
    manifest_path: Path,
    manifest_entries: list[ClipUploadManifestEntry],
) -> None:
    """manifest를 UTF-8 JSON 파일로 저장한다.

    간단 설명:
        메모리 manifest 목록을 `clip_upload_manifest.json`으로 직렬화한다.

    목적:
        업로드 이력을 total_analysis 단위 워크스페이스에 보존한다.

    Args:
        manifest_path: 저장할 manifest 파일 경로.
        manifest_entries: 저장할 manifest 항목 목록.

    Returns:
        None: 파일 저장만 수행한다.

    Raises:
        OSError: 파일 쓰기 실패 시 발생한다.
    """
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    payload = [entry.model_dump(mode="json") for entry in manifest_entries]
    manifest_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _cleanup_total_temp_artifacts(
    *,
    local_total_video_path: Path,
    serve_clips_dir: Path,
) -> None:
    """total 분석 임시 파일/디렉터리를 정리한다.

    간단 설명:
        `input_total.mp4`, `.part`, detect_serve 클립 디렉터리를 삭제한다.

    목적:
        분석 종료 후 임시 산출물이 남지 않도록 워크스페이스를 정리한다.

    Args:
        local_total_video_path: 다운로드된 원본 영상 경로.
        serve_clips_dir: detect_serve가 만든 클립 디렉터리 경로.

    Returns:
        None: 정리 작업만 수행한다.

    Raises:
        없음.
    """
    for file_path in (local_total_video_path, Path(f"{local_total_video_path}.part")):
        try:
            file_path.unlink()
        except FileNotFoundError:
            continue
        except OSError:
            logger.warning("Failed to cleanup temp file: path=%s", file_path)
        else:
            logger.info("Cleaned up temp file: path=%s", file_path)

    if serve_clips_dir.exists():
        try:
            shutil.rmtree(serve_clips_dir)
        except OSError:
            logger.warning("Failed to cleanup serve clips directory: path=%s", serve_clips_dir)
        else:
            logger.info("Cleaned up serve clips directory: path=%s", serve_clips_dir)


def _build_total_complete_payload(
    *,
    succeeded: bool,
    error_message: str | None = None,
) -> TotalAnalysisCompletePayload:
    """BE total complete API 요청 payload를 생성한다.

    간단 설명:
        성공이면 `SUCCEEDED`, 실패면 `FAILED` payload를 생성한다.

    목적:
        완료 통보 요청 본문 형식을 단일 규칙으로 고정한다.

    Args:
        succeeded: 완료 상태 성공 여부.
        error_message: 실패 시 전달할 오류 메시지.

    Returns:
        TotalAnalysisCompletePayload: 완료 통보 payload 모델.

    Raises:
        ValueError: 실패 상태인데 오류 메시지가 비어 있으면 발생한다.
    """
    if succeeded:
        return TotalAnalysisCompletePayload.success()
    if error_message is None or not error_message.strip():
        raise ValueError("error_message must not be empty when succeeded is False")
    return TotalAnalysisCompletePayload.failure(error_message)


async def _notify_total_analysis_complete(
    *,
    upload_client: _UploadClientProtocol,
    total_analysis_id: UUID,
    succeeded: bool,
    error_message: str | None = None,
) -> None:
    """BE에 total 분석 완료 상태를 통보한다.

    간단 설명:
        `POST /api/v1/analyses/total/{id}/complete`를 호출해 상태를 전달한다.

    목적:
        AI 처리 결과를 BE 상태 전이(`SUCCEEDED`/`FAILED`)와 동기화한다.

    Args:
        upload_client: 완료 통보 API 호출 클라이언트.
        total_analysis_id: 통보 대상 total 분석 ID.
        succeeded: 성공 여부.
        error_message: 실패 시 전달할 오류 메시지.

    Returns:
        None: 상태 통보 요청만 수행한다.

    Raises:
        ValueError: 실패 통보인데 오류 메시지가 비어 있으면 발생한다.
        Exception: API 호출 중 발생한 예외를 전파한다.
    """
    completion_payload = _build_total_complete_payload(
        succeeded=succeeded,
        error_message=error_message,
    )
    await upload_client.notify_total_analysis_complete(
        total_analysis_id=total_analysis_id,
        payload=completion_payload,
    )


async def _upload_single_clip_with_abort(
    payload: TotalAnalysisStartRequest,
    clip_form: ClipUploadForm,
    *,
    upload_client: _UploadClientProtocol,
    part_payload_loader: PartPayloadLoader,
    start_result_holder: dict[str, MultipartStartResult] | None = None,
) -> MultipartStartResult:
    """단일 clip multipart 업로드를 수행하고 실패 시 abort를 보장한다."""
    start_result = await upload_client.start_multipart(
        clip_form,
        total_analysis_id=payload.total_analysis_id,
    )
    if start_result_holder is not None:
        start_result_holder["start_result"] = start_result

    try:
        part_payloads = await asyncio.to_thread(part_payload_loader, clip_form, start_result)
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
        return start_result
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
    manifest_entries: list[ClipUploadManifestEntry],
    part_payload_loader: PartPayloadLoader = _load_part_payloads_from_local_clip,
) -> None:
    """모든 clip을 순차 multipart 업로드한다."""
    if len(clip_forms) != len(manifest_entries):
        raise RuntimeError(
            "clip_forms and manifest_entries length mismatch: "
            f"clip_forms={len(clip_forms)} manifest_entries={len(manifest_entries)}"
        )

    clip_count = len(clip_forms)
    for clip_index, clip_form in enumerate(clip_forms, start=1):
        manifest_entry = manifest_entries[clip_index - 1]
        manifest_entry.status = _CLIP_UPLOAD_STATUS_UPLOADING
        manifest_entry.error = None

        started_at = time.perf_counter()
        upload_started: dict[str, MultipartStartResult] = {}
        upload_id = "-"
        s3_key = "-"
        logger.info(
            "Clip upload started: total_analysis_id=%s clip_index=%d clip_count=%d "
            "file_name=%s upload_id=%s s3_key=%s status=%s elapsed_ms=%d",
            payload.total_analysis_id,
            clip_index,
            clip_count,
            clip_form.file_name,
            upload_id,
            s3_key,
            manifest_entry.status,
            0,
        )
        try:
            start_result = await _upload_single_clip_with_abort(
                payload,
                clip_form,
                upload_client=upload_client,
                part_payload_loader=part_payload_loader,
                start_result_holder=upload_started,
            )
            upload_id = start_result.upload_id
            s3_key = start_result.s3_key
            manifest_entry.analysis_id = start_result.analysis_id
            manifest_entry.upload_id = start_result.upload_id
            manifest_entry.s3_key = start_result.s3_key
            manifest_entry.status = _CLIP_UPLOAD_STATUS_SUCCEEDED
            manifest_entry.error = None

            elapsed_ms = int((time.perf_counter() - started_at) * 1000)
            logger.info(
                "Clip upload completed: total_analysis_id=%s clip_index=%d clip_count=%d "
                "file_name=%s upload_id=%s s3_key=%s status=%s elapsed_ms=%d",
                payload.total_analysis_id,
                clip_index,
                clip_count,
                clip_form.file_name,
                upload_id,
                s3_key,
                manifest_entry.status,
                elapsed_ms,
            )
        except Exception as exc:
            started_result = upload_started.get("start_result")
            if started_result is not None:
                upload_id = started_result.upload_id
                s3_key = started_result.s3_key
                manifest_entry.analysis_id = started_result.analysis_id
                manifest_entry.upload_id = started_result.upload_id
                manifest_entry.s3_key = started_result.s3_key

            manifest_entry.status = _CLIP_UPLOAD_STATUS_FAILED
            manifest_entry.error = str(exc)
            elapsed_ms = int((time.perf_counter() - started_at) * 1000)
            logger.exception(
                "Clip upload failed: total_analysis_id=%s clip_index=%d clip_count=%d "
                "file_name=%s upload_id=%s s3_key=%s status=%s elapsed_ms=%d",
                payload.total_analysis_id,
                clip_index,
                clip_count,
                clip_form.file_name,
                upload_id,
                s3_key,
                manifest_entry.status,
                elapsed_ms,
            )
            raise


async def _close_upload_client_if_possible(upload_client: _UploadClientProtocol | None) -> None:
    """업로드 클라이언트가 종료 메서드를 제공하면 연결을 닫는다.

    간단 설명:
        실 클라이언트/테스트 대역 모두 대응하기 위해 `aclose` 존재 여부를 확인한다.

    목적:
        HTTP 커넥션 풀 누수를 방지한다.

    Args:
        upload_client: 종료 대상 클라이언트.

    Returns:
        None: 종료 가능 시에만 종료한다.

    Raises:
        Exception: `aclose()` 실행 중 발생한 예외를 전파한다.
    """
    if upload_client is None:
        return
    close_method = getattr(upload_client, "aclose", None)
    if callable(close_method):
        await close_method()


async def run_total_analysis(
    total_analysis_id: UUID,
    s3_bucket: str,
    s3_key: str,
    player_info: dict[str, object],
    wannabe_id: UUID,
    wannabe_name: str,
    wannabe_handedness: WannabeHandedness,
) -> None:
    """total-start 요청을 처리하고 클립 업로드 및 완료 통보를 수행한다."""
    cycle_started = time.perf_counter()
    payload = TotalAnalysisStartRequest(
        total_analysis_id=total_analysis_id,
        s3_bucket=s3_bucket,
        s3_key=s3_key,
        player_info=player_info,
        wannabe_id=wannabe_id,
        wannabe_name=wannabe_name,
        wannabe_handedness=wannabe_handedness,
    )
    cycle_status = "SUCCEEDED"
    callback_status = "SKIPPED"

    if _is_form_only_mode():
        logger.info(
            "Form-only mode enabled; skip total-video download and upload orchestration: "
            "total_analysis_id=%s",
            payload.total_analysis_id,
        )
        logger.info(
            "serve-pose perf: cycle=total stage=run_total_analysis_e2e status=skipped "
            "total_analysis_id=%s duration_ms=%.3f",
            payload.total_analysis_id,
            elapsed_ms(cycle_started),
        )
        return

    local_total_video_path = _build_total_input_video_path(payload.total_analysis_id)
    workspace = local_total_video_path.parent
    serve_clips_dir = workspace / _DETECT_SERVE_CLIPS_DIR_NAME
    manifest_path = workspace / _CLIP_UPLOAD_MANIFEST_NAME
    manifest_entries: list[ClipUploadManifestEntry] = []
    upload_client: _UploadClientProtocol | None = None

    try:
        seed_stage_started = time.perf_counter()
        seed_tracking = _normalize_player_seed(payload.player_info)
        if seed_tracking is None:
            logger.info(
                "Seed tracking disabled; fallback to legacy detect flow: total_analysis_id=%s",
                payload.total_analysis_id,
            )
        else:
            logger.info(
                "Seed tracking enabled: total_analysis_id=%s frame_time_ms=%.3f player_id=%s",
                payload.total_analysis_id,
                float(seed_tracking["target_seed_frame_time_ms"]),
                seed_tracking.get("target_seed_player_id", ""),
            )
        logger.info(
            "serve-pose perf: cycle=total stage=normalize_seed_tracking status=%s "
            "total_analysis_id=%s duration_ms=%.3f",
            "ok" if seed_tracking is not None else "fallback",
            payload.total_analysis_id,
            elapsed_ms(seed_stage_started),
        )

        download_stage_started = time.perf_counter()
        try:
            await asyncio.to_thread(
                _download_input_video_from_s3,
                payload.s3_bucket,
                payload.s3_key,
                local_total_video_path,
            )
        except Exception:
            logger.info(
                "serve-pose perf: cycle=total stage=download_input_video status=error "
                "total_analysis_id=%s duration_ms=%.3f",
                payload.total_analysis_id,
                elapsed_ms(download_stage_started),
            )
            raise
        logger.info(
            "Downloaded total input video: total_analysis_id=%s path=%s",
            payload.total_analysis_id,
            local_total_video_path,
        )
        logger.info(
            "serve-pose perf: cycle=total stage=download_input_video status=ok "
            "total_analysis_id=%s duration_ms=%.3f",
            payload.total_analysis_id,
            elapsed_ms(download_stage_started),
        )

        detect_stage_started = time.perf_counter()
        detect_args = _build_detect_serve_args(
            input_video_path=local_total_video_path,
            workspace=workspace,
            left_handed=(payload.wannabe_handedness == WannabeHandedness.LEFT),
            total_analysis_id=payload.total_analysis_id,
            seed_tracking=seed_tracking,
        )
        logger.info(
            "Starting detect_serve after total-video download: total_analysis_id=%s input_video=%s",
            payload.total_analysis_id,
            local_total_video_path,
        )
        try:
            detect_result = await asyncio.to_thread(_run_detect_serve, detect_args)
        except Exception as exc:
            logger.exception(
                "detect_serve execution failed: total_analysis_id=%s input_video=%s",
                payload.total_analysis_id,
                local_total_video_path,
            )
            logger.info(
                "serve-pose perf: cycle=total stage=detect_serve status=error "
                "total_analysis_id=%s duration_ms=%.3f",
                payload.total_analysis_id,
                elapsed_ms(detect_stage_started),
            )
            raise RuntimeError(
                f"detect_serve failed: total_analysis_id={payload.total_analysis_id}"
            ) from exc
        logger.info(
            "serve-pose perf: cycle=total stage=detect_serve status=ok "
            "total_analysis_id=%s duration_ms=%.3f",
            payload.total_analysis_id,
            elapsed_ms(detect_stage_started),
        )

        prepare_clip_stage_started = time.perf_counter()
        try:
            detected_clips, total_detected_count = _collect_valid_detected_clips(detect_result)
            clip_provider = _build_clip_provider()
            clip_forms = clip_provider.build_clip_forms(
                payload,
                detected_clips=detected_clips,
                total_video_path=local_total_video_path,
            )
            clip_forms = await asyncio.to_thread(_apply_part_count_to_clip_forms, clip_forms)
        except Exception:
            logger.info(
                "serve-pose perf: cycle=total stage=prepare_clip_forms status=error "
                "total_analysis_id=%s duration_ms=%.3f",
                payload.total_analysis_id,
                elapsed_ms(prepare_clip_stage_started),
            )
            raise
        logger.info(
            "detect_serve completed and clip forms prepared: total_analysis_id=%s "
            "detected_clip_count=%d valid_clip_count=%d clip_form_count=%d",
            payload.total_analysis_id,
            total_detected_count,
            len(detected_clips),
            len(clip_forms),
        )
        logger.info(
            "serve-pose perf: cycle=total stage=prepare_clip_forms status=ok "
            "total_analysis_id=%s duration_ms=%.3f",
            payload.total_analysis_id,
            elapsed_ms(prepare_clip_stage_started),
        )

        if not clip_forms:
            raise RuntimeError(
                f"No valid serve clips detected: total_analysis_id={payload.total_analysis_id}"
            )

        upload_stage_started = time.perf_counter()
        manifest_entries = _build_manifest_entries(clip_forms)
        upload_client = _build_upload_client()
        try:
            await _orchestrate_clip_uploads(
                payload,
                clip_forms,
                upload_client=upload_client,
                manifest_entries=manifest_entries,
            )
        except Exception:
            logger.info(
                "serve-pose perf: cycle=total stage=upload_clips status=error "
                "total_analysis_id=%s duration_ms=%.3f",
                payload.total_analysis_id,
                elapsed_ms(upload_stage_started),
            )
            raise
        logger.info(
            "serve-pose perf: cycle=total stage=upload_clips status=ok "
            "total_analysis_id=%s duration_ms=%.3f",
            payload.total_analysis_id,
            elapsed_ms(upload_stage_started),
        )
    except Exception as processing_exc:
        cycle_status = "FAILED"
        if upload_client is None:
            upload_client = _build_upload_client()
        notify_stage_started = time.perf_counter()
        try:
            await _notify_total_analysis_complete(
                upload_client=upload_client,
                total_analysis_id=payload.total_analysis_id,
                succeeded=False,
                error_message=str(processing_exc),
            )
            callback_status = "FAILED_NOTIFIED"
            logger.info(
                "serve-pose perf: cycle=total stage=notify_total_analysis_complete status=ok "
                "total_analysis_id=%s duration_ms=%.3f",
                payload.total_analysis_id,
                elapsed_ms(notify_stage_started),
            )
        except Exception as callback_exc:
            callback_status = "FAILED_NOTIFY_ERROR"
            logger.exception(
                "Total-analysis completion callback failed: total_analysis_id=%s status=%s",
                payload.total_analysis_id,
                "FAILED",
            )
            logger.info(
                "serve-pose perf: cycle=total stage=notify_total_analysis_complete status=error "
                "total_analysis_id=%s duration_ms=%.3f",
                payload.total_analysis_id,
                elapsed_ms(notify_stage_started),
            )
            # 정책: 처리 실패 후 FAILED 통보까지 실패하면 콜백 실패 원인을 최종 예외로 전파한?.
            raise RuntimeError(
                "Failed to notify total-analysis completion to BE: "
                f"total_analysis_id={payload.total_analysis_id} status=FAILED "
                f"processing_error={processing_exc}"
            ) from callback_exc
        raise
    else:
        if upload_client is None:
            upload_client = _build_upload_client()
        notify_stage_started = time.perf_counter()
        try:
            await _notify_total_analysis_complete(
                upload_client=upload_client,
                total_analysis_id=payload.total_analysis_id,
                succeeded=True,
                error_message=None,
            )
            callback_status = "SUCCEEDED_NOTIFIED"
            logger.info(
                "serve-pose perf: cycle=total stage=notify_total_analysis_complete status=ok "
                "total_analysis_id=%s duration_ms=%.3f",
                payload.total_analysis_id,
                elapsed_ms(notify_stage_started),
            )
        except Exception as callback_exc:
            callback_status = "SUCCEEDED_NOTIFY_ERROR"
            logger.exception(
                "Total-analysis completion callback failed: total_analysis_id=%s status=%s",
                payload.total_analysis_id,
                "SUCCEEDED",
            )
            logger.info(
                "serve-pose perf: cycle=total stage=notify_total_analysis_complete status=error "
                "total_analysis_id=%s duration_ms=%.3f",
                payload.total_analysis_id,
                elapsed_ms(notify_stage_started),
            )
            raise RuntimeError(
                "Failed to notify total-analysis completion to BE: "
                f"total_analysis_id={payload.total_analysis_id} status=SUCCEEDED"
            ) from callback_exc
    finally:
        manifest_stage_started = time.perf_counter()
        try:
            await asyncio.to_thread(_save_clip_upload_manifest, manifest_path, manifest_entries)
            logger.info(
                "serve-pose perf: cycle=total stage=save_clip_upload_manifest status=ok "
                "total_analysis_id=%s duration_ms=%.3f",
                payload.total_analysis_id,
                elapsed_ms(manifest_stage_started),
            )
        except Exception:
            logger.exception(
                "Failed to save clip upload manifest: total_analysis_id=%s path=%s",
                payload.total_analysis_id,
                manifest_path,
            )
            logger.info(
                "serve-pose perf: cycle=total stage=save_clip_upload_manifest status=error "
                "total_analysis_id=%s duration_ms=%.3f",
                payload.total_analysis_id,
                elapsed_ms(manifest_stage_started),
            )

        cleanup_stage_started = time.perf_counter()
        try:
            await asyncio.to_thread(
                _cleanup_total_temp_artifacts,
                local_total_video_path=local_total_video_path,
                serve_clips_dir=serve_clips_dir,
            )
        except Exception:
            logger.info(
                "serve-pose perf: cycle=total stage=cleanup_total_temp_artifacts status=error "
                "total_analysis_id=%s duration_ms=%.3f",
                payload.total_analysis_id,
                elapsed_ms(cleanup_stage_started),
            )
            raise
        logger.info(
            "serve-pose perf: cycle=total stage=cleanup_total_temp_artifacts status=ok "
            "total_analysis_id=%s duration_ms=%.3f",
            payload.total_analysis_id,
            elapsed_ms(cleanup_stage_started),
        )

        close_stage_started = time.perf_counter()
        close_status = "ok"
        try:
            await _close_upload_client_if_possible(upload_client)
        except Exception:
            close_status = "error"
            logger.info(
                "serve-pose perf: cycle=total stage=close_upload_client status=error "
                "total_analysis_id=%s duration_ms=%.3f",
                payload.total_analysis_id,
                elapsed_ms(close_stage_started),
            )
            raise
        else:
            logger.info(
                "serve-pose perf: cycle=total stage=close_upload_client status=ok "
                "total_analysis_id=%s duration_ms=%.3f",
                payload.total_analysis_id,
                elapsed_ms(close_stage_started),
            )
        finally:
            final_status = cycle_status
            if callback_status.endswith("ERROR") or close_status == "error":
                final_status = "FAILED"
            logger.info(
                "serve-pose perf: cycle=total stage=run_total_analysis_e2e status=%s "
                "total_analysis_id=%s callback_status=%s duration_ms=%.3f",
                final_status,
                payload.total_analysis_id,
                callback_status,
                elapsed_ms(cycle_started),
            )
