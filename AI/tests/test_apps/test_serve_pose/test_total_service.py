from __future__ import annotations

import asyncio
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

from ai.apps.serve_pose.clip_provider import PlaceholderClipProvider
from ai.apps.serve_pose.schemas import (
    ClipUploadForm,
    DetectedServeClip,
    TotalAnalysisStartRequest,
    WannabeHandedness,
)
from ai.apps.serve_pose.total_service import (
    _collect_valid_detected_clips,
    _upload_single_clip_with_abort,
    run_total_analysis,
)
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


def test_placeholder_clip_provider_maps_detected_clips_to_forms() -> None:
    provider = PlaceholderClipProvider()
    forms = provider.build_clip_forms(
        _make_total_payload(),
        detected_clips=[
            DetectedServeClip(file_name="serve_1_100_200.mp4", local_clip_path="clips/serve_1.mp4"),
            DetectedServeClip(file_name="serve_2_300_420.mp4", local_clip_path="clips/serve_2.mp4"),
        ],
    )

    assert [form.file_name for form in forms] == ["serve_1_100_200.mp4", "serve_2_300_420.mp4"]
    assert [form.part_count for form in forms] == [1, 1]
    assert [form.local_clip_path for form in forms] == ["clips/serve_1.mp4", "clips/serve_2.mp4"]


def test_placeholder_clip_provider_returns_empty_when_detected_clips_missing() -> None:
    provider = PlaceholderClipProvider()

    assert provider.build_clip_forms(_make_total_payload()) == []
    assert provider.build_clip_forms(_make_total_payload(), detected_clips=[]) == []


def test_run_total_analysis_form_only_skips_upload_and_download(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SERVE_POSE_FORM_ONLY_MODE", "true")

    async def fail_if_orchestrate_called(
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
        raise AssertionError("orchestration must not run in form-only mode")

    def fail_if_upload_client_built() -> None:
        raise AssertionError("upload client must not be built in form-only mode")

    def fail_if_download_called(
        s3_bucket: str,
        s3_key: str,
        destination_path: Path,
    ) -> None:
        del s3_bucket
        del s3_key
        del destination_path
        raise AssertionError("download must not be called in form-only mode")

    def fail_if_detect_called(args: object) -> dict[str, object]:
        del args
        raise AssertionError("detect_serve must not be called in form-only mode")

    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._build_upload_client",
        fail_if_upload_client_built,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._download_input_video_from_s3",
        fail_if_download_called,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._orchestrate_clip_uploads",
        fail_if_orchestrate_called,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._run_detect_serve",
        fail_if_detect_called,
    )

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


def test_run_total_analysis_downloads_total_video_to_fixed_path_when_not_form_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SERVE_POSE_FORM_ONLY_MODE", "false")
    captured: dict[str, object] = {}

    workspace = Path("tests/.tmp/serve_pose_total")

    def fake_ensure_workspace(analysis_id: UUID) -> Path:
        assert analysis_id == TOTAL_ANALYSIS_ID
        workspace.mkdir(parents=True, exist_ok=True)
        captured["workspace"] = workspace
        return workspace

    def fake_download(
        s3_bucket: str,
        s3_key: str,
        destination_path: Path,
    ) -> None:
        captured["download_bucket"] = s3_bucket
        captured["download_key"] = s3_key
        captured["download_destination"] = destination_path

    def fake_detect_serve(args: object) -> dict[str, object]:
        captured["detect_args"] = args
        return {
            "serve_clips": [
                {"clip_path": str(workspace / "serve_clips" / "serve_1.mp4"), "skipped_reason": ""},
                {"clip_path": "", "skipped_reason": ""},
                {
                    "clip_path": str(workspace / "serve_clips" / "serve_2.mp4"),
                    "skipped_reason": "invalid_range",
                },
                {"clip_path": str(workspace / "serve_clips" / "serve_3.mp4"), "skipped_reason": ""},
            ]
        }

    class CapturingClipProvider:
        def build_clip_forms(
            self,
            payload: TotalAnalysisStartRequest,
            *,
            detected_clips: list[DetectedServeClip] | None = None,
            total_video_path: Path | None = None,
        ) -> list[ClipUploadForm]:
            captured["provider_payload_id"] = payload.total_analysis_id
            captured["provider_detected_clips"] = detected_clips
            captured["provider_total_video_path"] = total_video_path
            if not detected_clips:
                return []
            return [
                ClipUploadForm(
                    file_name=detected_clip.file_name,
                    part_count=1,
                    local_clip_path=detected_clip.local_clip_path,
                )
                for detected_clip in detected_clips
            ]

    async def fail_if_orchestrate_called(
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
        raise AssertionError("orchestration must not run in download-only stage")

    def fail_if_upload_client_built() -> None:
        raise AssertionError("upload client must not be built in download-only stage")

    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service.ensure_analysis_workspace",
        fake_ensure_workspace,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._download_input_video_from_s3",
        fake_download,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._run_detect_serve",
        fake_detect_serve,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._build_clip_provider",
        lambda: CapturingClipProvider(),
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._build_upload_client",
        fail_if_upload_client_built,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._orchestrate_clip_uploads",
        fail_if_orchestrate_called,
    )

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

    assert captured["download_bucket"] == "total"
    assert captured["download_key"] == "total/user-1/8f2a1b3c/serve.mp4"
    assert captured["download_destination"] == workspace / "input_total.mp4"
    detect_args = captured["detect_args"]
    assert detect_args.video == str(workspace / "input_total.mp4")
    assert detect_args.json_out == str(workspace / "detect_serve_result.json")
    assert detect_args.serve_clips_dir == str(workspace / "serve_clips")
    assert detect_args.left_handed is False

    assert captured["provider_payload_id"] == TOTAL_ANALYSIS_ID
    assert captured["provider_total_video_path"] == workspace / "input_total.mp4"

    detected_clips = captured["provider_detected_clips"]
    assert isinstance(detected_clips, list)
    assert [clip.file_name for clip in detected_clips] == ["serve_1.mp4", "serve_3.mp4"]
    assert [clip.local_clip_path for clip in detected_clips] == [
        str(workspace / "serve_clips" / "serve_1.mp4"),
        str(workspace / "serve_clips" / "serve_3.mp4"),
    ]


def test_collect_valid_detected_clips_filters_by_clip_path_and_skipped_reason() -> None:
    detected_clips, total_count = _collect_valid_detected_clips(
        {
            "serve_clips": [
                {"clip_path": "/tmp/serve_1.mp4", "skipped_reason": ""},
                {"clip_path": "", "skipped_reason": ""},
                {"clip_path": "/tmp/serve_2.mp4", "skipped_reason": "invalid_range"},
                {"clip_path": "/tmp/serve_3.mp4", "skipped_reason": ""},
            ]
        }
    )

    assert total_count == 4
    assert [clip.file_name for clip in detected_clips] == ["serve_1.mp4", "serve_3.mp4"]
    assert [clip.local_clip_path for clip in detected_clips] == [
        "/tmp/serve_1.mp4",
        "/tmp/serve_3.mp4",
    ]


def test_collect_valid_detected_clips_raises_when_serve_clips_schema_is_invalid() -> None:
    with pytest.raises(RuntimeError, match="serve_clips"):
        _collect_valid_detected_clips({"serve_clips": "not-a-list"})


def test_run_total_analysis_raises_when_detect_serve_fails(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setenv("SERVE_POSE_FORM_ONLY_MODE", "false")

    workspace = Path("tests/.tmp/serve_pose_total_detect_fail")
    workspace.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service.ensure_analysis_workspace",
        lambda analysis_id: workspace,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._download_input_video_from_s3",
        lambda s3_bucket, s3_key, destination_path: None,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._run_detect_serve",
        lambda args: (_ for _ in ()).throw(RuntimeError("detect boom")),
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._build_upload_client",
        lambda: (_ for _ in ()).throw(AssertionError("upload path must not run")),
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._orchestrate_clip_uploads",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("upload path must not run")
        ),
    )

    with pytest.raises(
        RuntimeError,
        match=f"detect_serve failed: total_analysis_id={TOTAL_ANALYSIS_ID}",
    ):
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

    assert "detect_serve execution failed" in caplog.text


