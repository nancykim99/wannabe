"""Tests for serve-pose analysis service."""

from __future__ import annotations

import asyncio
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import pytest

from ai.apps.serve_pose import service
from ai.apps.serve_pose.pipeline.align import SLOW_DEBUG_NAME_SUFFIX
from ai.apps.serve_pose.pipeline.phase import ms_to_ts
from ai.apps.serve_pose.pipeline.video import VideoMetadata

Payload = dict[str, object]

ANALYSIS_ID = UUID("3fa85f64-5717-4562-b3fc-2c963f66afa6")
WANNABE_ID = UUID("6fa85f64-5717-4562-b3fc-2c963f66afa6")
CALLBACK_URL = "http://localhost:8080/api/v1/analyses/3fa85f64-5717-4562-b3fc-2c963f66afa6/complete"
VIDEO_URL = "https://example.com/videos/sample.mp4"
TMP_DIR = Path("tests/.tmp/serve_pose_service")


def _make_workspace(analysis_id: UUID = ANALYSIS_ID) -> Path:
    workspace = TMP_DIR / str(analysis_id)
    workspace.mkdir(parents=True, exist_ok=True)
    return workspace


def _make_local_dir(name: str) -> Path:
    directory = TMP_DIR / name
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def test_run_analysis_sends_success_callback_and_keeps_workspace_artifacts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Successful analysis should send a SUCCEEDED callback."""
    workspace = _make_workspace()
    downloaded_file = workspace / "input.mp4"
    reference_file = workspace / "reference.mp4"
    downloaded_file.write_bytes(b"video")
    captured: Payload = {}

    def fake_workspace(analysis_id: UUID) -> Path:
        captured["workspace"] = workspace
        return workspace

    async def fake_download_video(video_url: str, output_path: Path) -> Path:
        captured["video_url"] = video_url
        captured["download_output_path"] = output_path
        return downloaded_file

    def fake_get_reference_video_path(wannabe_id: UUID) -> Path:
        captured["reference_lookup_wannabe_id"] = wannabe_id
        return reference_file

    def fake_analyze_video(
        user_video_path: Path,
        *,
        analysis_id: UUID,
        video_url: str,
        reference_video_path: Path,
    ) -> Payload:
        captured["video_path"] = user_video_path
        captured["analysis_id"] = analysis_id
        captured["analysis_video_url"] = video_url
        captured["reference_video_path"] = reference_video_path
        return {"video": {}, "similarity": {}, "timeline": {}, "pose_2d": {}, "meta": {}}

    async def fake_send_callback_async(callback_url: str, payload: Payload) -> bool:
        captured["callback_url"] = callback_url
        captured["payload"] = payload
        return True

    monkeypatch.setattr(service, "ensure_analysis_workspace", fake_workspace)
    monkeypatch.setattr(service, "_download_video", fake_download_video)
    monkeypatch.setattr(service, "get_reference_video_path", fake_get_reference_video_path)
    monkeypatch.setattr(service, "_analyze_video", fake_analyze_video)
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    asyncio.run(
        service.run_analysis(
            analysis_id=ANALYSIS_ID,
            video_url=VIDEO_URL,
            callback_url=CALLBACK_URL,
            wannabe_id=WANNABE_ID,
        )
    )

    assert captured["video_url"] == VIDEO_URL
    assert captured["download_output_path"] == workspace / "input.mp4"
    assert captured["video_path"] == downloaded_file
    assert captured["analysis_id"] == ANALYSIS_ID
    assert captured["analysis_video_url"] == VIDEO_URL
    assert captured["reference_lookup_wannabe_id"] == WANNABE_ID
    assert captured["reference_video_path"] == reference_file
    assert captured["callback_url"] == CALLBACK_URL
    assert captured["payload"] == {
        "status": "SUCCEEDED",
        "progress_pct": 100,
        "result_json": {
            "video": {},
            "similarity": {},
            "timeline": {},
            "pose_2d": {},
            "meta": {},
        },
    }
    assert downloaded_file.exists() is True


def test_run_analysis_sends_failed_callback_when_download_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Download failures should map to FAILED callback payloads."""
    workspace = _make_workspace()
    captured: Payload = {}

    monkeypatch.setattr(service, "ensure_analysis_workspace", lambda analysis_id: workspace)

    async def fake_download_video(video_url: str, output_path: Path) -> Path:
        raise RuntimeError(f"download failed: {video_url}")

    async def fake_send_callback_async(callback_url: str, payload: Payload) -> bool:
        captured["callback_url"] = callback_url
        captured["payload"] = payload
        return True

    monkeypatch.setattr(service, "_download_video", fake_download_video)
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    asyncio.run(
        service.run_analysis(
            analysis_id=ANALYSIS_ID,
            video_url=VIDEO_URL,
            callback_url=CALLBACK_URL,
            wannabe_id=WANNABE_ID,
        )
    )

    assert captured["callback_url"] == CALLBACK_URL
    assert captured["payload"] == {
        "status": "FAILED",
        "error_message": f"download failed: {VIDEO_URL}",
    }


