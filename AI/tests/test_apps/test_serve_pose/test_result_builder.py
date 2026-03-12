"""Tests for the serve-pose result builder."""

from __future__ import annotations

from pathlib import Path

import pytest

from ai.apps.serve_pose.pipeline import result_builder
from ai.apps.serve_pose.pipeline.video import VideoMetadata


def test_build_analysis_result_maps_report_timeline_and_pose(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The result builder should emit the public callback JSON shape."""

    monkeypatch.setattr(
        result_builder,
        "read_video_metadata",
        lambda path: VideoMetadata(fps=10.0, total_frames=3, width=1920, height=1080),
    )

    report = {
        "Overall": {"similarity": {"overall": 24.4}, "mae": {}},
        "Phase 1 (Toss)": {
            "mae": {
                "RightElbow": 12.75,
                "RightKnee": 53.24,
                "LeftKnee": 75.57,
                "RightShoulder": 17.14,
            }
        },
        "Phase 2 (Contact)": {
            "mae": {
                "RightElbow": 27.43,
                "RightKnee": 52.31,
                "LeftKnee": 71.12,
                "RightShoulder": 22.54,
            }
        },
        "Phase 3 (Follow)": {
            "mae": {
                "RightElbow": 36.99,
                "RightKnee": 58.97,
                "LeftKnee": 86.43,
                "RightShoulder": 24.80,
            }
        },
    }
    phase_info = {
        "toss": {"start_ms": 0.0, "end_ms": 100.0},
        "backswing": {"start_ms": 100.0, "end_ms": 200.0},
        "finish": {"start_ms": 200.0, "end_ms": 300.0},
    }
    dense_pose_frames = [
        {
            "frame": 0,
            "landmarks": [
                {"x": 0.1, "y": 0.2, "z": 0.3},
                {"x": 0.4, "y": 0.5, "z": 0.6},
            ],
        },
        {
            "frame": 2,
            "landmarks": [
                {"x": 0.7, "y": 0.8, "z": 0.9},
            ],
        },
    ]

    result = result_builder.build_analysis_result(
        video_url="https://example.com/videos/sample.mp4",
        similarity_report=report,
        phase_info=phase_info,
        dense_pose_frames=dense_pose_frames,
        aligned_user_video_path=Path("output_aligned.mp4"),
    )

    payload = result.model_dump()
    assert set(payload.keys()) == {"video", "similarity", "timeline", "pose_2d", "meta"}
    assert payload["video"]["user_serve_video_s3_uri"] == "https://example.com/videos/sample.mp4"
    assert payload["similarity"]["total_score"] == 24.4
    assert payload["similarity"]["worst_phase"] == "finish"
    assert payload["similarity"]["worst_joint"] == "LeftKnee"
    assert payload["timeline"]["fps"] == 10.0
    assert payload["timeline"]["total_frames"] == 3
    assert payload["timeline"]["frame_times_ms"] == [0.0, 100.0, 200.0]
    assert payload["timeline"]["phases"] == [
        {"name": "toss", "start_frame": 0, "end_frame": 0, "start_ms": 0.0, "end_ms": 100.0},
        {
            "name": "backswing",
            "start_frame": 1,
            "end_frame": 1,
            "start_ms": 100.0,
            "end_ms": 200.0,
        },
        {"name": "finish", "start_frame": 2, "end_frame": 2, "start_ms": 200.0, "end_ms": 300.0},
    ]
    assert payload["pose_2d"]["type"] == "mediapipe_pose_landmarks"
    assert payload["pose_2d"]["landmark_count"] == 33
    assert [frame["phase"] for frame in payload["pose_2d"]["frames"]] == [
        "toss",
        "backswing",
        "finish",
    ]
    assert payload["pose_2d"]["frames"][0]["landmarks"] == [
        {"x": 0.1, "y": 0.2, "z": 0.3},
        {"x": 0.4, "y": 0.5, "z": 0.6},
    ]
    assert payload["pose_2d"]["frames"][1]["landmarks"] == []
    assert payload["pose_2d"]["frames"][2]["landmarks"] == [{"x": 0.7, "y": 0.8, "z": 0.9}]
    assert payload["meta"]["schema_version"] == "1.3.0"
    assert payload["meta"]["generated_at"].endswith("Z")
