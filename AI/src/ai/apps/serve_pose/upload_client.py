from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import UUID

import httpx

from ai.apps.serve_pose.schemas import ClipUploadForm, TotalAnalysisCompletePayload
from ai.core.config import get_settings

UPLOAD_TYPE_SUB = "SUB"


def _is_quoted_etag(value: str) -> bool:
    """ETag 문자열이 큰따옴표로 감싸졌는지 확인한다.

    목적:
        S3 multipart complete 요청에 필요한 ETag 형식(양끝 큰따옴표)을 검증한다.

    Args:
        value: 검사할 ETag 문자열.

    Returns:
        bool: 문자열 양끝이 큰따옴표로 감싸져 있으면 ``True``를 반환한다.

    Raises:
        없음.
    """
    stripped = value.strip()
    return len(stripped) >= 2 and stripped.startswith('"') and stripped.endswith('"')


def ensure_quoted_etag(value: str) -> str:
    """ETag 문자열을 큰따옴표 포함 형식으로 정규화한다.

    목적:
        응답 헤더에서 받은 ETag를 multipart complete 스키마에 맞는 형태로 맞춘다.

    Args:
        value: 원본 ETag 문자열.

    Returns:
        str: 양끝이 큰따옴표로 감싸진 ETag 문자열.

    Raises:
        ValueError: 입력값이 비어 있으면 발생한다.
    """
    stripped = value.strip()
    if not stripped:
        raise ValueError("ETag must not be empty")
    if _is_quoted_etag(stripped):
        return stripped
    return f'"{stripped.strip(chr(34))}"'


@dataclass(frozen=True)
class DownloadUrlResult:
    video_id: UUID
    presigned_url: str
    required_headers: dict[str, str]
    expires_at: str


@dataclass(frozen=True)
class MultipartPart:
    part_number: int
    upload_url: str


@dataclass(frozen=True)
class MultipartStartResult:
    analysis_id: UUID
    bucket: str
    s3_key: str
    upload_id: str
    parts: list[MultipartPart]


@dataclass(frozen=True)
class CompletedPart:
    part_number: int
    e_tag: str

    def __post_init__(self) -> None:
        """생성된 part 메타데이터의 최소 유효성을 검증한다.

        목적:
            multipart complete 요청 전에 part 번호와 ETag 형식이 유효한지 보장한다.

        Args:
            없음.

        Returns:
            None: 검증만 수행하고 값을 반환하지 않는다.

        Raises:
            ValueError: ``part_number``가 1 미만이거나 ``e_tag``에 큰따옴표가 없으면 발생한다.
        """
        if self.part_number < 1:
            raise ValueError("part_number must be >= 1")
        if not _is_quoted_etag(self.e_tag):
            raise ValueError("e_tag must include surrounding double quotes")


@dataclass(frozen=True)
class MultipartCompleteResult:
    object_key: str
    completed: bool


