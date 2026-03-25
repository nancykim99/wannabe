from __future__ import annotations

import asyncio
from collections.abc import Iterator
from types import TracebackType
from typing import Any
from uuid import UUID

import pytest

from ai.apps.serve_pose.schemas import ClipUploadForm, TotalAnalysisCompletePayload
from ai.apps.serve_pose.upload_client import CompletedPart, ServePoseUploadClient
from ai.core.config import get_settings


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> Iterator[None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


class _FakeResponse:
    def __init__(
        self,
        *,
        status_code: int = 200,
        body: dict[str, object] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self._body = body or {}
        self.headers = headers or {}

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"http error: {self.status_code}")

    def json(self) -> dict[str, object]:
        return self._body


def test_start_multipart_sends_ai_key_header_and_expected_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}

    class FakeAsyncClient:
        def __init__(self, *, timeout: int) -> None:
            captured["timeout"] = timeout

        async def __aenter__(self) -> FakeAsyncClient:
            return self

        async def __aexit__(
            self,
            exc_type: type[BaseException] | None,
            exc: BaseException | None,
            tb: TracebackType | None,
        ) -> None:
            return None

        async def request(
            self,
            method: str,
            url: str,
            *,
            headers: dict[str, str] | None = None,
            json: dict[str, object] | None = None,
        ) -> _FakeResponse:
            captured["method"] = method
            captured["url"] = url
            captured["headers"] = headers
            captured["json"] = json
            return _FakeResponse(
                body={
                    "status": "OK",
                    "code": 200,
                    "message": "ok",
                    "data": {
                        "analysis_id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
                        "bucket": "sub",
                        "s3_key": "sub/total/sub/clip_best1.mp4",
                        "upload_id": "upload-id-1",
                        "parts": [{"part_number": 1, "upload_url": "http://upload-part/1"}],
                    },
                }
            )

        async def aclose(self) -> None:
            captured["closed"] = True

    monkeypatch.setattr("ai.apps.serve_pose.upload_client.httpx.AsyncClient", FakeAsyncClient)

    client = ServePoseUploadClient(base_url="http://be-server:8080", ai_api_key="test-ai-key")
    form = ClipUploadForm(
        file_name="clip_best1.mp4",
        part_count=1,
    )
    result = asyncio.run(
        client.start_multipart(
            form,
            total_analysis_id=UUID("8f2a1b3c-e29b-41d4-a716-446655440000"),
        )
    )

    assert captured["method"] == "POST"
    assert captured["url"] == "http://be-server:8080/api/v1/videos/multipart/start"
    assert captured["headers"] == {"X-AI-Key": "test-ai-key"}
    assert captured["json"] == {
        "file_name": "clip_best1.mp4",
        "total_analysis_id": "8f2a1b3c-e29b-41d4-a716-446655440000",
        "part_count": 1,
    }
    assert result.bucket == "sub"
    assert result.upload_id == "upload-id-1"
    asyncio.run(client.aclose())
    assert captured["closed"] is True


def test_notify_upload_complete_sends_sub_upload_type(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}

    class FakeAsyncClient:
        def __init__(self, *, timeout: int) -> None:
            captured["timeout"] = timeout

        async def __aenter__(self) -> FakeAsyncClient:
            return self

        async def __aexit__(
            self,
            exc_type: type[BaseException] | None,
            exc: BaseException | None,
            tb: TracebackType | None,
        ) -> None:
            return None

        async def request(
            self,
            method: str,
            url: str,
            *,
            headers: dict[str, str] | None = None,
            json: dict[str, object] | None = None,
        ) -> _FakeResponse:
            captured["method"] = method
            captured["url"] = url
            captured["headers"] = headers
            captured["json"] = json
            return _FakeResponse(
                body={
                    "status": "OK",
                    "code": 200,
                    "message": "ok",
                    "data": {"analysis_id": "ignored"},
                }
            )

        async def aclose(self) -> None:
            captured["closed"] = True

    monkeypatch.setattr("ai.apps.serve_pose.upload_client.httpx.AsyncClient", FakeAsyncClient)

    client = ServePoseUploadClient(base_url="http://be-server:8080", ai_api_key="test-ai-key")
    asyncio.run(client.notify_upload_complete(s3_key="sub/total/sub/clip_best1.mp4"))

    assert captured["method"] == "POST"
    assert captured["url"] == "http://be-server:8080/api/v1/videos/upload-complete"
    assert captured["headers"] == {"X-AI-Key": "test-ai-key"}
    assert captured["json"] == {
        "s3_key": "sub/total/sub/clip_best1.mp4",
        "upload_type": "SUB",
    }
    asyncio.run(client.aclose())
    assert captured["closed"] is True


