from __future__ import annotations

import asyncio
from collections.abc import Iterator
from typing import Any
from uuid import UUID

import pytest

from ai.apps.serve_pose.clip_provider import PlaceholderClipProvider
from ai.apps.serve_pose.schemas import (
    BestWorst,
    ClipUploadForm,
    TotalAnalysisStartRequest,
    WannabeHandedness,
)
from ai.apps.serve_pose.total_service import _upload_single_clip_with_abort, run_total_analysis
from ai.apps.serve_pose.upload_client import MultipartPart, MultipartStartResult
from ai.core.config import get_settings

TOTAL_ANALYSIS_ID = UUID("8f2a1b3c-e29b-41d4-a716-446655440000")
WANNABE_ID = UUID("6fa85f64-5717-4562-b3fc-2c963f66afa6")


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> Iterator[None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _make_total_payload() -> TotalAnalysisStartRequest:
    return TotalAnalysisStartRequest(
        total_analysis_id=TOTAL_ANALYSIS_ID,
        s3_bucket="total",
        s3_key="total/user-1/8f2a1b3c/serve.mp4",
        player_info={"serve_start_time": 1.23, "player_index": 0, "keypoints": []},
        wannabe_id=WANNABE_ID,
        wannabe_name="Carlos Alcaraz",
        wannabe_handedness=WannabeHandedness.RIGHT,
    )


def test_placeholder_clip_provider_returns_fixed_six_forms() -> None:
    provider = PlaceholderClipProvider()
    forms = provider.build_clip_forms(_make_total_payload())

    assert [form.best_worst for form in forms] == [
        BestWorst.BEST1,
        BestWorst.BEST2,
        BestWorst.BEST3,
        BestWorst.WORST1,
        BestWorst.WORST2,
        BestWorst.WORST3,
    ]
    assert [form.file_name for form in forms] == [
        "clip_best1.mp4",
        "clip_best2.mp4",
        "clip_best3.mp4",
        "clip_worst1.mp4",
        "clip_worst2.mp4",
        "clip_worst3.mp4",
    ]
    assert [form.part_count for form in forms] == [1, 1, 1, 1, 1, 1]


def test_run_total_analysis_form_only_skips_upload_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SERVE_POSE_FORM_ONLY_MODE", "true")

    def fail_if_called() -> None:
        raise AssertionError("upload client must not be built in form-only mode")

    monkeypatch.setattr("ai.apps.serve_pose.total_service._build_upload_client", fail_if_called)

    asyncio.run(
        run_total_analysis(
            total_analysis_id=TOTAL_ANALYSIS_ID,
            s3_bucket="total",
            s3_key="total/user-1/8f2a1b3c/serve.mp4",
            player_info={"serve_start_time": 1.23},
            wannabe_id=WANNABE_ID,
            wannabe_name="Carlos Alcaraz",
            wannabe_handedness=WannabeHandedness.RIGHT,
        )
    )


def test_upload_single_clip_aborts_on_part_upload_failure() -> None:
    payload = _make_total_payload()
    clip_form = ClipUploadForm(
        file_name="clip_best1.mp4",
        best_worst=BestWorst.BEST1,
        part_count=1,
    )
    captured: dict[str, Any] = {"abort_called": False}

    class FakeUploadClient:
        async def get_download_url(self, video_id: UUID) -> object:
            raise AssertionError("not expected in this test")

        async def start_multipart(
            self,
            form: ClipUploadForm,
            *,
            total_analysis_id: UUID,
        ) -> MultipartStartResult:
            assert form.file_name == "clip_best1.mp4"
            assert total_analysis_id == TOTAL_ANALYSIS_ID
            return MultipartStartResult(
                analysis_id=UUID("11111111-1111-1111-1111-111111111111"),
                bucket="sub",
                s3_key="sub/total-1/sub-1/clip_best1.mp4",
                upload_id="upload-123",
                parts=[MultipartPart(part_number=1, upload_url="http://upload-part/1")],
            )

        async def put_part(self, upload_url: str, part_bytes: bytes) -> str:
            raise RuntimeError("put part failed")

        async def complete_multipart(
            self,
            *,
            upload_id: str,
            object_key: str,
            bucket: str,
            parts: list[object],
        ) -> object:
            raise AssertionError("complete must not be called when part upload fails")

        async def abort_multipart(
            self,
            *,
            upload_id: str,
            object_key: str,
            bucket: str,
        ) -> None:
            captured["abort_called"] = True
            captured["upload_id"] = upload_id
            captured["object_key"] = object_key
            captured["bucket"] = bucket

        async def notify_upload_complete(self, *, s3_key: str) -> None:
            raise AssertionError("notify must not be called when part upload fails")

    def part_payload_loader(
        form: ClipUploadForm,
        start_result: MultipartStartResult,
    ) -> list[bytes]:
        assert form.best_worst == BestWorst.BEST1
        assert start_result.upload_id == "upload-123"
        return [b"dummy-part"]

    with pytest.raises(RuntimeError, match="put part failed"):
        asyncio.run(
            _upload_single_clip_with_abort(
                payload,
                clip_form,
                upload_client=FakeUploadClient(),
                part_payload_loader=part_payload_loader,
            )
        )

    assert captured["abort_called"] is True
    assert captured["upload_id"] == "upload-123"
    assert captured["object_key"] == "sub/total-1/sub-1/clip_best1.mp4"
    assert captured["bucket"] == "sub"


def test_upload_single_clip_preserves_original_error_when_abort_fails(
    caplog: pytest.LogCaptureFixture,
) -> None:
    payload = _make_total_payload()
    clip_form = ClipUploadForm(
        file_name="clip_best1.mp4",
        best_worst=BestWorst.BEST1,
        part_count=1,
    )

    class FakeUploadClient:
        async def get_download_url(self, video_id: UUID) -> object:
            raise AssertionError("not expected in this test")

        async def start_multipart(
            self,
            form: ClipUploadForm,
            *,
            total_analysis_id: UUID,
        ) -> MultipartStartResult:
            assert form.file_name == "clip_best1.mp4"
            assert total_analysis_id == TOTAL_ANALYSIS_ID
            return MultipartStartResult(
                analysis_id=UUID("11111111-1111-1111-1111-111111111111"),
                bucket="sub",
                s3_key="sub/total-1/sub-1/clip_best1.mp4",
                upload_id="upload-123",
                parts=[MultipartPart(part_number=1, upload_url="http://upload-part/1")],
            )

        async def put_part(self, upload_url: str, part_bytes: bytes) -> str:
            raise RuntimeError("put part failed")

        async def complete_multipart(
            self,
            *,
            upload_id: str,
            object_key: str,
            bucket: str,
            parts: list[object],
        ) -> object:
            raise AssertionError("complete must not be called when part upload fails")

        async def abort_multipart(
            self,
            *,
            upload_id: str,
            object_key: str,
            bucket: str,
        ) -> None:
            raise RuntimeError("abort failed")

        async def notify_upload_complete(self, *, s3_key: str) -> None:
            raise AssertionError("notify must not be called when part upload fails")

    def part_payload_loader(
        form: ClipUploadForm,
        start_result: MultipartStartResult,
    ) -> list[bytes]:
        assert form.best_worst == BestWorst.BEST1
        assert start_result.upload_id == "upload-123"
        return [b"dummy-part"]

    with pytest.raises(RuntimeError, match="put part failed"):
        asyncio.run(
            _upload_single_clip_with_abort(
                payload,
                clip_form,
                upload_client=FakeUploadClient(),
                part_payload_loader=part_payload_loader,
            )
        )

    assert "Failed to abort multipart upload after clip upload failure" in caplog.text


def test_run_total_analysis_closes_upload_client_when_orchestration_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SERVE_POSE_FORM_ONLY_MODE", "false")
    captured: dict[str, bool] = {"closed": False}

    class FakeUploadClient:
        async def aclose(self) -> None:
            captured["closed"] = True

    async def fake_orchestrate(
        payload: TotalAnalysisStartRequest,
        clip_forms: list[ClipUploadForm],
        *,
        upload_client: object,
        part_payload_loader: object = object(),
    ) -> None:
        del payload
        del clip_forms
        del upload_client
        del part_payload_loader
        raise RuntimeError("orchestrate failed")

    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._build_upload_client",
        lambda: FakeUploadClient(),
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._orchestrate_clip_uploads",
        fake_orchestrate,
    )

    with pytest.raises(RuntimeError, match="orchestrate failed"):
        asyncio.run(
            run_total_analysis(
                total_analysis_id=TOTAL_ANALYSIS_ID,
                s3_bucket="total",
                s3_key="total/user-1/8f2a1b3c/serve.mp4",
                player_info={"serve_start_time": 1.23},
                wannabe_id=WANNABE_ID,
                wannabe_name="Carlos Alcaraz",
                wannabe_handedness=WannabeHandedness.RIGHT,
            )
        )

    assert captured["closed"] is True
