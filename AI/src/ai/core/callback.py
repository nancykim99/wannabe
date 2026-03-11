from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx

from ai.core.config import get_settings
from ai.core.logging import get_logger

logger = get_logger(__name__)


def _build_headers(headers: dict[str, str] | None = None) -> dict[str, str] | None:
    """Return callback headers with the configured AI API key."""
    settings = get_settings()
    merged_headers: dict[str, str] = {}

    if settings.ai_api_key:
        merged_headers["X-API-Key"] = settings.ai_api_key

    if headers:
        merged_headers.update(headers)

    return merged_headers or None


async def send_callback_async(
    callback_url: str,
    payload: dict[str, Any],
    *,
    headers: dict[str, str] | None = None,
    timeout: int | None = None,
    max_retries: int | None = None,
) -> bool:
    """POST *payload* to *callback_url* with simple retry and exponential back-off."""
    settings = get_settings()
    timeout = timeout or settings.callback_timeout
    max_retries = max_retries or settings.callback_max_retries
    request_headers = _build_headers(headers)

    async with httpx.AsyncClient(timeout=timeout) as client:
        for attempt in range(1, max_retries + 1):
            try:
                resp = await client.post(callback_url, json=payload, headers=request_headers)
                resp.raise_for_status()
                logger.info(
                    "Callback succeeded: url=%s status=%s attempt=%d",
                    callback_url,
                    resp.status_code,
                    attempt,
                )
                return True
            except httpx.HTTPError as exc:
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
) -> bool:
    """Synchronous wrapper around :func:`send_callback_async`."""
    settings = get_settings()
    timeout = timeout or settings.callback_timeout
    max_retries = max_retries or settings.callback_max_retries
    request_headers = _build_headers(headers)

    for attempt in range(1, max_retries + 1):
        try:
            resp = httpx.post(
                callback_url,
                json=payload,
                headers=request_headers,
                timeout=timeout,
            )
            resp.raise_for_status()
            logger.info(
                "Callback succeeded: url=%s status=%s attempt=%d",
                callback_url,
                resp.status_code,
                attempt,
            )
            return True
        except httpx.HTTPError as exc:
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

    logger.error(
        "Callback exhausted all retries: url=%s retries=%d",
        callback_url,
        max_retries,
    )
    return False
