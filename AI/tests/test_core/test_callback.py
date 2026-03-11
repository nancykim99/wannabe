"""Tests for ai.core.callback."""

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
    """Ensure environment-backed settings are refreshed per test."""
    get_settings.cache_clear()
    monkeypatch.setenv("AI_API_KEY", "test-ai-key")
    yield
    get_settings.cache_clear()


class _FakeResponse:
    def __init__(self, status_code: int = 200) -> None:
        self.status_code = status_code

    def raise_for_status(self) -> None:
        return None


def test_send_callback_async_includes_api_key_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Async callback requests should include the configured API key."""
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
            {"status": "SUCCEEDED", "progress_pct": 100, "result_json": {}},
        )
    )

    assert result is True
    assert captured["headers"] == {"X-API-Key": "test-ai-key"}


def test_send_callback_async_retries_until_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Async callback retries should stop immediately after a success."""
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


def test_send_callback_includes_api_key_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Sync callback requests should include the configured API key."""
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
        {"status": "SUCCEEDED", "progress_pct": 100, "result_json": {}},
    )

    assert result is True
    assert captured["headers"] == {"X-API-Key": "test-ai-key"}


def test_send_callback_retries_until_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Sync callback retries should stop once a request succeeds."""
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
