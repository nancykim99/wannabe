"""serve-pose result builder tests."""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from ai.apps.serve_pose.pipeline import result_builder
from ai.apps.serve_pose.pipeline.video import VideoMetadata

_BASE_SETTINGS = {
    "serve_pose_pose_stabilization_mode": "hybrid",
    "serve_pose_pose_ratio_min": 0.5,
    "serve_pose_pose_ratio_max": 1.5,
    "serve_pose_pose_joint_delta_max": 0.25,
    "serve_pose_pose_interp_max_gap": 6,
    "serve_pose_pose_ema_alpha": 0.35,
    "serve_pose_pose_relax_enabled": True,
    "serve_pose_pose_relax_backswing_tail_ratio": 0.30,
    "serve_pose_pose_relax_joint_delta_multiplier": 3.0,
    "serve_pose_pose_relax_disable_ratio_check": True,
    "serve_pose_pose_relax_ema_alpha": 0.85,
    "serve_pose_proportion_normalization_enabled": True,
    "serve_pose_proportion_ratio_min": 0.5,
    "serve_pose_proportion_ratio_max": 2.0,
}


def _settings_stub(**overrides: object) -> object:
    values = dict(_BASE_SETTINGS)
    values.update(overrides)
    return type("SettingsStub", (), values)()


def _patch_defaults(
    monkeypatch: pytest.MonkeyPatch,
    *,
    fps: float = 10.0,
    total_frames: int = 3,
    settings_overrides: dict[str, object] | None = None,
) -> None:
    monkeypatch.setattr(
        result_builder,
        "read_video_metadata",
        lambda path: VideoMetadata(fps=fps, total_frames=total_frames, width=1920, height=1080),
    )
    monkeypatch.setattr(
        result_builder,
        "get_settings",
        lambda: _settings_stub(**(settings_overrides or {})),
    )


def _uniform_landmarks(*, x: float, y: float, z: float = 0.0) -> list[dict[str, float]]:
    return [{"x": x, "y": y, "z": z} for _ in range(33)]


