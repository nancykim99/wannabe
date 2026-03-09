"""Structured logger factory.

* **dev** — coloured console output (human-readable).
* **prod** — JSON-line format (machine-parseable, e.g. for ELK / Loki).
"""

from __future__ import annotations

import json
import logging
import sys


class _JsonFormatter(logging.Formatter):
    """Minimal JSON-line formatter for production logs."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        if record.exc_info and record.exc_info[0] is not None:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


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