class ServePoseUploadClient:
    """Client for BE multipart-upload APIs used by AI."""

    def __init__(
        self,
        base_url: str,
        *,
        ai_api_key: str | None = None,
        timeout: int | None = None,
    ) -> None:
        """업로드 클라이언트 초기 설정을 구성한다.

        목적:
            BE 업로드 API 호출에 필요한 기본 URL, 인증 키, 타임아웃 값을 검증하고 보관한다.

        Args:
            base_url: BE 서버의 기본 URL.
            ai_api_key: ``X-AI-Key`` 헤더로 보낼 인증 키. 미지정 시 설정값을 사용한다.
            timeout: HTTP 요청 타임아웃(초). 미지정 시 설정값을 사용한다.

        Returns:
            None: 인스턴스 상태만 초기화한다.

        Raises:
            ValueError: 기본 URL이 비어 있거나 인증 키/타임아웃 설정이 유효하지 않으면 발생한다.
        """
        normalized_base_url = base_url.rstrip("/")
        if not normalized_base_url:
            raise ValueError("base_url must not be empty")

        settings = get_settings()
        resolved_api_key = ai_api_key or settings.ai_api_key
        if resolved_api_key is None or not resolved_api_key.strip():
            raise ValueError("AI_API_KEY is not configured")

        resolved_timeout = timeout or settings.serve_pose_upload_timeout
        if resolved_timeout <= 0:
            raise ValueError("timeout must be > 0")

        self._base_url = normalized_base_url
        self._ai_api_key = resolved_api_key
        self._timeout = resolved_timeout
        self._client = httpx.AsyncClient(timeout=self._timeout)

    async def __aenter__(self) -> ServePoseUploadClient:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: object | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Release pooled HTTP connections held by this client instance."""
        await self._client.aclose()

    async def get_download_url(self, video_id: UUID) -> DownloadUrlResult:
        """원본 total 영상 다운로드용 presigned URL 메타데이터를 조회한다.

        목적:
            후속 업로드 오케스트레이션 전에 원본 영상 접근 정보를 확보한다.

        Args:
            video_id: 다운로드 URL 조회 대상 영상 ID.

        Returns:
            DownloadUrlResult: presigned URL, 필수 헤더, 만료 시각을 포함한 결과 객체.

        Raises:
            httpx.HTTPStatusError: BE API가 2xx가 아닌 상태 코드를 반환하면 발생한다.
            ValueError: 응답 JSON 구조가 예상 스키마와 다르면 발생한다.
            RuntimeError: API 응답 envelope의 ``status``/``code`` 값이 유효하지 않으면 발생한다.
        """
        response_payload = await self._request_json(
            method="GET",
            path=f"/api/v1/videos/{video_id}/download",
            headers=self._auth_headers(),
        )
        data = self._extract_data_dict(response_payload)
        required_headers = data.get("required_headers")
        if required_headers is None:
            required_headers = {}
        if not isinstance(required_headers, dict):
            raise ValueError("required_headers must be a JSON object")

        return DownloadUrlResult(
            video_id=UUID(str(data["video_id"])),
            presigned_url=str(data["presigned_url"]),
            required_headers={str(key): str(value) for key, value in required_headers.items()},
            expires_at=str(data["expires_at"]),
        )

    async def start_multipart(
        self,
        form: ClipUploadForm,
        *,
        total_analysis_id: UUID,
    ) -> MultipartStartResult:
        """multipart 업로드 세션을 시작하고 part별 presigned URL을 수신한다.

        목적:
            sub clip 업로드를 위해 업로드 ID와 part 업로드 URL 목록을 준비한다.

        Args:
            form: 업로드 대상 clip 메타데이터.
            total_analysis_id: clip이 속한 total 분석 ID.

        Returns:
            MultipartStartResult: 업로드 버킷/키, 업로드 ID, part URL 목록을 담은 결과 객체.

        Raises:
            httpx.HTTPStatusError: BE API가 2xx가 아닌 상태 코드를 반환하면 발생한다.
            ValueError: 응답 JSON 구조가 예상 스키마와 다르면 발생한다.
            RuntimeError: API 응답 envelope의 ``status``/``code`` 값이 유효하지 않으면 발생한다.
        """
        request_payload: dict[str, object] = {
            "file_name": form.file_name,
            "total_analysis_id": str(total_analysis_id),
            "part_count": form.part_count,
        }
        response_payload = await self._request_json(
            method="POST",
            path="/api/v1/videos/multipart/start",
            headers=self._auth_headers(),
            json_payload=request_payload,
        )
        data = self._extract_data_dict(response_payload)
        raw_parts = data.get("parts")
        if not isinstance(raw_parts, list):
            raise ValueError("parts must be a JSON array")

        parts = [
            MultipartPart(
                part_number=int(item["part_number"]),
                upload_url=str(item["upload_url"]),
            )
            for item in raw_parts
        ]
        return MultipartStartResult(
            analysis_id=UUID(str(data["analysis_id"])),
            bucket=str(data["bucket"]),
            s3_key=str(data["s3_key"]),
            upload_id=str(data["upload_id"]),
            parts=parts,
        )

    async def put_part(self, upload_url: str, part_bytes: bytes) -> str:
        """단일 part 바이너리를 presigned URL로 업로드한다.

        목적:
            multipart 업로드의 각 part를 업로드하고 complete 단계에 필요한 ETag를 회수한다.

        Args:
            upload_url: part 업로드용 presigned URL.
            part_bytes: 업로드할 part 데이터.

        Returns:
            str: 큰따옴표를 포함한 정규화된 ETag 문자열.

        Raises:
            httpx.HTTPStatusError: PUT 요청이 실패하면 발생한다.
            ValueError: 응답 헤더에 ETag가 없거나 비어 있으면 발생한다.
        """
        response = await self._client.put(upload_url, content=part_bytes)
        response.raise_for_status()
        etag = response.headers.get("ETag") or response.headers.get("etag")
        if etag is None:
            raise ValueError("PUT part response missing ETag header")
        return ensure_quoted_etag(etag)

    async def complete_multipart(
        self,
        *,
        upload_id: str,
        object_key: str,
        bucket: str,
        parts: list[CompletedPart],
    ) -> MultipartCompleteResult:
        """multipart 업로드 완료를 BE에 통지한다.

        목적:
            업로드된 part 목록을 확정하여 S3 객체 조립을 완료한다.

        Args:
            upload_id: multipart 세션 식별자.
            object_key: 최종 객체 키.
            bucket: 대상 S3 버킷명.
            parts: 업로드 완료된 part 번호/ETag 목록.

        Returns:
            MultipartCompleteResult: 완료된 객체 키와 완료 여부를 담은 결과 객체.

        Raises:
            httpx.HTTPStatusError: BE API가 2xx가 아닌 상태 코드를 반환하면 발생한다.
            ValueError: 응답 JSON 구조가 예상 스키마와 다르면 발생한다.
            RuntimeError: API 응답 envelope의 ``status``/``code`` 값이 유효하지 않으면 발생한다.
        """
        request_payload: dict[str, object] = {
            "upload_id": upload_id,
            "object_key": object_key,
            "bucket": bucket,
            "parts": [
                {
                    "part_number": part.part_number,
                    "e_tag": part.e_tag,
                }
                for part in parts
            ],
        }
        response_payload = await self._request_json(
            method="POST",
            path="/api/v1/videos/multipart/complete",
            headers=self._auth_headers(),
            json_payload=request_payload,
        )
        data = self._extract_data_dict(response_payload)
        return MultipartCompleteResult(
            object_key=str(data["object_key"]),
            completed=bool(data["completed"]),
        )

    async def abort_multipart(
        self,
        *,
        upload_id: str,
        object_key: str,
        bucket: str,
    ) -> None:
        """multipart 업로드 세션을 중단한다.

        목적:
            업로드 중 예외가 발생했을 때 미완료 세션을 정리해 리소스 누수를 방지한다.

        Args:
            upload_id: 중단할 multipart 세션 식별자.
            object_key: 중단 대상 객체 키.
            bucket: 대상 S3 버킷명.

        Returns:
            None: 정리 요청만 수행한다.

        Raises:
            httpx.HTTPStatusError: BE API가 2xx가 아닌 상태 코드를 반환하면 발생한다.
            ValueError: 응답 JSON 구조가 예상 스키마와 다르면 발생한다.
            RuntimeError: API 응답 envelope의 ``status``/``code`` 값이 유효하지 않으면 발생한다.
        """
        request_payload: dict[str, object] = {
            "upload_id": upload_id,
            "object_key": object_key,
            "bucket": bucket,
        }
        response_payload = await self._request_json(
            method="POST",
            path="/api/v1/videos/multipart/abort",
            headers=self._auth_headers(),
            json_payload=request_payload,
        )
        self._assert_envelope_ok(response_payload)

    async def notify_upload_complete(self, *, s3_key: str) -> None:
        """업로드 완료 이벤트를 BE에 알린다.

        목적:
            multipart complete 이후 후속 파이프라인이 진행되도록 업로드 완료 신호를 전달한다.

        Args:
            s3_key: 업로드가 완료된 객체의 S3 키.

        Returns:
            None: 통지 요청만 수행한다.

        Raises:
            httpx.HTTPStatusError: BE API가 2xx가 아닌 상태 코드를 반환하면 발생한다.
            ValueError: 응답 JSON 구조가 예상 스키마와 다르면 발생한다.
            RuntimeError: API 응답 envelope의 ``status``/``code`` 값이 유효하지 않으면 발생한다.
        """
        request_payload: dict[str, object] = {
            "s3_key": s3_key,
            "upload_type": UPLOAD_TYPE_SUB,
        }
        response_payload = await self._request_json(
            method="POST",
            path="/api/v1/videos/upload-complete",
            headers=self._auth_headers(),
            json_payload=request_payload,
        )
        self._assert_envelope_ok(response_payload)

    async def notify_total_analysis_complete(
        self,
        *,
        total_analysis_id: UUID,
        payload: TotalAnalysisCompletePayload,
    ) -> None:
        """total 분석 완료 상태를 BE에 통보한다.

        간단 설명:
            전체 total 분석의 성공/실패 상태를 BE `complete` API로 전달한다.

        목적:
            BE가 total_analysis 상태를 최종 확정할 수 있도록 완료 이벤트를 동기화한다.

        Args:
            total_analysis_id: 완료 통보 대상 total 분석 ID.
            payload: 완료 상태와 진행률/오류 메시지를 담은 요청 본문 모델.

        Returns:
            None: 상태 통보 요청만 수행한다.

        Raises:
            httpx.HTTPStatusError: BE API가 2xx가 아닌 상태 코드를 반환하면 발생한다.
            ValueError: 응답 JSON 구조가 공통 envelope 형식이 아니면 발생한다.
            RuntimeError: API 응답 envelope의 `status/code` 검증에 실패하면 발생한다.
        """
        response_payload = await self._request_json(
            method="POST",
            path=f"/api/v1/analyses/total/{total_analysis_id}/complete",
            headers=self._auth_headers(),
            json_payload=payload.model_dump(),
        )
        self._assert_envelope_ok(response_payload)

    def _auth_headers(self) -> dict[str, str]:
        """AI 전용 인증 헤더를 생성한다.

        목적:
            모든 BE 호출에 일관된 ``X-AI-Key`` 인증 헤더를 부여한다.

        Args:
            없음.

        Returns:
            dict[str, str]: ``X-AI-Key``를 포함한 헤더 딕셔너리.

        Raises:
            없음.
        """
        return {"X-AI-Key": self._ai_api_key}

    def _build_url(self, path: str) -> str:
        """상대 경로를 BE 절대 URL로 결합한다.

        목적:
            API 경로를 요청 가능한 완전한 URL 문자열로 변환한다.

        Args:
            path: ``/api/...`` 형태의 상대 경로.

        Returns:
            str: base URL이 결합된 절대 URL.

        Raises:
            없음.
        """
        return f"{self._base_url}{path}"

    async def _request_json(
        self,
        *,
        method: str,
        path: str,
        headers: dict[str, str] | None = None,
        json_payload: dict[str, object] | None = None,
    ) -> dict[str, Any]:
        """HTTP 요청을 수행하고 JSON 객체 응답을 반환한다.

        목적:
            공통 요청/응답 처리 로직을 한곳으로 모아 API 호출 코드를 단순화한다.

        Args:
            method: HTTP 메서드 문자열.
            path: 요청할 API 상대 경로.
            headers: 요청 헤더 딕셔너리.
            json_payload: JSON 요청 본문.

        Returns:
            dict[str, Any]: JSON object 형태의 응답 envelope.

        Raises:
            httpx.HTTPStatusError: API 응답이 2xx가 아니면 발생한다.
            ValueError: 응답이 유효한 JSON object가 아니면 발생한다.
        """
        response = await self._client.request(
            method,
            self._build_url(path),
            headers=headers,
            json=json_payload,
        )
        response.raise_for_status()

        try:
            payload = response.json()
        except ValueError as exc:
            raise ValueError("API response is not valid JSON") from exc

        if not isinstance(payload, dict):
            raise ValueError("API response envelope must be a JSON object")
        return payload

    def _extract_data_dict(self, payload: dict[str, Any]) -> dict[str, Any]:
        """응답 envelope에서 ``data`` 객체를 추출한다.

        목적:
            status/code 검증을 통과한 payload에서 실제 데이터 영역만 안전하게 꺼낸다.

        Args:
            payload: API 응답 envelope 객체.

        Returns:
            dict[str, Any]: ``data`` 필드의 JSON object.

        Raises:
            RuntimeError: envelope의 ``status``/``code`` 값이 유효하지 않으면 발생한다.
            ValueError: ``data`` 필드가 JSON object가 아니면 발생한다.
        """
        self._assert_envelope_ok(payload)
        data = payload.get("data")
        if not isinstance(data, dict):
            raise ValueError("API response data must be a JSON object")
        return data

    def _assert_envelope_ok(self, payload: dict[str, Any]) -> None:
        """응답 envelope의 성공 상태를 검증한다.

        목적:
            BE 공통 응답 형식에서 성공 기준(``status=OK``, ``code=200``)을 강제한다.

        Args:
            payload: API 응답 envelope 객체.

        Returns:
            None: 검증만 수행한다.

        Raises:
            RuntimeError: ``status``가 ``OK``가 아니거나 ``code``가 ``200``이 아니면 발생한다.
        """
        if payload.get("status") != "OK":
            raise RuntimeError(f"API status is not OK: {payload.get('status')}")
        if payload.get("code") != 200:
            raise RuntimeError(f"API code is not 200: {payload.get('code')}")
