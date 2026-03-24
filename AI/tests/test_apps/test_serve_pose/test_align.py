"""Tests for serve-pose alignment helpers."""

from __future__ import annotations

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
