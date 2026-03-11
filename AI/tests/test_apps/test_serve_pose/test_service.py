"""Tests for serve-pose analysis service."""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path
from uuid import UUID

import pytest

from ai.apps.serve_pose import service

Payload = dict[str, object]

ANALYSIS_ID = UUID("3fa85f64-5717-4562-b3fc-2c963f66afa6")
WANNABE_ID = UUID("6fa85f64-5717-4562-b3fc-2c963f66afa6")
CALLBACK_URL = "http://localhost:8080/api/v1/analyses/3fa85f64-5717-4562-b3fc-2c963f66afa6/complete"
VIDEO_URL = "https://example.com/videos/sample.mp4"
TMP_DIR = Path("tests/.tmp")


def _make_workspace_temp_video() -> Path:
    """Create a disposable temp video under the workspace."""
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(delete=False, dir=TMP_DIR, suffix=".mp4") as handle:
        handle.write(b"video")
        return Path(handle.name)


def test_run_analysis_sends_success_callback_and_cleans_up_temp_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Successful analysis should send a SUCCEEDED callback."""
    downloaded_file = _make_workspace_temp_video()
    captured: Payload = {}

    async def fake_download_video(video_url: str) -> Path:
        captured["video_url"] = video_url
        return downloaded_file

    def fake_analyze_video(
        video_path: Path,
        *,
        wannabe_id: UUID | None = None,
    ) -> Payload:
        captured["video_path"] = video_path
        captured["wannabe_id"] = wannabe_id
        return {"pose_score": 91.5, "frames": 120}

    async def fake_send_callback_async(callback_url: str, payload: Payload) -> bool:
        captured["callback_url"] = callback_url
        captured["payload"] = payload
        return True

    monkeypatch.setattr(service, "_download_video", fake_download_video)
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
    assert captured["video_path"] == downloaded_file
    assert captured["wannabe_id"] == WANNABE_ID
    assert captured["callback_url"] == CALLBACK_URL
    assert captured["payload"] == {
        "status": "SUCCEEDED",
        "progress_pct": 100,
        "result_json": {"pose_score": 91.5, "frames": 120},
    }
    assert downloaded_file.exists() is False


def test_run_analysis_sends_failed_callback_when_download_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Download failures should map to FAILED callback payloads."""
    captured: Payload = {}

    async def fake_download_video(video_url: str) -> Path:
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
    """Analysis failures should still clean up and notify BE."""
    downloaded_file = _make_workspace_temp_video()
    captured: Payload = {}

    async def fake_download_video(video_url: str) -> Path:
        return downloaded_file

    def fake_analyze_video(
        video_path: Path,
        *,
        wannabe_id: UUID | None = None,
    ) -> Payload:
        raise ValueError("analysis exploded")

    async def fake_send_callback_async(callback_url: str, payload: Payload) -> bool:
        captured["payload"] = payload
        return True

    monkeypatch.setattr(service, "_download_video", fake_download_video)
    monkeypatch.setattr(service, "_analyze_video", fake_analyze_video)
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    asyncio.run(
        service.run_analysis(
            analysis_id=ANALYSIS_ID,
            video_url=VIDEO_URL,
            callback_url=CALLBACK_URL,
        )
    )

    assert captured["payload"] == {
        "status": "FAILED",
        "error_message": "analysis exploded",
    }
    assert downloaded_file.exists() is False


def test_run_analysis_passes_none_wannabe_id(monkeypatch: pytest.MonkeyPatch) -> None:
    """wannabeId should remain optional through the analysis flow."""
    downloaded_file = _make_workspace_temp_video()
    captured: Payload = {}

    async def fake_download_video(video_url: str) -> Path:
        return downloaded_file

    def fake_analyze_video(
        video_path: Path,
        *,
        wannabe_id: UUID | None = None,
    ) -> Payload:
        captured["wannabe_id"] = wannabe_id
        return {"pose_score": 88}

    async def fake_send_callback_async(callback_url: str, payload: Payload) -> bool:
        captured["payload"] = payload
        return True

    monkeypatch.setattr(service, "_download_video", fake_download_video)
    monkeypatch.setattr(service, "_analyze_video", fake_analyze_video)
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    asyncio.run(
        service.run_analysis(
            analysis_id=ANALYSIS_ID,
            video_url=VIDEO_URL,
            callback_url=CALLBACK_URL,
            wannabe_id=None,
        )
    )

    assert captured["wannabe_id"] is None
    assert captured["payload"] == {
        "status": "SUCCEEDED",
        "progress_pct": 100,
        "result_json": {"pose_score": 88},
    }
