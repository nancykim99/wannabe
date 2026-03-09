"""HTTP callback client for notifying Spring Boot upon task completion."""

from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx

from ai.core.config import get_settings
from ai.core.logging import get_logger

logger = get_logger(__name__)


async def send_callback_async(
    callback_url: str,
    payload: dict[str, Any],
    *,
    timeout: int | None = None,
    max_retries: int | None = None,
) -> bool:
    """POST *payload* to *callback_url* with simple retry & exponential back-off.

    Returns ``True`` on success, ``False`` after all retries are exhausted.
    """
    settings = get_settings()
    timeout = timeout or settings.callback_timeout
    max_retries = max_retries or settings.callback_max_retries

    async with httpx.AsyncClient(timeout=timeout) as client:
        for attempt in range(1, max_retries + 1):
            try:
                resp = await client.post(callback_url, json=payload)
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
                    "Callback failed (attempt %d/%d): url=%s error=%s — retrying in %ds",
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
    timeout: int | None = None,
    max_retries: int | None = None,
) -> bool:
    """Synchronous wrapper around :func:`send_callback_async`.

    Suitable for use inside Docker workers (no running event loop).
    """
    settings = get_settings()
    timeout = timeout or settings.callback_timeout
    max_retries = max_retries or settings.callback_max_retries

    for attempt in range(1, max_retries + 1):
        try:
            resp = httpx.post(callback_url, json=payload, timeout=timeout)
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
                "Callback failed (attempt %d/%d): url=%s error=%s — retrying in %ds",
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
