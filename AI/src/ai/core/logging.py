"""Structured logger factory.

* **dev** — coloured console output (human-readable).
* **prod** — JSON-line format (machine-parseable, e.g. for ELK / Loki).
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class _JsonFormatter(logging.Formatter):
    """Readable JSON-line formatter for production logs."""

    _RESERVED_KEYS = frozenset(logging.makeLogRecord({}).__dict__.keys())

    def formatTime(  # noqa: N802 - follows logging.Formatter API.
        self,
        record: logging.LogRecord,
        datefmt: str | None = None,
    ) -> str:
        del datefmt
        timestamp = datetime.fromtimestamp(record.created, tz=UTC).astimezone()
        return timestamp.isoformat(timespec="milliseconds")

    def _to_jsonable(self, value: Any) -> Any:
        if value is None or isinstance(value, (str, int, float, bool)):
            return value
        if isinstance(value, Path):
            return value.as_posix()
        if isinstance(value, dict):
            return {str(key): self._to_jsonable(item) for key, item in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [self._to_jsonable(item) for item in value]
        return repr(value)

    def _collect_context(self, record: logging.LogRecord) -> dict[str, Any]:
        context: dict[str, Any] = {}
        for key, value in record.__dict__.items():
            if key in self._RESERVED_KEYS or key.startswith("_"):
                continue
            context[key] = self._to_jsonable(value)
        return context

    def format(self, record: logging.LogRecord) -> str:
        message: Any
        if isinstance(record.msg, dict) and not record.args:
            message = self._to_jsonable(record.msg)
        else:
            message = record.getMessage()

        payload = {
            "ts": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "msg": message,
            "source": {
                "module": record.module,
                "func": record.funcName,
                "line": record.lineno,
            },
            "process": {
                "id": record.process,
                "name": record.processName,
            },
            "thread": {
                "id": record.thread,
                "name": record.threadName,
            },
        }
        context = self._collect_context(record)
        if context:
            payload["ctx"] = context
        if record.exc_info and record.exc_info[0] is not None:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, separators=(",", ": "))


class _LoggingConfigurator:
    """Encapsulates one-time root logger configuration."""

    _configured: bool = False

    @classmethod
    def setup(cls, level: str = "INFO", *, json_output: bool = False) -> None:
        """Configure the root logger once."""
        if cls._configured:
            return

        handler = logging.StreamHandler(sys.stdout)
        if json_output:
            handler.setFormatter(_JsonFormatter())
        else:
            handler.setFormatter(
                logging.Formatter(
                    fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                    datefmt="%Y-%m-%d %H:%M:%S",
                )
            )

        root = logging.getLogger()
        root.setLevel(getattr(logging, level.upper(), logging.INFO))
        root.addHandler(handler)
        cls._configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a named logger, initialising the root logger on first call."""
    from ai.core.config import get_settings

    settings = get_settings()
    _LoggingConfigurator.setup(
        level=settings.log_level,
        json_output=settings.app_env == "prod",
    )
    return logging.getLogger(name)
