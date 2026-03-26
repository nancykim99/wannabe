from __future__ import annotations

import time


def elapsed_ms(start_time: float) -> float:
    """Return milliseconds elapsed since the given perf_counter start time."""
    return (time.perf_counter() - start_time) * 1000.0
