from __future__ import annotations

import asyncio
import time
from collections.abc import Callable
from typing import Any

import httpx

from ai.core.config import get_settings
from ai.core.logging import get_logger

logger = get_logger(__name__)

ResponseValidator = Callable[[httpx.Response], bool]


class _CallbackResponseValidationError(RuntimeError):
    """콜백 응답 본문 검증 실패를 나타낸다."""


def _build_headers(
    headers: dict[str, str] | None = None,
    *,
    api_key_header_name: str = "X-API-Key",
) -> dict[str, str] | None:
    """설정된 AI API 키를 지정된 헤더 이름으로 병합한다."""
    settings = get_settings()
    merged_headers: dict[str, str] = {}

    if settings.ai_api_key and api_key_header_name:
        merged_headers[api_key_header_name] = settings.ai_api_key

    if headers:
        merged_headers.update(headers)

    return merged_headers or None


def _should_retry_http_error(exc: httpx.HTTPError, *, retry_on_client_errors: bool) -> bool:
    """HTTP 오류 상태코드를 기준으로 재시도 여부를 결정한다."""
    if retry_on_client_errors:
        return True

    if isinstance(exc, httpx.HTTPStatusError):
        status_code = exc.response.status_code
        if 400 <= status_code < 500:
            return False

    return True


def _run_response_validator(
    response: httpx.Response,
    response_validator: ResponseValidator | None,
) -> None:
    """응답 본문 검증 함수를 실행하고 실패 시 예외를 발생시킨다."""
    if response_validator is None:
        return

    try:
        is_valid = response_validator(response)
    except Exception as exc:
        raise _CallbackResponseValidationError(
            "Callback response validator raised an exception",
        ) from exc

    if not is_valid:
        raise _CallbackResponseValidationError("Callback response body is invalid")


async def send_callback_async(
    callback_url: str,
    payload: dict[str, Any],
    *,
    headers: dict[str, str] | None = None,
    timeout: int | None = None,
    max_retries: int | None = None,
    api_key_header_name: str = "X-API-Key",
    retry_on_client_errors: bool = True,
    response_validator: ResponseValidator | None = None,
) -> bool:
    """콜백을 비동기로 전송하고 재시도 규칙에 따라 성공 여부를 반환한다."""
    settings = get_settings()
    timeout = timeout or settings.callback_timeout
    max_retries = max_retries or settings.callback_max_retries
    request_headers = _build_headers(
        headers,
        api_key_header_name=api_key_header_name,
    )

    async with httpx.AsyncClient(timeout=timeout) as client:
        for attempt in range(1, max_retries + 1):
            try:
                resp = await client.post(callback_url, json=payload, headers=request_headers)
                resp.raise_for_status()
                _run_response_validator(resp, response_validator)
                logger.info(
                    "Callback succeeded: url=%s status=%s attempt=%d",
                    callback_url,
                    resp.status_code,
                    attempt,
                )
                return True
            except httpx.HTTPError as exc:
                if not _should_retry_http_error(
                    exc,
                    retry_on_client_errors=retry_on_client_errors,
                ):
                    logger.error(
                        "Callback failed without retry due to client error: url=%s error=%s",
                        callback_url,
                        exc,
                    )
                    return False

                if attempt == max_retries:
                    break
                wait = 2 ** (attempt - 1)
                logger.warning(
                    "Callback failed (attempt %d/%d): url=%s error=%s - retrying in %ds",
                    attempt,
                    max_retries,
                    callback_url,
                    exc,
                    wait,
                )
                await asyncio.sleep(wait)
            except _CallbackResponseValidationError as exc:
                if attempt == max_retries:
                    break
                wait = 2 ** (attempt - 1)
                logger.warning(
                    "Callback response validation failed (attempt %d/%d): url=%s error=%s - "
                    "retrying in %ds",
                    attempt,
                    max_retries,
                    callback_url,
                    exc,
                    wait,
                )
                await asyncio.sleep(wait)

    logger.error(
        "Callback exhausted all retries: url=%s retries=%d",
        callback_url,
        max_retries,
    )
    return False


def send_callback(
    callback_url: str,
    payload: dict[str, Any],
    *,
    headers: dict[str, str] | None = None,
    timeout: int | None = None,
    max_retries: int | None = None,
    api_key_header_name: str = "X-API-Key",
    retry_on_client_errors: bool = True,
    response_validator: ResponseValidator | None = None,
) -> bool:
    """콜백을 동기로 전송하고 재시도 규칙에 따라 성공 여부를 반환한다."""
    settings = get_settings()
    timeout = timeout or settings.callback_timeout
    max_retries = max_retries or settings.callback_max_retries
    request_headers = _build_headers(
        headers,
        api_key_header_name=api_key_header_name,
    )

    for attempt in range(1, max_retries + 1):
        try:
            resp = httpx.post(
                callback_url,
                json=payload,
                headers=request_headers,
                timeout=timeout,
            )
            resp.raise_for_status()
            _run_response_validator(resp, response_validator)
            logger.info(
                "Callback succeeded: url=%s status=%s attempt=%d",
                callback_url,
                resp.status_code,
                attempt,
            )
            return True
        except httpx.HTTPError as exc:
            if not _should_retry_http_error(
                exc,
                retry_on_client_errors=retry_on_client_errors,
            ):
                logger.error(
                    "Callback failed without retry due to client error: url=%s error=%s",
                    callback_url,
                    exc,
                )
                return False

            if attempt == max_retries:
                break
            wait = 2 ** (attempt - 1)
            logger.warning(
                "Callback failed (attempt %d/%d): url=%s error=%s - retrying in %ds",
                attempt,
                max_retries,
                callback_url,
                exc,
                wait,
            )
            time.sleep(wait)
        except _CallbackResponseValidationError as exc:
            if attempt == max_retries:
                break
            wait = 2 ** (attempt - 1)
            logger.warning(
                "Callback response validation failed (attempt %d/%d): url=%s error=%s - "
                "retrying in %ds",
                attempt,
                max_retries,
                callback_url,
                exc,
                wait,
            )
            time.sleep(wait)

    logger.error(
        "Callback exhausted all retries: url=%s retries=%d",
        callback_url,
        max_retries,
    )
    return False