def _base_report() -> dict[str, object]:
    return {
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


def _base_phase_info() -> dict[str, dict[str, float]]:
    return {
        "toss": {"start_ms": 0.0, "end_ms": 100.0},
        "backswing": {"start_ms": 100.0, "end_ms": 200.0},
        "finish": {"start_ms": 200.0, "end_ms": 300.0},
    }


def _extended_phase_info() -> dict[str, dict[str, float]]:
    return {
        "toss": {"start_ms": 0.0, "end_ms": 400.0},
        "backswing": {"start_ms": 400.0, "end_ms": 800.0},
        "finish": {"start_ms": 800.0, "end_ms": 1200.0},
    }


def _build_motion_stress_frames(total_frames: int) -> list[dict[str, object]]:
    frames: list[dict[str, object]] = []
    for frame_index in range(total_frames):
        landmarks: list[dict[str, float]] = []
        for joint_index in range(33):
            x = 0.28 + 0.01 * frame_index + (joint_index % 5) * 0.0015
            y = 0.34 + 0.008 * frame_index + (joint_index % 7) * 0.001

            # Toss 구간에서 1회 큰 점프를 넣어 비-relaxed 구간의 필터 동작을 검증한다.
            if frame_index == 2:
                x += 0.45
                y += 0.45

            # Finish 진입 시 큰 속도 변화를 넣어 relaxed window의 보존 효과를 본다.
            if frame_index >= 8:
                offset = 0.45 + 0.03 * (frame_index - 8)
                x += offset
                y += offset * 0.6

            landmarks.append({"x": x, "y": y, "z": 0.0})
        frames.append({"frame": frame_index, "landmarks": landmarks})
    return frames


def _phase_by_frame(payload: dict[str, object]) -> dict[int, str]:
    phase_map: dict[int, str] = {}
    timeline = payload["timeline"]
    for phase in timeline["phases"]:
        name = str(phase["name"])
        start = int(phase["start_frame"])
        end = int(phase["end_frame"])
        for frame_index in range(start, end + 1):
            phase_map[frame_index] = name
    return phase_map


def _mean_motion_for_phases(
    frames: list[dict[str, object]],
    phase_map: dict[int, str],
    target_phases: set[str],
) -> float:
    values: list[float] = []
    for frame_index in range(1, len(frames)):
        if phase_map.get(frame_index) not in target_phases:
            continue
        prev_landmarks = frames[frame_index - 1]["landmarks"]
        current_landmarks = frames[frame_index]["landmarks"]
        motion: list[float] = []
        for joint_index in range(min(len(prev_landmarks), len(current_landmarks), 33)):
            x1 = float(prev_landmarks[joint_index]["x"])
            y1 = float(prev_landmarks[joint_index]["y"])
            x2 = float(current_landmarks[joint_index]["x"])
            y2 = float(current_landmarks[joint_index]["y"])
            motion.append(math.hypot(x2 - x1, y2 - y1))
        if motion:
            values.append(sum(motion) / len(motion))
    if not values:
        return 0.0
    return sum(values) / len(values)


def test_build_analysis_result_maps_report_timeline_and_pose(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_defaults(monkeypatch)

    dense_pose_reference_frames = [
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
    dense_pose_user_frames = [
        {
            "frame": 0,
            "landmarks": [
                {"x": 0.11, "y": 0.21, "z": 0.31},
            ],
        },
        {
            "frame": 1,
            "landmarks": [
                {"x": 0.51, "y": 0.61, "z": 0.71},
            ],
        },
    ]

    result = result_builder.build_analysis_result(
        video_url="s3://sub/8f2a1b3c/3fa85f64/clip_best1.mp4",
        similarity_report=_base_report(),
        phase_info=_base_phase_info(),
        dense_pose_reference_frames=dense_pose_reference_frames,
        dense_pose_user_frames=dense_pose_user_frames,
        aligned_timeline_video_path=Path("output2_aligned.mp4"),
    )

    payload = result.model_dump()
    assert set(payload.keys()) == {
        "video",
        "similarity",
        "timeline",
        "pose_2d_reference",
        "pose_2d_user",
        "meta",
    }
    assert (
        payload["video"]["user_serve_video_s3_uri"] == "s3://sub/8f2a1b3c/3fa85f64/clip_best1.mp4"
    )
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
    assert payload["pose_2d_reference"]["type"] == "mediapipe_pose_landmarks"
    assert payload["pose_2d_reference"]["landmark_count"] == 33
    assert payload["pose_2d_user"]["type"] == "mediapipe_pose_landmarks"
    assert payload["pose_2d_user"]["landmark_count"] == 33

    for section_key in ("pose_2d_reference", "pose_2d_user"):
        section = payload[section_key]
        assert [frame["phase"] for frame in section["frames"]] == ["toss", "backswing", "finish"]
        for frame in section["frames"]:
            assert len(frame["landmarks"]) == 33
            for point in frame["landmarks"]:
                assert 0.0 <= point["x"] <= 1.0
                assert 0.0 <= point["y"] <= 1.0

    assert payload["meta"]["schema_version"] == "1.5.0"
    assert payload["meta"]["generated_at"].endswith("Z")


def test_build_timeline_section_handles_missing_phase_and_invalid_ranges(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing phase keys should default to zero without raising KeyError."""
    monkeypatch.setattr(
        result_builder,
        "read_video_metadata",
        lambda path: VideoMetadata(fps=10.0, total_frames=3, width=1920, height=1080),
    )

    phase_info = {
        "toss": {"start_ms": 0.0, "end_ms": 100.0},
        "finish": {"start_ms": 150.0, "end_ms": 200.0},
    }

    timeline = result_builder.build_timeline_section(Path("output2_aligned.mp4"), phase_info)
    payload = timeline.model_dump()
    assert [phase["name"] for phase in payload["phases"]] == ["toss", "backswing", "finish"]
    assert payload["phases"][1]["start_ms"] == 0.0
    assert payload["phases"][1]["end_ms"] == 0.0
    assert payload["phases"][2]["start_ms"] == 150.0
    assert payload["phases"][2]["end_ms"] == 200.0


def test_build_analysis_result_stabilizes_foot_drop_on_last_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_defaults(monkeypatch)

    stable = _uniform_landmarks(x=0.5, y=0.7)
    dropped = _uniform_landmarks(x=0.5, y=0.72)
    for index in range(27, 33):
        dropped[index]["y"] = -0.05

    dense_pose_user_frames = [
        {"frame": 0, "landmarks": _uniform_landmarks(x=0.5, y=0.68)},
        {"frame": 1, "landmarks": stable},
        {"frame": 2, "landmarks": dropped},
    ]

    result = result_builder.build_analysis_result(
        video_url="s3://sub/example/user.mp4",
        similarity_report=_base_report(),
        phase_info=_base_phase_info(),
        dense_pose_reference_frames=dense_pose_user_frames,
        dense_pose_user_frames=dense_pose_user_frames,
        aligned_timeline_video_path=Path("output2_aligned.mp4"),
    ).model_dump()

    user_frames = result["pose_2d_user"]["frames"]
    for index in range(27, 33):
        previous_y = user_frames[1]["landmarks"][index]["y"]
        last_y = user_frames[2]["landmarks"][index]["y"]
        assert 0.0 <= last_y <= 1.0
        assert abs(last_y - previous_y) < 0.2


def test_build_analysis_result_repairs_negative_lower_body_x_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_defaults(monkeypatch)

    normal = _uniform_landmarks(x=0.55, y=0.55)
    abnormal = _uniform_landmarks(x=0.56, y=0.56)
    for index in range(23, 33):
        abnormal[index]["x"] = -1.2

    dense_pose_frames = [
        {"frame": 0, "landmarks": normal},
        {"frame": 1, "landmarks": abnormal},
        {"frame": 2, "landmarks": _uniform_landmarks(x=0.57, y=0.57)},
    ]

    result = result_builder.build_analysis_result(
        video_url="s3://sub/example/user.mp4",
        similarity_report=_base_report(),
        phase_info=_base_phase_info(),
        dense_pose_reference_frames=dense_pose_frames,
        dense_pose_user_frames=dense_pose_frames,
        aligned_timeline_video_path=Path("output2_aligned.mp4"),
    ).model_dump()

    for frame in result["pose_2d_user"]["frames"]:
        for point in frame["landmarks"]:
            assert 0.0 <= point["x"] <= 1.0
            assert 0.0 <= point["y"] <= 1.0


def test_build_analysis_result_fills_trailing_empty_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_defaults(monkeypatch)

    dense_pose_frames = [
        {"frame": 0, "landmarks": _uniform_landmarks(x=0.45, y=0.45)},
        {"frame": 1, "landmarks": _uniform_landmarks(x=0.47, y=0.47)},
    ]

    result = result_builder.build_analysis_result(
        video_url="s3://sub/example/user.mp4",
        similarity_report=_base_report(),
        phase_info=_base_phase_info(),
        dense_pose_reference_frames=dense_pose_frames,
        dense_pose_user_frames=dense_pose_frames,
        aligned_timeline_video_path=Path("output2_aligned.mp4"),
    ).model_dump()

    trailing = result["pose_2d_user"]["frames"][2]["landmarks"]
    assert len(trailing) == 33
    assert all(0.0 <= point["x"] <= 1.0 for point in trailing)
    assert all(0.0 <= point["y"] <= 1.0 for point in trailing)


def test_build_analysis_result_relaxed_finish_preserves_motion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    total_frames = 12
    dense_pose_frames = _build_motion_stress_frames(total_frames)

    _patch_defaults(monkeypatch, total_frames=total_frames)
    relaxed_payload = result_builder.build_analysis_result(
        video_url="s3://sub/example/user.mp4",
        similarity_report=_base_report(),
        phase_info=_extended_phase_info(),
        dense_pose_reference_frames=dense_pose_frames,
        dense_pose_user_frames=dense_pose_frames,
        aligned_timeline_video_path=Path("output2_aligned.mp4"),
    ).model_dump()

    _patch_defaults(
        monkeypatch,
        total_frames=total_frames,
        settings_overrides={
            "serve_pose_pose_relax_enabled": False,
        },
    )
    no_relax_payload = result_builder.build_analysis_result(
        video_url="s3://sub/example/user.mp4",
        similarity_report=_base_report(),
        phase_info=_extended_phase_info(),
        dense_pose_reference_frames=dense_pose_frames,
        dense_pose_user_frames=dense_pose_frames,
        aligned_timeline_video_path=Path("output2_aligned.mp4"),
    ).model_dump()

    phase_map = _phase_by_frame(relaxed_payload)
    raw_frames = [{"landmarks": frame["landmarks"]} for frame in dense_pose_frames]
    relaxed_frames = relaxed_payload["pose_2d_user"]["frames"]
    no_relax_frames = no_relax_payload["pose_2d_user"]["frames"]

    finish_raw = _mean_motion_for_phases(raw_frames, phase_map, {"finish"})
    finish_relaxed = _mean_motion_for_phases(relaxed_frames, phase_map, {"finish"})
    finish_no_relax = _mean_motion_for_phases(no_relax_frames, phase_map, {"finish"})
    assert finish_relaxed > finish_no_relax
    assert finish_raw > 0.0
    assert (finish_relaxed / finish_raw) >= 0.8


def test_build_analysis_result_keeps_non_relaxed_strength_in_toss_phase(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    total_frames = 12
    dense_pose_frames = _build_motion_stress_frames(total_frames)

    _patch_defaults(monkeypatch, total_frames=total_frames)
    relaxed_payload = result_builder.build_analysis_result(
        video_url="s3://sub/example/user.mp4",
        similarity_report=_base_report(),
        phase_info=_extended_phase_info(),
        dense_pose_reference_frames=dense_pose_frames,
        dense_pose_user_frames=dense_pose_frames,
        aligned_timeline_video_path=Path("output2_aligned.mp4"),
    ).model_dump()

    _patch_defaults(
        monkeypatch,
        total_frames=total_frames,
        settings_overrides={
            "serve_pose_pose_relax_enabled": False,
        },
    )
    no_relax_payload = result_builder.build_analysis_result(
        video_url="s3://sub/example/user.mp4",
        similarity_report=_base_report(),
        phase_info=_extended_phase_info(),
        dense_pose_reference_frames=dense_pose_frames,
        dense_pose_user_frames=dense_pose_frames,
        aligned_timeline_video_path=Path("output2_aligned.mp4"),
    ).model_dump()

    phase_map = _phase_by_frame(relaxed_payload)
    raw_frames = [{"landmarks": frame["landmarks"]} for frame in dense_pose_frames]
    relaxed_frames = relaxed_payload["pose_2d_user"]["frames"]
    no_relax_frames = no_relax_payload["pose_2d_user"]["frames"]

    toss_raw = _mean_motion_for_phases(raw_frames, phase_map, {"toss"})
    toss_relaxed = _mean_motion_for_phases(relaxed_frames, phase_map, {"toss"})
    toss_no_relax = _mean_motion_for_phases(no_relax_frames, phase_map, {"toss"})

    # The relaxed mask includes the tail of backswing, so only toss is guaranteed
    # to remain outside the relaxed window in this scenario.
    assert abs(toss_relaxed - toss_no_relax) < 1e-6
    assert toss_relaxed < toss_raw
