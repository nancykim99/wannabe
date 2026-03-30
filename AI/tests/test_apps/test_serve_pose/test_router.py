"""serve-pose API 라우터 테스트."""

from __future__ import annotations

from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from ai.apps.serve_pose import router as serve_pose_router
from ai.apps.serve_pose.main import app
from ai.apps.serve_pose.schemas import WannabeHandedness

client = TestClient(app)

SUB_ANALYSIS_ID = "3fa85f64-5717-4562-b3fc-2c963f66afa6"
TOTAL_ANALYSIS_ID = "8f2a1b3c-e29b-41d4-a716-446655440000"
WANNABE_ID = "6fa85f64-5717-4562-b3fc-2c963f66afa6"


def _valid_sub_payload() -> dict[str, str]:
    return {
        "sub_analysis_id": SUB_ANALYSIS_ID,
        "total_analysis_id": TOTAL_ANALYSIS_ID,
        "s3_bucket": "sub",
        "s3_key": "sub/8f2a1b3c/3fa85f64/clip_best1.mp4",
        "wannabe_id": WANNABE_ID,
        "wannabe_name": "Carlos Alcaraz",
        "wannabe_handedness": "RIGHT",
    }


def _valid_total_payload() -> dict[str, object]:
    return {
        "total_analysis_id": TOTAL_ANALYSIS_ID,
        "s3_bucket": "total",
        "s3_key": "total/user-1/8f2a1b3c/serve.mp4",
        "player_info": {
            "serve_start_time": 1.23,
            "player_index": 0,
            "keypoints": [],
        },
        "wannabe_id": WANNABE_ID,
        "wannabe_name": "Carlos Alcaraz",
        "wannabe_handedness": "RIGHT",
    }


def test_health_returns_ok() -> None:
    """GET /health는 200을 반환해야 한다."""
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_start_sub_analysis_returns_202(monkeypatch: pytest.MonkeyPatch) -> None:
    """POST /analyses/sub/start는 202 Accepted를 반환해야 한다."""
    captured: dict[str, object] = {}

    async def fake_run_analysis(
        sub_analysis_id: UUID,
        total_analysis_id: UUID,
        s3_bucket: str,
        s3_key: str,
        wannabe_id: UUID,
        wannabe_name: str,
        wannabe_handedness: WannabeHandedness,
    ) -> None:
        captured["sub_analysis_id"] = sub_analysis_id
        captured["total_analysis_id"] = total_analysis_id
        captured["s3_bucket"] = s3_bucket
        captured["s3_key"] = s3_key
        captured["wannabe_id"] = wannabe_id
        captured["wannabe_name"] = wannabe_name
        captured["wannabe_handedness"] = wannabe_handedness

    monkeypatch.setattr(serve_pose_router, "run_analysis", fake_run_analysis)

    resp = client.post(
        "/analyses/sub/start",
        json=_valid_sub_payload(),
    )

    assert resp.status_code == 202
    body = resp.json()
    assert body == {"sub_analysis_id": SUB_ANALYSIS_ID, "status": "accepted"}
    assert captured["sub_analysis_id"] == UUID(SUB_ANALYSIS_ID)
    assert captured["total_analysis_id"] == UUID(TOTAL_ANALYSIS_ID)
    assert captured["s3_bucket"] == "sub"
    assert captured["s3_key"] == "sub/8f2a1b3c/3fa85f64/clip_best1.mp4"
    assert captured["wannabe_id"] == UUID(WANNABE_ID)
    assert captured["wannabe_name"] == "Carlos Alcaraz"
    assert captured["wannabe_handedness"] == WannabeHandedness.RIGHT


def test_start_sub_analysis_alias_returns_202(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    async def fake_run_analysis(
        sub_analysis_id: UUID,
        total_analysis_id: UUID,
        s3_bucket: str,
        s3_key: str,
        wannabe_id: UUID,
        wannabe_name: str,
        wannabe_handedness: WannabeHandedness,
    ) -> None:
        captured["sub_analysis_id"] = sub_analysis_id
        captured["total_analysis_id"] = total_analysis_id

    monkeypatch.setattr(serve_pose_router, "run_analysis", fake_run_analysis)

    resp = client.post(f"/analyses/sub/{SUB_ANALYSIS_ID}/start", json=_valid_sub_payload())

    assert resp.status_code == 202
    assert resp.json() == {"sub_analysis_id": SUB_ANALYSIS_ID, "status": "accepted"}
    assert captured["sub_analysis_id"] == UUID(SUB_ANALYSIS_ID)
    assert captured["total_analysis_id"] == UUID(TOTAL_ANALYSIS_ID)


def test_start_sub_analysis_alias_returns_422_for_path_payload_mismatch() -> None:
    payload = _valid_sub_payload()
    payload["sub_analysis_id"] = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"

    resp = client.post(f"/analyses/sub/{SUB_ANALYSIS_ID}/start", json=payload)

    assert resp.status_code == 422


def test_start_total_analysis_returns_202(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    async def fake_run_total_analysis(
        total_analysis_id: UUID,
        s3_bucket: str,
        s3_key: str,
        player_info: dict[str, object],
        wannabe_id: UUID,
        wannabe_name: str,
        wannabe_handedness: WannabeHandedness,
    ) -> None:
        captured["total_analysis_id"] = total_analysis_id
        captured["s3_bucket"] = s3_bucket
        captured["s3_key"] = s3_key
        captured["player_info"] = player_info
        captured["wannabe_id"] = wannabe_id
        captured["wannabe_name"] = wannabe_name
        captured["wannabe_handedness"] = wannabe_handedness

    monkeypatch.setattr(serve_pose_router, "run_total_analysis", fake_run_total_analysis)

    resp = client.post("/analyses/total/start", json=_valid_total_payload())

    assert resp.status_code == 202
    assert resp.json() == {"total_analysis_id": TOTAL_ANALYSIS_ID, "status": "accepted"}
    assert captured["total_analysis_id"] == UUID(TOTAL_ANALYSIS_ID)
    assert captured["s3_bucket"] == "total"
    assert captured["s3_key"] == "total/user-1/8f2a1b3c/serve.mp4"
    assert captured["player_info"] == {
        "serve_start_time": 1.23,
        "player_index": 0,
        "keypoints": [],
    }
    assert captured["wannabe_id"] == UUID(WANNABE_ID)
    assert captured["wannabe_name"] == "Carlos Alcaraz"
    assert captured["wannabe_handedness"] == WannabeHandedness.RIGHT


def test_start_sub_analysis_returns_422_when_field_missing() -> None:
    payload = _valid_sub_payload()
    payload.pop("wannabe_name")

    resp = client.post("/analyses/sub/start", json=payload)

    assert resp.status_code == 422


def test_start_sub_analysis_returns_422_for_invalid_enum() -> None:
    payload = _valid_sub_payload()
    payload["wannabe_handedness"] = "BOTH"

    resp = client.post("/analyses/sub/start", json=payload)

    assert resp.status_code == 422
