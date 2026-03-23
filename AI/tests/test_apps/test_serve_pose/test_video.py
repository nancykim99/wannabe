from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from ai.apps.serve_pose.pipeline import video


def test_slow_video_returns_metadata_with_explicit_slow_factor(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    monkeypatch.setattr(
        video,
        "read_video_metadata",
        lambda input_path: video.VideoMetadata(
            fps=30.0,
            total_frames=120,
            width=1920,
            height=1080,
        ),
    )
    monkeypatch.setattr(video, "_probe_has_audio", lambda input_path: True)

    def fake_run_media_command(command: list[str], *, description: str) -> None:
        captured["command"] = command
        captured["description"] = description

    monkeypatch.setattr(video, "run_media_command", fake_run_media_command)

    slow_meta = video.slow_video(
        Path("input.mp4"),
        Path("output.mp4"),
        slow_factor=10.0,
    )

    assert slow_meta.original_fps == 30.0
    assert slow_meta.slow_factor == 10.0
    assert slow_meta.has_audio is True
    assert captured["description"] == "slow-video transform for input.mp4"
    assert "setpts=10.000000*PTS" in captured["command"]
    assert "-af" in captured["command"]


def test_slow_video_uses_settings_when_slow_factor_is_omitted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    monkeypatch.setattr(
        video,
        "read_video_metadata",
        lambda input_path: video.VideoMetadata(
            fps=30.0,
            total_frames=120,
            width=1920,
            height=1080,
        ),
    )
    monkeypatch.setattr(video, "get_settings", lambda: SimpleNamespace(serve_pose_slow_factor=20.0))
    monkeypatch.setattr(video, "_probe_has_audio", lambda input_path: False)
    monkeypatch.setattr(
        video,
        "run_media_command",
        lambda command, *, description: captured.update(command=command, description=description),
    )

    slow_meta = video.slow_video(Path("input.mp4"), Path("output.mp4"))

    assert slow_meta.slow_factor == 20.0
    assert slow_meta.has_audio is False
    assert "setpts=20.000000*PTS" in captured["command"]
    assert "-an" in captured["command"]


def test_slow_video_uses_original_fps_when_setting_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    monkeypatch.setattr(
        video,
        "read_video_metadata",
        lambda input_path: video.VideoMetadata(
            fps=29.97,
            total_frames=120,
            width=1920,
            height=1080,
        ),
    )
    monkeypatch.setattr(video, "get_settings", lambda: SimpleNamespace(serve_pose_slow_factor=None))
    monkeypatch.setattr(video, "_probe_has_audio", lambda input_path: False)
    monkeypatch.setattr(
        video,
        "run_media_command",
        lambda command, *, description: captured.update(command=command, description=description),
    )

    slow_meta = video.slow_video(Path("input.mp4"), Path("output.mp4"))

    assert slow_meta.slow_factor == pytest.approx(29.97)
    assert "setpts=29.970000*PTS" in captured["command"]
