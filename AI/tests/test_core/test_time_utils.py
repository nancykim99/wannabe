from __future__ import annotations

import pytest

from ai.core import time_utils


def test_elapsed_ms_returns_expected_milliseconds(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time_utils.time, "perf_counter", lambda: 105.0)

    assert time_utils.elapsed_ms(100.0) == pytest.approx(5000.0)


def test_elapsed_ms_preserves_fractional_milliseconds(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time_utils.time, "perf_counter", lambda: 200.012345)

    assert time_utils.elapsed_ms(200.0) == pytest.approx(12.345)