def test_put_part_returns_quoted_etag_when_header_is_unquoted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeAsyncClient:
        def __init__(self, *, timeout: int) -> None:
            self.timeout = timeout

        async def __aenter__(self) -> FakeAsyncClient:
            return self

        async def __aexit__(
            self,
            exc_type: type[BaseException] | None,
            exc: BaseException | None,
            tb: TracebackType | None,
        ) -> None:
            return None

        async def put(self, url: str, *, content: bytes) -> _FakeResponse:
            return _FakeResponse(headers={"ETag": "d8e8fca2dc0f896fd7cb4cb0031ba249"})

        async def aclose(self) -> None:
            return None

    monkeypatch.setattr("ai.apps.serve_pose.upload_client.httpx.AsyncClient", FakeAsyncClient)

    client = ServePoseUploadClient(base_url="http://be-server:8080", ai_api_key="test-ai-key")
    e_tag = asyncio.run(client.put_part("http://upload-part/1", b"chunk"))
    assert e_tag == '"d8e8fca2dc0f896fd7cb4cb0031ba249"'
    asyncio.run(client.aclose())


def test_put_part_reuses_single_async_client_instance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, int] = {"init_calls": 0, "put_calls": 0, "close_calls": 0}

    class FakeAsyncClient:
        def __init__(self, *, timeout: int) -> None:
            del timeout
            captured["init_calls"] += 1

        async def put(self, url: str, *, content: bytes) -> _FakeResponse:
            del url
            del content
            captured["put_calls"] += 1
            return _FakeResponse(headers={"ETag": "etag-value"})

        async def aclose(self) -> None:
            captured["close_calls"] += 1

    monkeypatch.setattr("ai.apps.serve_pose.upload_client.httpx.AsyncClient", FakeAsyncClient)

    client = ServePoseUploadClient(base_url="http://be-server:8080", ai_api_key="test-ai-key")

    async def _run() -> None:
        await client.put_part("http://upload-part/1", b"chunk-1")
        await client.put_part("http://upload-part/2", b"chunk-2")
        await client.aclose()

    asyncio.run(_run())

    assert captured["init_calls"] == 1
    assert captured["put_calls"] == 2
    assert captured["close_calls"] == 1


def test_completed_part_requires_quoted_etag() -> None:
    with pytest.raises(ValueError, match="must include surrounding double quotes"):
        CompletedPart(part_number=1, e_tag="d8e8fca2dc0f896fd7cb4cb0031ba249")


def test_notify_total_analysis_complete_sends_expected_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}

    class FakeAsyncClient:
        def __init__(self, *, timeout: int) -> None:
            captured["timeout"] = timeout

        async def request(
            self,
            method: str,
            url: str,
            *,
            headers: dict[str, str] | None = None,
            json: dict[str, object] | None = None,
        ) -> _FakeResponse:
            captured["method"] = method
            captured["url"] = url
            captured["headers"] = headers
            captured["json"] = json
            return _FakeResponse(
                body={
                    "status": "OK",
                    "code": 200,
                    "message": "ok",
                    "data": None,
                }
            )

        async def aclose(self) -> None:
            captured["closed"] = True

    monkeypatch.setattr("ai.apps.serve_pose.upload_client.httpx.AsyncClient", FakeAsyncClient)

    client = ServePoseUploadClient(base_url="http://be-server:8080", ai_api_key="test-ai-key")
    asyncio.run(
        client.notify_total_analysis_complete(
            total_analysis_id=UUID("8f2a1b3c-e29b-41d4-a716-446655440000"),
            payload=TotalAnalysisCompletePayload.success(),
        )
    )

    assert captured["method"] == "POST"
    assert (
        captured["url"]
        == "http://be-server:8080/api/v1/analyses/total/8f2a1b3c-e29b-41d4-a716-446655440000/complete"
    )
    assert captured["headers"] == {"X-AI-Key": "test-ai-key"}
    assert captured["json"] == {
        "status": "SUCCEEDED",
        "progress_pct": 100,
        "error_message": None,
    }
    asyncio.run(client.aclose())
    assert captured["closed"] is True
