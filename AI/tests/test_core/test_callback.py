"""ai.core.callback 테스트."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from types import TracebackType

import httpx
import pytest

from ai.core import callback
from ai.core.config import get_settings

Payload = dict[str, object]


@pytest.fixture(autouse=True)
def clear_settings_cache(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """환경변수 기반 설정 캐시를 테스트마다 초기화한다."""
    get_settings.cache_clear()
    monkeypatch.setenv("AI_API_KEY", "test-ai-key")
    yield
    get_settings.cache_clear()


class _FakeResponse:
    def __init__(self, status_code: int = 200, body: Payload | None = None) -> None:
        self.status_code = status_code
        self._body = body or {}

    def raise_for_status(self) -> None:
        if self.status_code < 400:
            return
        request = httpx.Request("POST", "http://localhost:8080/callback")
        response = httpx.Response(self.status_code, request=request, json=self._body)
        raise httpx.HTTPStatusError(
            f"status error: {self.status_code}",
            request=request,
            response=response,
        )

    def json(self) -> Payload:
        return self._body


def _make_http_status_error(status_code: int) -> httpx.HTTPStatusError:
    request = httpx.Request("POST", "http://localhost:8080/callback")
    response = httpx.Response(status_code, request=request)
    return httpx.HTTPStatusError(
        f"status error: {status_code}",
        request=request,
        response=response,
    )


def test_send_callback_async_includes_api_key_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """비동기 콜백은 기본 헤더명(X-API-Key)으로 API 키를 포함해야 한다."""
    captured: Payload = {}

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

        async def post(
            self,
            url: str,
            *,
            json: Payload,
            headers: dict[str, str] | None = None,
        ) -> _FakeResponse:
            captured["url"] = url
            captured["json"] = json
            captured["headers"] = headers
            return _FakeResponse()

    monkeypatch.setattr(callback.httpx, "AsyncClient", FakeAsyncClient)

    result = asyncio.run(
        callback.send_callback_async(
            "http://localhost:8080/api/v1/analyses/1/complete",
            {"status": "SUCCEEDED", "result_json": {}},
        )
    )

    assert result is True
    assert captured["headers"] == {"X-API-Key": "test-ai-key"}


def test_send_callback_async_supports_custom_api_key_header_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """비동기 콜백은 헤더명을 호출부에서 변경할 수 있어야 한다."""
    captured: Payload = {}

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

        async def post(
            self,
            url: str,
            *,
            json: Payload,
            headers: dict[str, str] | None = None,
        ) -> _FakeResponse:
            captured["headers"] = headers
            return _FakeResponse()

    monkeypatch.setattr(callback.httpx, "AsyncClient", FakeAsyncClient)

    result = asyncio.run(
        callback.send_callback_async(
            "http://localhost:8080/api/v1/analyses/1/complete",
            {"status": "SUCCEEDED", "result_json": {}},
            api_key_header_name="X-AI-Key",
        )
    )

    assert result is True
    assert captured["headers"] == {"X-AI-Key": "test-ai-key"}


def test_send_callback_async_retries_until_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """비동기 콜백은 네트워크 오류에서 성공할 때까지 재시도해야 한다."""
    attempts = {"count": 0}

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

        async def post(
            self,
            url: str,
            *,
            json: Payload,
            headers: dict[str, str] | None = None,
        ) -> _FakeResponse:
            attempts["count"] += 1
            if attempts["count"] < 3:
                raise httpx.ConnectError("temporary failure")
            return _FakeResponse()

    async def fake_sleep(delay: int) -> None:
        return None

    monkeypatch.setattr(callback.httpx, "AsyncClient", FakeAsyncClient)
    monkeypatch.setattr(callback.asyncio, "sleep", fake_sleep)

    result = asyncio.run(
        callback.send_callback_async(
            "http://localhost:8080/api/v1/analyses/1/complete",
            {"status": "FAILED", "error_message": "boom"},
            max_retries=3,
        )
    )

    assert result is True
    assert attempts["count"] == 3


def test_send_callback_async_stops_on_4xx_when_retry_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """4xx 오류는 재시도 비활성화 시 즉시 중단해야 한다."""
    attempts = {"count": 0}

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

        async def post(
            self,
            url: str,
            *,
            json: Payload,
            headers: dict[str, str] | None = None,
        ) -> _FakeResponse:
            attempts["count"] += 1
            raise _make_http_status_error(400)

    async def fail_sleep(delay: int) -> None:
        raise AssertionError("sleep should not be called for non-retryable 4xx")

    monkeypatch.setattr(callback.httpx, "AsyncClient", FakeAsyncClient)
    monkeypatch.setattr(callback.asyncio, "sleep", fail_sleep)

    result = asyncio.run(
        callback.send_callback_async(
            "http://localhost:8080/api/v1/analyses/1/complete",
            {"status": "FAILED", "error_message": "boom"},
            max_retries=3,
            retry_on_client_errors=False,
        )
    )

    assert result is False
    assert attempts["count"] == 1


def test_send_callback_async_retries_on_5xx_when_retry_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """5xx 오류는 재시도 비활성화 설정에서도 재시도해야 한다."""
    attempts = {"count": 0}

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

        async def post(
            self,
            url: str,
            *,
            json: Payload,
            headers: dict[str, str] | None = None,
        ) -> _FakeResponse:
            attempts["count"] += 1
            if attempts["count"] < 3:
                raise _make_http_status_error(503)
            return _FakeResponse()

    async def fake_sleep(delay: int) -> None:
        return None

    monkeypatch.setattr(callback.httpx, "AsyncClient", FakeAsyncClient)
    monkeypatch.setattr(callback.asyncio, "sleep", fake_sleep)

    result = asyncio.run(
        callback.send_callback_async(
            "http://localhost:8080/api/v1/analyses/1/complete",
            {"status": "FAILED", "error_message": "boom"},
            max_retries=3,
            retry_on_client_errors=False,
        )
    )

    assert result is True
    assert attempts["count"] == 3


def test_send_callback_async_fails_when_response_validator_never_passes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """응답 본문 검증이 계속 실패하면 재시도 후 실패를 반환해야 한다."""
    attempts = {"count": 0}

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

        async def post(
            self,
            url: str,
            *,
            json: Payload,
            headers: dict[str, str] | None = None,
        ) -> _FakeResponse:
            attempts["count"] += 1
            return _FakeResponse(body={"status": "OK", "code": 200, "data": None})

    async def fake_sleep(delay: int) -> None:
        return None

    monkeypatch.setattr(callback.httpx, "AsyncClient", FakeAsyncClient)
    monkeypatch.setattr(callback.asyncio, "sleep", fake_sleep)

    result = asyncio.run(
        callback.send_callback_async(
            "http://localhost:8080/api/v1/analyses/1/complete",
            {"status": "SUCCEEDED", "result_json": {}},
            max_retries=2,
            response_validator=lambda response: bool(response.json().get("data")),
        )
    )

    assert result is False
    assert attempts["count"] == 2


def test_send_callback_includes_api_key_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """동기 콜백은 기본 헤더명(X-API-Key)으로 API 키를 포함해야 한다."""
    captured: Payload = {}

    def fake_post(
        url: str,
        *,
        json: Payload,
        headers: dict[str, str] | None = None,
        timeout: int,
    ) -> _FakeResponse:
        captured["url"] = url
        captured["json"] = json
        captured["headers"] = headers
        captured["timeout"] = timeout
        return _FakeResponse()

    monkeypatch.setattr(callback.httpx, "post", fake_post)

    result = callback.send_callback(
        "http://localhost:8080/api/v1/analyses/1/complete",
        {"status": "SUCCEEDED", "result_json": {}},
    )

    assert result is True
    assert captured["headers"] == {"X-API-Key": "test-ai-key"}


def test_send_callback_retries_until_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """동기 콜백은 네트워크 오류에서 성공할 때까지 재시도해야 한다."""
    attempts = {"count": 0}

    def fake_post(
        url: str,
        *,
        json: Payload,
        headers: dict[str, str] | None = None,
        timeout: int,
    ) -> _FakeResponse:
        attempts["count"] += 1
        if attempts["count"] < 2:
            raise httpx.ConnectError("temporary failure")
        return _FakeResponse()

    monkeypatch.setattr(callback.httpx, "post", fake_post)
    monkeypatch.setattr(callback.time, "sleep", lambda delay: None)

    result = callback.send_callback(
        "http://localhost:8080/api/v1/analyses/1/complete",
        {"status": "FAILED", "error_message": "boom"},
        max_retries=2,
    )

    assert result is True
    assert attempts["count"] == 2
