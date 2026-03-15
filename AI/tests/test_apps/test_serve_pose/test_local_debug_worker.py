"""Tests for the local serve-pose debug CLI."""

from __future__ import annotations

from pathlib import Path
from uuid import UUID

import pytest

from ai.apps.serve_pose.pipeline.align import SLOW_DEBUG_NAME_SUFFIX, build_alignment_output_paths
from ai.apps.serve_pose.pipeline.pose_extract import build_pose_debug_output_paths
from ai.workers import serve_pose_local_debug

ANALYSIS_ID = UUID("3fa85f64-5717-4562-b3fc-2c963f66afa6")
TMP_DIR = Path("tests/.tmp/serve_pose_local_debug")


def _make_tmp_dir(name: str) -> Path:
    directory = TMP_DIR / name
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def test_main_runs_local_analysis_with_explicit_analysis_id(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The CLI should pass resolved local file paths into the analysis service."""
    temp_dir = _make_tmp_dir("success")
    user_video = temp_dir / "user.mp4"
    reference_video = temp_dir / "reference.mp4"
    user_video.write_bytes(b"user")
    reference_video.write_bytes(b"reference")
    workspace = temp_dir / "analyses" / str(ANALYSIS_ID)
    captured: dict[str, object] = {}

    def fake_ensure_analysis_workspace(analysis_id: UUID) -> Path:
        captured["workspace_analysis_id"] = analysis_id
        workspace.mkdir(parents=True, exist_ok=True)
        return workspace

    def fake_analyze_video(
        user_video_path: Path,
        *,
        analysis_id: UUID,
        video_url: str,
        reference_video_path: Path,
        emit_slow_debug_artifacts: bool = False,
    ) -> dict[str, object]:
        captured["user_video_path"] = user_video_path
        captured["analysis_id"] = analysis_id
        captured["video_url"] = video_url
        captured["reference_video_path"] = reference_video_path
        captured["emit_slow_debug_artifacts"] = emit_slow_debug_artifacts
        return {"ok": True}

    monkeypatch.setattr(
        serve_pose_local_debug,
        "ensure_analysis_workspace",
        fake_ensure_analysis_workspace,
    )
    monkeypatch.setattr(serve_pose_local_debug, "_analyze_video", fake_analyze_video)

    exit_code = serve_pose_local_debug.main(
        [
            "--user-video",
            str(user_video),
            "--reference-video",
            str(reference_video),
            "--analysis-id",
            str(ANALYSIS_ID),
        ]
    )

    captured_output = capsys.readouterr()

    assert exit_code == 0
    assert captured["workspace_analysis_id"] == ANALYSIS_ID
    assert captured["analysis_id"] == ANALYSIS_ID
    assert captured["user_video_path"] == user_video.resolve()
    assert captured["reference_video_path"] == reference_video.resolve()
    assert captured["video_url"] == user_video.resolve().as_uri()
    assert captured["emit_slow_debug_artifacts"] is True
    assert f"analysis_id={ANALYSIS_ID}" in captured_output.out
    assert f"workspace={workspace.resolve()}" in captured_output.out
    report_path = (workspace / "analysis_report.json").resolve()
    assert f"analysis_report={report_path}" in captured_output.out
    slow_debug_paths = build_alignment_output_paths(workspace, name_suffix=SLOW_DEBUG_NAME_SUFFIX)
    assert (
        "user_aligned_slow_debug="
        f"{slow_debug_paths.user_aligned_path.resolve()}"
    ) in captured_output.out
    assert (
        "reference_aligned_slow_debug="
        f"{slow_debug_paths.reference_aligned_path.resolve()}"
    ) in captured_output.out
    assert (
        "aligned_timestamps_slow_debug="
        f"{slow_debug_paths.phase_info_path.resolve()}"
    ) in captured_output.out
    pose_debug_paths = build_pose_debug_output_paths(workspace)
    assert (
        "user_pose_slow_debug="
        f"{pose_debug_paths.user_pose_debug_path.resolve()}"
    ) in captured_output.out
    assert (
        "reference_pose_slow_debug="
        f"{pose_debug_paths.reference_pose_debug_path.resolve()}"
    ) in captured_output.out
    assert captured_output.err == ""


def test_main_returns_1_when_user_video_is_missing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Missing local input files should fail fast without raising to the caller."""
    temp_dir = _make_tmp_dir("missing-user")
    reference_video = temp_dir / "reference.mp4"
    reference_video.write_bytes(b"reference")

    exit_code = serve_pose_local_debug.main(
        [
            "--user-video",
            str(temp_dir / "missing.mp4"),
            "--reference-video",
            str(reference_video),
        ]
    )

    captured_output = capsys.readouterr()

    assert exit_code == 1
    assert "User video not found" in captured_output.err