def test_run_analysis_sends_failed_callback_when_analysis_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Analysis failures should preserve artifacts and notify BE."""
    workspace = _make_workspace()
    downloaded_file = workspace / "input.mp4"
    reference_file = workspace / "reference.mp4"
    downloaded_file.write_bytes(b"video")
    captured: Payload = {}

    monkeypatch.setattr(service, "ensure_analysis_workspace", lambda analysis_id: workspace)

    async def fake_download_video(video_url: str, output_path: Path) -> Path:
        return downloaded_file

    def fake_analyze_video(
        user_video_path: Path,
        *,
        analysis_id: UUID,
        video_url: str,
        reference_video_path: Path,
    ) -> Payload:
        raise ValueError("analysis exploded")

    async def fake_send_callback_async(callback_url: str, payload: Payload) -> bool:
        captured["payload"] = payload
        return True

    monkeypatch.setattr(service, "_download_video", fake_download_video)
    monkeypatch.setattr(service, "get_reference_video_path", lambda wannabe_id: reference_file)
    monkeypatch.setattr(service, "_analyze_video", fake_analyze_video)
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    asyncio.run(
        service.run_analysis(
            analysis_id=ANALYSIS_ID,
            video_url=VIDEO_URL,
            callback_url=CALLBACK_URL,
            wannabe_id=WANNABE_ID,
        )
    )

    assert captured["payload"] == {
        "status": "FAILED",
        "error_message": "analysis exploded",
    }
    assert downloaded_file.exists() is True


def test_analyze_video_keeps_slow_videos_when_pose_extraction_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Tasks-only pose extraction failures should stop before JSON/debug artifacts are written."""
    analysis_id = ANALYSIS_ID
    temp_dir = _make_local_dir("analyze-video-pose-failure")
    workspace = temp_dir / "analysis"
    user_video = temp_dir / "user.mp4"
    reference_video = temp_dir / "reference.mp4"
    reference_slow_path = workspace / "reference_slow.mp4"
    user_slow_path = workspace / "user_slow.mp4"
    user_video.write_bytes(b"user")
    reference_video.write_bytes(b"reference")
    workspace.mkdir(parents=True, exist_ok=True)

    def fake_read_video_metadata(video_path: Path) -> VideoMetadata:
        return VideoMetadata(fps=30.0, total_frames=120, width=1920, height=1080)

    def fake_slow_video(input_path: Path, output_path: Path) -> None:
        output_path.write_bytes(input_path.read_bytes())

    monkeypatch.setattr(service, "ensure_analysis_workspace", lambda requested_analysis_id: workspace)
    monkeypatch.setattr(service, "read_video_metadata", fake_read_video_metadata)
    monkeypatch.setattr(service, "slow_video", fake_slow_video)
    monkeypatch.setattr(
        service,
        "extract_pose_from_slow_video",
        lambda video_path: (_ for _ in ()).throw(RuntimeError("tasks multi-pose failed")),
    )
    monkeypatch.setattr(
        service,
        "render_pose_debug_video",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("pose debug video should not be rendered on pose extraction failure")
        ),
    )

    with pytest.raises(RuntimeError, match="tasks multi-pose failed"):
        service._analyze_video(
            user_video,
            analysis_id=analysis_id,
            video_url=user_video.resolve().as_uri(),
            reference_video_path=reference_video,
            emit_slow_debug_artifacts=True,
        )

    assert reference_slow_path.exists() is True
    assert user_slow_path.exists() is True
    assert (workspace / "ref_pose.json").exists() is False
    assert (workspace / "user_pose.json").exists() is False
    assert (workspace / "ref_phases.json").exists() is False
    assert (workspace / "user_phases.json").exists() is False
    assert (workspace / "reference_pose_slow_debug.mp4").exists() is False
    assert (workspace / "user_pose_slow_debug.mp4").exists() is False
    assert (workspace / "analysis_report.json").exists() is False


