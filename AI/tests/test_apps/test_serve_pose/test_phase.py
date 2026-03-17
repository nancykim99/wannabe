"""Tests for serve-pose phase detection helpers."""

from __future__ import annotations

import numpy as np
import pytest

from ai.apps.serve_pose.pipeline.phase import detect_phase_markers


def _make_frame(
    frame_index: int,
    *,
    detected: bool,
    toss_y: float = 0.0,
    swing_y: float = 0.0,
    landmarks_count: int = 33,
) -> dict[str, object]:
    landmarks = [
        {"x": 0.0, "y": 0.5, "z": 0.0, "visibility": 1.0} for _ in range(max(landmarks_count, 0))
    ]
    if landmarks_count > 15:
        landmarks[15]["y"] = toss_y
    if landmarks_count > 16:
        landmarks[16]["y"] = swing_y
    return {
        "frame": frame_index,
        "timestamp_ms": float(frame_index * 1_000),
        "detected": detected,
        "landmarks": landmarks,
    }


def _capture_interpolated_series(
    monkeypatch: pytest.MonkeyPatch,
    pose_frames: list[dict[str, object]],
) -> tuple[np.ndarray, np.ndarray]:
    captured_inputs: list[np.ndarray] = []

    def fake_gaussian_filter1d(values: np.ndarray, sigma: float) -> np.ndarray:
        captured_inputs.append(np.array(values, dtype=float))
        return np.array(values, dtype=float)

    def fake_find_peaks(values: np.ndarray, prominence: float) -> tuple[np.ndarray, dict[str, object]]:
        return np.array([], dtype=int), {}

    monkeypatch.setattr("scipy.ndimage.gaussian_filter1d", fake_gaussian_filter1d)
    monkeypatch.setattr("scipy.signal.find_peaks", fake_find_peaks)

    detect_phase_markers(pose_frames, fps=30.0, handed="right")
    assert len(captured_inputs) == 2
    return captured_inputs[0], captured_inputs[1]


def test_detect_phase_markers_requires_two_detected_frames() -> None:
    """Phase detection should fail fast with a clear error on undersized inputs."""
    pose_frames = [
        {
            "frame": 0,
            "timestamp_ms": 0.0,
            "detected": True,
            "landmarks": [
                {"x": 0.1, "y": 0.2, "z": 0.3, "visibility": 0.9} for _ in range(33)
            ],
        }
    ]

    with pytest.raises(RuntimeError, match="detected_frames=1"):
        detect_phase_markers(pose_frames, fps=30.0)


def test_detect_phase_markers_interpolates_single_missing_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pose_frames = [
        _make_frame(0, detected=True, toss_y=0.0, swing_y=10.0),
        _make_frame(1, detected=False),
        _make_frame(2, detected=True, toss_y=4.0, swing_y=14.0),
        _make_frame(3, detected=True, toss_y=6.0, swing_y=16.0),
        _make_frame(4, detected=True, toss_y=8.0, swing_y=18.0),
        _make_frame(5, detected=True, toss_y=10.0, swing_y=20.0),
        _make_frame(6, detected=True, toss_y=12.0, swing_y=22.0),
    ]

    toss_series, swing_series = _capture_interpolated_series(monkeypatch, pose_frames)
    np.testing.assert_allclose(toss_series, np.array([0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0]))
    np.testing.assert_allclose(swing_series, np.array([10.0, 12.0, 14.0, 16.0, 18.0, 20.0, 22.0]))


def test_detect_phase_markers_interpolates_consecutive_missing_frames(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pose_frames = [
        _make_frame(0, detected=True, toss_y=0.0, swing_y=30.0),
        _make_frame(1, detected=False),
        _make_frame(2, detected=False),
        _make_frame(3, detected=True, toss_y=6.0, swing_y=24.0),
        _make_frame(4, detected=True, toss_y=8.0, swing_y=22.0),
        _make_frame(5, detected=True, toss_y=10.0, swing_y=20.0),
        _make_frame(6, detected=True, toss_y=12.0, swing_y=18.0),
    ]

    toss_series, swing_series = _capture_interpolated_series(monkeypatch, pose_frames)
    np.testing.assert_allclose(toss_series, np.array([0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0]))
    np.testing.assert_allclose(swing_series, np.array([30.0, 28.0, 26.0, 24.0, 22.0, 20.0, 18.0]))


def test_detect_phase_markers_fills_edge_gaps_with_nearest_valid_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pose_frames = [
        _make_frame(0, detected=False),
        _make_frame(1, detected=True, landmarks_count=10),
        _make_frame(2, detected=True, toss_y=2.0, swing_y=20.0),
        _make_frame(3, detected=False),
        _make_frame(4, detected=True, toss_y=6.0, swing_y=16.0),
        _make_frame(5, detected=True, toss_y=8.0, swing_y=14.0),
        _make_frame(6, detected=False),
        _make_frame(7, detected=False),
    ]

    toss_series, swing_series = _capture_interpolated_series(monkeypatch, pose_frames)
    np.testing.assert_allclose(toss_series, np.array([2.0, 2.0, 2.0, 4.0, 6.0, 8.0, 8.0, 8.0]))
    np.testing.assert_allclose(swing_series, np.array([20.0, 20.0, 20.0, 18.0, 16.0, 14.0, 14.0, 14.0]))


def test_detect_phase_markers_raises_when_all_frames_are_missing() -> None:
    pose_frames = [_make_frame(index, detected=False, landmarks_count=0) for index in range(6)]

    with pytest.raises(RuntimeError, match="detected_frames=0"):
        detect_phase_markers(pose_frames, fps=30.0)
