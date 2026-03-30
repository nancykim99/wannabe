"""Tests for the serve-pose worker CLI."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from ai.workers import serve_pose_worker


def _worker_args() -> list[str]:
    return [
        "--video",
        "data/test/serve_pose/sample.mp4",
        "--callback-url",
        "http://callback.local/api/v1/analyses/sub/complete",
        "--fps",
        "30",
    ]


def test_main_sends_sub_analysis_complete_payload_on_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}
    monkeypatch.setattr(serve_pose_worker.uuid, "uuid4", lambda: SimpleNamespace(hex="fixed-task"))

    def fake_send_callback(callback_url: str, payload: dict[str, object]) -> bool:
        captured["callback_url"] = callback_url
        captured["payload"] = payload
        return True

    monkeypatch.setattr(serve_pose_worker, "send_callback", fake_send_callback)

    with pytest.raises(SystemExit) as exc_info:
        serve_pose_worker.main(_worker_args())

    assert exc_info.value.code == 0
    assert captured["callback_url"] == "http://callback.local/api/v1/analyses/sub/complete"
    assert captured["payload"] == {
        "status": "SUCCEEDED",
        "result_json": {"output_path": "outputs/fixed-task/result.json"},
        "error_message": None,
        "total_clip_count": None,
    }


def test_main_sends_failed_payload_when_success_builder_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}
    monkeypatch.setattr(serve_pose_worker.uuid, "uuid4", lambda: SimpleNamespace(hex="fixed-task"))

    def fake_success(cls: object, result_json: dict[str, object]) -> object:  # noqa: ARG001
        raise RuntimeError("forced-success-failure")

    monkeypatch.setattr(
        serve_pose_worker.SubAnalysisCompletePayload,
        "success",
        classmethod(fake_success),
    )

    def fake_send_callback(callback_url: str, payload: dict[str, object]) -> bool:
        captured["callback_url"] = callback_url
        captured["payload"] = payload
        return True

    monkeypatch.setattr(serve_pose_worker, "send_callback", fake_send_callback)

    with pytest.raises(SystemExit) as exc_info:
        serve_pose_worker.main(_worker_args())

    assert exc_info.value.code == 0
    assert captured["callback_url"] == "http://callback.local/api/v1/analyses/sub/complete"
    assert captured["payload"]["status"] == "FAILED"
    assert captured["payload"]["result_json"] is None
    assert captured["payload"]["error_message"] == "forced-success-failure"


def test_main_exits_with_code_1_when_callback_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(serve_pose_worker.uuid, "uuid4", lambda: SimpleNamespace(hex="fixed-task"))
    monkeypatch.setattr(serve_pose_worker, "send_callback", lambda callback_url, payload: False)

    with pytest.raises(SystemExit) as exc_info:
        serve_pose_worker.main(_worker_args())

    assert exc_info.value.code == 1
