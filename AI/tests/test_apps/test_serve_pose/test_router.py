"""Tests for serve-pose API router."""

from __future__ import annotations

from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from ai.apps.serve_pose import router as serve_pose_router
from ai.apps.serve_pose.main import app

client = TestClient(app)


def test_health_returns_ok() -> None:
    """GET /health should return 200."""
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_analyze_returns_202(monkeypatch: pytest.MonkeyPatch) -> None:
    """POST /api/v1/analyses should return 202 Accepted."""
    captured: dict[str, object] = {}

    async def fake_run_analysis(
        analysis_id: UUID,
        video_url: str,
        callback_url: str,
        wannabe_id: UUID,
    ) -> None:
        captured["analysis_id"] = analysis_id
        captured["video_url"] = video_url
        captured["callback_url"] = callback_url
        captured["wannabe_id"] = wannabe_id

    monkeypatch.setattr(serve_pose_router, "run_analysis", fake_run_analysis)

    resp = client.post(
        "/api/v1/analyses",
        json={
            "analysisId": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
            "videoUrl": "https://example.com/videos/sample.mp4",
            "wannabeId": "6fa85f64-5717-4562-b3fc-2c963f66afa6",
            "callbackUrl": (
                "http://localhost:8080/api/v1/analyses/"
                "3fa85f64-5717-4562-b3fc-2c963f66afa6/complete"
            ),
        },
    )

    assert resp.status_code == 202
    body = resp.json()
    assert body["status"] == "accepted"
    assert body["analysisId"] == "3fa85f64-5717-4562-b3fc-2c963f66afa6"
    assert captured["analysis_id"] == UUID("3fa85f64-5717-4562-b3fc-2c963f66afa6")
    assert captured["wannabe_id"] == UUID("6fa85f64-5717-4562-b3fc-2c963f66afa6")
    assert captured["video_url"] == "https://example.com/videos/sample.mp4"
    assert (
        captured["callback_url"]
        == "http://localhost:8080/api/v1/analyses/3fa85f64-5717-4562-b3fc-2c963f66afa6/complete"
    )


def test_analyze_returns_422_when_analysis_id_is_missing() -> None:
    """Missing analysisId should fail validation."""
    resp = client.post(
        "/api/v1/analyses",
        json={
            "videoUrl": "https://example.com/videos/sample.mp4",
            "callbackUrl": "http://localhost:8080/api/v1/analyses/1/complete",
        },
    )

    assert resp.status_code == 422


def test_analyze_returns_422_when_video_url_is_missing() -> None:
    """Missing videoUrl should fail validation."""
    resp = client.post(
        "/api/v1/analyses",
        json={
            "analysisId": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
            "callbackUrl": "http://localhost:8080/api/v1/analyses/1/complete",
        },
    )

    assert resp.status_code == 422


def test_analyze_returns_422_when_wannabe_id_is_missing() -> None:
    """Missing wannabeId should fail validation."""
    resp = client.post(
        "/api/v1/analyses",
        json={
            "analysisId": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
            "videoUrl": "https://example.com/videos/sample.mp4",
            "callbackUrl": "http://localhost:8080/api/v1/analyses/1/complete",
        },
    )

    assert resp.status_code == 422


def test_analyze_returns_422_when_callback_url_is_missing() -> None:
    """Missing callbackUrl should fail validation."""
    resp = client.post(
        "/api/v1/analyses",
        json={
            "analysisId": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
            "videoUrl": "https://example.com/videos/sample.mp4",
        },
    )

    assert resp.status_code == 422