def test_run_total_analysis_raises_when_no_valid_detected_clip_exists(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SERVE_POSE_FORM_ONLY_MODE", "false")

    workspace = Path("tests/.tmp/serve_pose_total_no_valid_clip")
    workspace.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service.ensure_analysis_workspace",
        lambda analysis_id: workspace,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._download_input_video_from_s3",
        lambda s3_bucket, s3_key, destination_path: None,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._run_detect_serve",
        lambda args: {
            "serve_clips": [
                {"clip_path": "", "skipped_reason": ""},
                {
                    "clip_path": str(workspace / "serve_clips" / "serve_1.mp4"),
                    "skipped_reason": "invalid",
                },
            ]
        },
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._build_clip_provider",
        lambda: PlaceholderClipProvider(),
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._build_upload_client",
        lambda: (_ for _ in ()).throw(AssertionError("upload path must not run")),
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._orchestrate_clip_uploads",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("upload path must not run")
        ),
    )

    with pytest.raises(
        RuntimeError,
        match=f"No valid serve clips detected: total_analysis_id={TOTAL_ANALYSIS_ID}",
    ):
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
            del upload_url
            del part_bytes
            raise RuntimeError("put part failed")

        async def complete_multipart(
            self,
            *,
            upload_id: str,
            object_key: str,
            bucket: str,
            parts: list[object],
        ) -> object:
            del upload_id
            del object_key
            del bucket
            del parts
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
            del s3_key
            raise AssertionError("notify must not be called when part upload fails")

    def part_payload_loader(
        form: ClipUploadForm,
        start_result: MultipartStartResult,
    ) -> list[bytes]:
        assert form.file_name == "clip_best1.mp4"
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
            del upload_url
            del part_bytes
            raise RuntimeError("put part failed")

        async def complete_multipart(
            self,
            *,
            upload_id: str,
            object_key: str,
            bucket: str,
            parts: list[object],
        ) -> object:
            del upload_id
            del object_key
            del bucket
            del parts
            raise AssertionError("complete must not be called when part upload fails")

        async def abort_multipart(
            self,
            *,
            upload_id: str,
            object_key: str,
            bucket: str,
        ) -> None:
            del upload_id
            del object_key
            del bucket
            raise RuntimeError("abort failed")

        async def notify_upload_complete(self, *, s3_key: str) -> None:
            del s3_key
            raise AssertionError("notify must not be called when part upload fails")

    def part_payload_loader(
        form: ClipUploadForm,
        start_result: MultipartStartResult,
    ) -> list[bytes]:
        assert form.file_name == "clip_best1.mp4"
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

