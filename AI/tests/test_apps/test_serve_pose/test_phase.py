"""Tests for serve-pose phase detection helpers."""

from __future__ import annotations

import pytest

from ai.apps.serve_pose.pipeline.phase import detect_phase_markers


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
