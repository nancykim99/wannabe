"""Tests for serve-pose API router."""

from __future__ import annotations

from fastapi.testclient import TestClient

from ai.apps.serve_pose.main import app

client = TestClient(app)


def test_health_returns_ok() -> None:
    """GET /health should return 200."""
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_analyze_returns_202() -> None:
    """POST /serve-pose/analyze should return 202 Accepted."""
    resp = client.post(
        "/serve-pose/analyze",
        json={
            "video_path": "data/test/sample.mp4",
            "callback_url": "http://localhost:8080/api/callback",
        },
    )
    assert resp.status_code == 202
    body = resp.json()
    assert body["status"] == "accepted"
    assert "task_id" in body
