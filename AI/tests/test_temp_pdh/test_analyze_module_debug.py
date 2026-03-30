from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

run_analysis = importlib.import_module("temp_pdh.analyze_module").run_analysis


def _make_frame(offset: float = 0.0, *, with_visibility: bool = True) -> list[dict[str, Any]]:
    frame: list[dict[str, Any]] = []
    for idx in range(33):
        point: dict[str, Any] = {
            "id": idx,
            "x": 0.01 * idx + offset,
            "y": 0.02 * idx + offset,
            "z": 0.001 * idx,
        }
        if with_visibility:
            point["visibility"] = 1.0
        frame.append(point)

    # joints used by math_utils.extract_key_angles
    frame[12].update({"x": 0.25 + offset, "y": 0.25, "z": 0.0})
    frame[14].update({"x": 0.35 + offset, "y": 0.45, "z": 0.0})
    frame[16].update({"x": 0.55 + offset, "y": 0.35, "z": 0.0})
    frame[24].update({"x": 0.30 + offset, "y": 0.60, "z": 0.0})
    frame[26].update({"x": 0.38 + offset, "y": 0.75, "z": 0.0})
    frame[28].update({"x": 0.46 + offset, "y": 0.92, "z": 0.0})
    frame[23].update({"x": 0.20 + offset, "y": 0.60, "z": 0.0})
    frame[25].update({"x": 0.18 + offset, "y": 0.75, "z": 0.0})
    frame[27].update({"x": 0.16 + offset, "y": 0.92, "z": 0.0})
    return frame


def _identity_path(length: int) -> list[tuple[int, int]]:
    return [(i, i) for i in range(length)]


def test_run_analysis_returns_empty_report_for_empty_path() -> None:
    report = run_analysis(
        ref_poses=[_make_frame()],
        user_poses=[_make_frame(0.01)],
        path=[],
    )
    assert report == {}


def test_run_analysis_returns_expected_sections() -> None:
    ref_poses = [_make_frame(0.00), _make_frame(0.01), _make_frame(0.02), _make_frame(0.03)]
    user_poses = [_make_frame(0.00), _make_frame(0.02), _make_frame(0.03), _make_frame(0.04)]
    report = run_analysis(
        ref_poses=ref_poses,
        user_poses=user_poses,
        path=_identity_path(4),
    )

    assert set(report.keys()) == {
        "Overall",
        "Phase 1 (Toss)",
        "Phase 2 (Contact)",
        "Phase 3 (Follow)",
    }
    assert isinstance(report["Overall"]["similarity"]["overall"], float)


def test_run_analysis_maps_phase_info_keys() -> None:
    ref_poses = [_make_frame(0.00), _make_frame(0.01), _make_frame(0.02), _make_frame(0.03)]
    user_poses = [_make_frame(0.00), _make_frame(0.02), _make_frame(0.03), _make_frame(0.04)]
    report = run_analysis(
        ref_poses=ref_poses,
        user_poses=user_poses,
        path=_identity_path(4),
        phase_info={
            "toss": {"start_ms": 0, "end_ms": 33},
            "backswing": {"start_ms": 34, "end_ms": 66},
            "finish": {"start_ms": 67, "end_ms": 120},
        },
        fps=30.0,
    )

    assert "Phase 1 (Toss)" in report
    assert "Phase 2 (Contact)" in report
    assert "Phase 3 (Follow)" in report
    assert "toss" not in report


def test_run_analysis_accepts_frames_without_visibility_field() -> None:
    ref_poses = [_make_frame(with_visibility=False) for _ in range(3)]
    user_poses = [_make_frame(0.01, with_visibility=False) for _ in range(3)]
    report = run_analysis(
        ref_poses=ref_poses,
        user_poses=user_poses,
        path=_identity_path(3),
    )
    assert "Overall" in report
