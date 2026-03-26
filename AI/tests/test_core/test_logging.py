from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Any

from ai.core.logging import _JsonFormatter


def _make_record(
    *,
    msg: Any,
    args: tuple[Any, ...] = (),
    extra: dict[str, Any] | None = None,
    exc_info: tuple[type[BaseException], BaseException, Any] | None = None,
) -> logging.LogRecord:
    logger = logging.getLogger("tests.logging")
    return logger.makeRecord(
        "tests.logging",
        logging.INFO,
        fn=__file__,
        lno=42,
        msg=msg,
        args=args,
        exc_info=exc_info,
        func="unit_test",
        extra=extra,
    )


def test_json_formatter_includes_core_fields_and_context() -> None:
    formatter = _JsonFormatter()
    record = _make_record(
        msg="serve-pose %s",
        args=("ok",),
        extra={
            "analysis_id": "a-123",
            "workspace": Path("data/serve_pose"),
        },
    )

    payload = json.loads(formatter.format(record))

    assert payload["level"] == "INFO"
    assert payload["logger"] == "tests.logging"
    assert payload["msg"] == "serve-pose ok"
    assert "source" in payload
    assert payload["source"]["func"] == "unit_test"
    assert payload["source"]["line"] == 42
    assert "process" in payload
    assert "thread" in payload
    assert payload["ctx"]["analysis_id"] == "a-123"
    assert payload["ctx"]["workspace"] == "data/serve_pose"


def test_json_formatter_supports_dict_message_without_stringifying() -> None:
    formatter = _JsonFormatter()
    record = _make_record(
        msg={"stage": "detect_serve", "status": "ok", "duration_ms": 1234},
    )

    payload = json.loads(formatter.format(record))

    assert payload["msg"] == {
        "stage": "detect_serve",
        "status": "ok",
        "duration_ms": 1234,
    }


def test_json_formatter_includes_exception_trace() -> None:
    formatter = _JsonFormatter()
    try:
        raise ValueError("boom")
    except ValueError:
        record = _make_record(msg="failed", exc_info=sys.exc_info())

    payload = json.loads(formatter.format(record))

    assert payload["msg"] == "failed"
    assert "exc" in payload
    assert "ValueError: boom" in payload["exc"]


def test_json_formatter_falls_back_to_repr_for_unserializable_context() -> None:
    formatter = _JsonFormatter()
    record = _make_record(
        msg="obj",
        extra={"obj": object()},
    )

    payload = json.loads(formatter.format(record))

    assert payload["ctx"]["obj"].startswith("<object object at")
