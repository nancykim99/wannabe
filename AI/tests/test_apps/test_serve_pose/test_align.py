"""Tests for serve-pose alignment helpers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ai.apps.serve_pose.pipeline import align

TMP_DIR = Path("tests/.tmp/serve_pose_align")


def _make_tmp_dir(name: str) -> Path:
    directory = TMP_DIR / name
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def test_build_alignment_output_paths_supports_optional_suffix() -> None:
    """Aligned outputs should follow the expected naming scheme."""
    temp_dir = _make_tmp_dir("paths")
    default_paths = align.build_alignment_output_paths(temp_dir)
    slow_debug_paths = align.build_alignment_output_paths(
        temp_dir,
        name_suffix=align.SLOW_DEBUG_NAME_SUFFIX,
    )

    assert default_paths.user_aligned_path == temp_dir / "output_aligned.mp4"
    assert default_paths.reference_aligned_path == temp_dir / "output2_aligned.mp4"
    assert default_paths.phase_info_path == temp_dir / "aligned_timestamps.json"
    assert slow_debug_paths.user_aligned_path == temp_dir / "output_aligned_slow_debug.mp4"
    assert slow_debug_paths.reference_aligned_path == temp_dir / "output2_aligned_slow_debug.mp4"
    assert slow_debug_paths.phase_info_path == temp_dir / "aligned_timestamps_slow_debug.json"


def test_clip_segment_raises_when_generated_clip_has_no_video_stream(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A clip without a video stream should fail before later concat steps."""
    temp_dir = _make_tmp_dir("clip-segment")
    input_path = temp_dir / "input.mp4"
    output_path = temp_dir / "clip.mp4"
    input_path.write_bytes(b"input")
    captured: dict[str, object] = {}

    def fake_run_media_command(command: list[str], *, description: str) -> None:
        captured["command"] = command
        captured["description"] = description
        output_path.write_bytes(b"empty-clip")

    monkeypatch.setattr(align, "run_media_command", fake_run_media_command)
    monkeypatch.setattr(align, "_count_video_streams", lambda video_path: 0)

    with pytest.raises(RuntimeError, match="produced no video stream"):
        align._clip_segment(
            input_path,
            start_ms=1_000.0,
            duration_ms=500.0,
            output_path=output_path,
            fps=30.0,
            speed=1.0,
        )

    assert captured["description"] == "clip clip.mp4"
    command = captured["command"]
    assert isinstance(command, list)
    assert any(item == "setpts=1.000000*PTS,fps=30.000000" for item in command)


def test_concat_clips_rejects_streamless_inputs_before_running_ffmpeg(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Concat should fail fast when one of the phase clips contains no stream."""
    temp_dir = _make_tmp_dir("concat")
    clip_a = temp_dir / "clip_a.mp4"
    clip_b = temp_dir / "clip_b.mp4"
    output_path = temp_dir / "output.mp4"
    clip_a.write_bytes(b"a")
    clip_b.write_bytes(b"b")
    called = {"run_media_command": False}

    def fake_run_media_command(command: list[str], *, description: str) -> None:
        called["run_media_command"] = True

    def fake_count_video_streams(video_path: Path) -> int:
        return 1 if video_path == clip_a else 0

    monkeypatch.setattr(align, "run_media_command", fake_run_media_command)
    monkeypatch.setattr(align, "_count_video_streams", fake_count_video_streams)

    with pytest.raises(RuntimeError, match="Cannot concat streamless clips"):
        align._concat_clips([clip_a, clip_b], output_path)

    assert called["run_media_command"] is False


def test_align_videos_keeps_all_phase_keys_even_when_phase_is_skipped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Skipped phases should still be represented as zero-length ranges in phase_info."""
    temp_dir = _make_tmp_dir("phase-info-zero-length")
    ref_video = temp_dir / "reference.mp4"
    target_video = temp_dir / "target.mp4"
    ref_video.write_bytes(b"ref")
    target_video.write_bytes(b"target")

    clipped_outputs: list[str] = []
    concatenated_outputs: list[tuple[list[str], str]] = []

    def fake_clip_segment(
        video_path: Path,
        start_ms: float,
        duration_ms: float,
        output_path: Path,
        *,
        fps: float,
        speed: float,
    ) -> None:
        clipped_outputs.append(output_path.name)

    def fake_concat_clips(clip_paths: list[Path], output_path: Path) -> None:
        concatenated_outputs.append(
            ([clip_path.name for clip_path in clip_paths], output_path.name)
        )

    monkeypatch.setattr(align, "_clip_segment", fake_clip_segment)
    monkeypatch.setattr(align, "_concat_clips", fake_concat_clips)

    reference_phases = {
        "toss_start": {"timestamp_ms": 0.0},
        "toss_end": {"timestamp_ms": 100.0},
        "backswing_start": {"timestamp_ms": 100.0},
        "backswing_end": {"timestamp_ms": 100.0},
        "finish_start": {"timestamp_ms": 100.0},
        "finish_end": {"timestamp_ms": 250.0},
    }
    target_phases = {
        "toss_start": {"timestamp_ms": 0.0},
        "toss_end": {"timestamp_ms": 120.0},
        "backswing_start": {"timestamp_ms": 120.0},
        "backswing_end": {"timestamp_ms": 120.0},
        "finish_start": {"timestamp_ms": 120.0},
        "finish_end": {"timestamp_ms": 260.0},
    }

    artifacts = align.align_videos(
        reference_phases,
        ref_video,
        target_phases,
        target_video,
        temp_dir,
        fps=30.0,
    )

    assert "backswing_ref.mp4" not in clipped_outputs
    assert "backswing_target.mp4" not in clipped_outputs
    assert len(clipped_outputs) == 4
    assert len(concatenated_outputs) == 2

    assert list(artifacts.phase_info.keys()) == ["toss", "backswing", "finish"]
    assert artifacts.phase_info["toss"]["start_ms"] == 0.0
    assert artifacts.phase_info["toss"]["end_ms"] == 100.0
    assert artifacts.phase_info["backswing"]["start_ms"] == 100.0
    assert artifacts.phase_info["backswing"]["end_ms"] == 100.0
    assert artifacts.phase_info["finish"]["start_ms"] == 100.0
    assert artifacts.phase_info["finish"]["end_ms"] == 250.0
    assert artifacts.phase_info["backswing"]["start"] == align.ms_to_ts(100.0, 30.0)
    assert artifacts.phase_info["backswing"]["end"] == align.ms_to_ts(100.0, 30.0)

    serialized_phase_info = json.loads(artifacts.phase_info_path.read_text(encoding="utf-8"))
    assert list(serialized_phase_info.keys()) == ["toss", "backswing", "finish"]
    assert serialized_phase_info["backswing"]["start_ms"] == 100.0
    assert serialized_phase_info["backswing"]["end_ms"] == 100.0