def test_convert_phase_timestamps_to_original_time_uses_exact_original_fps() -> None:
    """Slow-video timestamps should be converted back into the original time base."""
    phases = {
        "toss_start": {
            "timestamp": "00:00:01:15",
            "timestamp_ms": 1_000.0,
        },
        "toss_end": {
            "timestamp": "00:00:02:00",
            "timestamp_ms": 2_997.0,
        },
    }

    converted = service._convert_phase_timestamps_to_original_time(
        phases,
        original_fps=29.97,
    )

    assert converted["toss_start"]["timestamp_ms"] == pytest.approx(33.3667000334)
    assert converted["toss_start"]["timestamp"] == ms_to_ts(
        converted["toss_start"]["timestamp_ms"],
        29.97,
    )
    assert converted["toss_end"]["timestamp_ms"] == pytest.approx(100.0)
    assert converted["toss_end"]["timestamp"] == "00:00:00:03"


def test_analyze_video_converts_slow_phase_timestamps_before_service_align(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Service alignment should use original videos while local debug keeps slow-video artifacts."""
    analysis_id = ANALYSIS_ID
    temp_dir = _make_local_dir("analyze-video-timebase")
    workspace = temp_dir / "analysis"
    user_video = temp_dir / "user.mp4"
    reference_video = temp_dir / "reference.mp4"
    reference_slow_path = workspace / "reference_slow.mp4"
    user_slow_path = workspace / "user_slow.mp4"
    user_video.write_bytes(b"user")
    reference_video.write_bytes(b"reference")
    workspace.mkdir(parents=True, exist_ok=True)

    align_calls: list[dict[str, object]] = []
    pose_debug_calls: list[dict[str, object]] = []
    serialize_calls = {"count": 0}
    saved_phase_json: dict[str, dict[str, dict[str, float | str]]] = {}

    class FakeResult:
        def model_dump(self) -> dict[str, object]:
            return {
                "video": {},
                "similarity": {},
                "timeline": {},
                "pose_2d": {},
                "meta": {},
            }

    def fake_ensure_analysis_workspace(requested_analysis_id: UUID) -> Path:
        assert requested_analysis_id == analysis_id
        return workspace

    def fake_read_video_metadata(video_path: Path) -> VideoMetadata:
        if video_path in (reference_video, user_video):
            return VideoMetadata(fps=30.0, total_frames=120, width=1920, height=1080)
        if video_path == user_slow_path:
            return VideoMetadata(fps=30.0, total_frames=3_600, width=1920, height=1080)
        raise AssertionError(f"Unexpected metadata request: {video_path}")

    def fake_slow_video(input_path: Path, output_path: Path) -> None:
        output_path.write_bytes(input_path.read_bytes())

    def fake_extract_pose_from_slow_video(video_path: Path) -> list[dict[str, object]]:
        return [{"frame": 0, "timestamp_ms": 0.0, "detected": True, "landmarks": []}]

    def fake_detect_phase_markers(
        pose_frames: list[dict[str, object]],
        *,
        fps: float,
        handed: str,
    ) -> tuple[dict[str, tuple[object, ...]], object]:
        if fps != 30.0:
            raise AssertionError(f"Unexpected fps: {fps}")
        return {}, object()

    def fake_serialize_phase_markers(
        phases: dict[str, tuple[object, ...]],
        timestamps: object,
    ) -> dict[str, dict[str, float | str]]:
        serialize_calls["count"] += 1
        if serialize_calls["count"] == 1:
            return {
                "toss_start": {"timestamp": "00:00:30:00", "timestamp_ms": 30_000.0},
                "toss_end": {"timestamp": "00:01:00:00", "timestamp_ms": 60_000.0},
                "backswing_start": {"timestamp": "00:01:00:00", "timestamp_ms": 60_000.0},
                "backswing_end": {"timestamp": "00:01:30:00", "timestamp_ms": 90_000.0},
                "finish_start": {"timestamp": "00:01:30:00", "timestamp_ms": 90_000.0},
                "finish_end": {"timestamp": "00:02:00:00", "timestamp_ms": 120_000.0},
            }
        return {
            "toss_start": {"timestamp": "00:00:15:00", "timestamp_ms": 15_000.0},
            "toss_end": {"timestamp": "00:00:45:00", "timestamp_ms": 45_000.0},
            "backswing_start": {"timestamp": "00:00:45:00", "timestamp_ms": 45_000.0},
            "backswing_end": {"timestamp": "00:01:15:00", "timestamp_ms": 75_000.0},
            "finish_start": {"timestamp": "00:01:15:00", "timestamp_ms": 75_000.0},
            "finish_end": {"timestamp": "00:01:45:00", "timestamp_ms": 105_000.0},
        }

    def fake_save_phase_json(phases: dict[str, dict[str, float | str]], output_path: Path) -> None:
        saved_phase_json[output_path.name] = phases

    def fake_build_pose_debug_output_paths(output_dir: Path) -> SimpleNamespace:
        return SimpleNamespace(
            user_pose_debug_path=output_dir / "user_pose_slow_debug.mp4",
            reference_pose_debug_path=output_dir / "reference_pose_slow_debug.mp4",
        )

    def fake_render_pose_debug_video(
        video_path: Path,
        pose_frames: list[dict[str, object]],
        output_path: Path,
        *,
        label: str,
    ) -> None:
        pose_debug_calls.append(
            {
                "video_path": video_path,
                "pose_frames": pose_frames,
                "output_path": output_path,
                "label": label,
            }
        )

    def fake_align_videos(
        ref_phases: dict[str, dict[str, float | str]],
        ref_video: Path,
        target_phases: dict[str, dict[str, float | str]],
        target_video: Path,
        output_dir: Path,
        *,
        fps: float,
        name_suffix: str = "",
    ) -> SimpleNamespace:
        align_calls.append(
            {
                "ref_phases": ref_phases,
                "ref_video": ref_video,
                "target_phases": target_phases,
                "target_video": target_video,
                "output_dir": output_dir,
                "fps": fps,
                "name_suffix": name_suffix,
            }
        )
        return SimpleNamespace(
            user_aligned_path=workspace / "output_aligned.mp4",
            reference_aligned_path=workspace / "output2_aligned.mp4",
            phase_info={"toss": {"start_ms": 0.0, "end_ms": 1_000.0}},
            phase_info_path=workspace / "aligned_timestamps.json",
        )

    monkeypatch.setattr(service, "ensure_analysis_workspace", fake_ensure_analysis_workspace)
    monkeypatch.setattr(service, "read_video_metadata", fake_read_video_metadata)
    monkeypatch.setattr(service, "slow_video", fake_slow_video)
    monkeypatch.setattr(service, "extract_pose_from_slow_video", fake_extract_pose_from_slow_video)
    monkeypatch.setattr(service, "detect_phase_markers", fake_detect_phase_markers)
    monkeypatch.setattr(service, "serialize_phase_markers", fake_serialize_phase_markers)
    monkeypatch.setattr(service, "save_phase_json", fake_save_phase_json)
    monkeypatch.setattr(
        service,
        "build_pose_debug_output_paths",
        fake_build_pose_debug_output_paths,
    )
    monkeypatch.setattr(service, "render_pose_debug_video", fake_render_pose_debug_video)
    monkeypatch.setattr(service, "align_videos", fake_align_videos)
    monkeypatch.setattr(
        service,
        "build_dtw_path",
        lambda reference_pose_frames, user_pose_frames: [],
    )
    monkeypatch.setattr(
        service,
        "run_scoring_analysis",
        lambda reference_pose_frames, user_pose_frames, dtw_path, *, phase_info, fps: {},
    )
    monkeypatch.setattr(service, "extract_dense_pose", lambda aligned_path: [])
    monkeypatch.setattr(service, "build_analysis_result", lambda **kwargs: FakeResult())

    result = service._analyze_video(
        user_video,
        analysis_id=analysis_id,
        video_url=user_video.resolve().as_uri(),
        reference_video_path=reference_video,
        emit_slow_debug_artifacts=True,
    )

    assert result == {
        "video": {},
        "similarity": {},
        "timeline": {},
        "pose_2d": {},
        "meta": {},
    }
    assert saved_phase_json["ref_phases.json"]["toss_start"]["timestamp_ms"] == 30_000.0
    assert saved_phase_json["user_phases.json"]["toss_start"]["timestamp_ms"] == 15_000.0
    assert len(pose_debug_calls) == 2
    assert pose_debug_calls[0]["video_path"] == reference_slow_path
    assert pose_debug_calls[0]["output_path"] == workspace / "reference_pose_slow_debug.mp4"
    assert pose_debug_calls[0]["label"] == "reference_slow_pose"
    assert pose_debug_calls[1]["video_path"] == user_slow_path
    assert pose_debug_calls[1]["output_path"] == workspace / "user_pose_slow_debug.mp4"
    assert pose_debug_calls[1]["label"] == "user_slow_pose"
    assert len(align_calls) == 2

    service_align_call = align_calls[0]
    assert service_align_call["ref_video"] == reference_video
    assert service_align_call["target_video"] == user_video
    assert service_align_call["output_dir"] == workspace
    assert service_align_call["fps"] == 30.0
    assert service_align_call["name_suffix"] == ""
    assert service_align_call["ref_phases"]["toss_start"]["timestamp_ms"] == pytest.approx(1_000.0)
    assert service_align_call["ref_phases"]["finish_end"]["timestamp_ms"] == pytest.approx(4_000.0)
    assert service_align_call["target_phases"]["toss_start"]["timestamp_ms"] == pytest.approx(500.0)
    assert service_align_call["target_phases"]["finish_end"]["timestamp_ms"] == pytest.approx(
        3_500.0
    )

    slow_debug_align_call = align_calls[1]
    assert slow_debug_align_call["ref_video"] == reference_slow_path
    assert slow_debug_align_call["target_video"] == user_slow_path
    assert slow_debug_align_call["fps"] == 30.0
    assert slow_debug_align_call["name_suffix"] == SLOW_DEBUG_NAME_SUFFIX
    assert slow_debug_align_call["ref_phases"]["toss_start"]["timestamp_ms"] == 30_000.0
    assert slow_debug_align_call["target_phases"]["toss_start"]["timestamp_ms"] == 15_000.0
