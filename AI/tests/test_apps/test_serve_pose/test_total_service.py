from __future__ import annotations

import asyncio
import json
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

from ai.apps.serve_pose.clip_provider import PlaceholderClipProvider
from ai.apps.serve_pose.schemas import (
    ClipUploadForm,
    DetectedServeClip,
    TotalAnalysisCompletePayload,
    TotalAnalysisStartRequest,
    WannabeHandedness,
)
from ai.apps.serve_pose.total_service import (
    _build_detect_serve_args,
    _calculate_part_count,
    _collect_valid_detected_clips,
    _normalize_player_seed,
    _upload_single_clip_with_abort,
    run_total_analysis,
)
from ai.apps.serve_pose.upload_client import MultipartPart, MultipartStartResult
from ai.core.config import get_settings

TOTAL_ANALYSIS_ID = UUID("8f2a1b3c-e29b-41d4-a716-446655440000")
WANNABE_ID = UUID("6fa85f64-5717-4562-b3fc-2c963f66afa6")
PART_SIZE_BYTES = 8 * 1024 * 1024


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


def _make_workspace(name: str) -> Path:
    workspace = Path("tests/.tmp") / name
    if workspace.exists():
        shutil.rmtree(workspace)
    workspace.mkdir(parents=True, exist_ok=True)
    return workspace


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


def test_calculate_part_count_boundary() -> None:
    assert _calculate_part_count(PART_SIZE_BYTES) == 1
    assert _calculate_part_count(PART_SIZE_BYTES + 1) == 2


def test_build_detect_serve_args_contains_crop_options() -> None:
    args = _build_detect_serve_args(
        input_video_path=Path("tests/.tmp/input_total.mp4"),
        workspace=Path("tests/.tmp/workspace"),
        left_handed=False,
    )

    assert args.crop_person is True
    assert args.crop_width == 360
    assert args.crop_height == 800
    assert args.analysis_id == ""


def test_build_detect_serve_args_sets_analysis_id_for_correlated_logging() -> None:
    args = _build_detect_serve_args(
        input_video_path=Path("tests/.tmp/input_total.mp4"),
        workspace=Path("tests/.tmp/workspace"),
        left_handed=False,
        total_analysis_id=TOTAL_ANALYSIS_ID,
    )

    assert args.analysis_id == str(TOTAL_ANALYSIS_ID)


def test_build_detect_serve_args_maps_new_player_seed_fields() -> None:
    seed_tracking = _normalize_player_seed(
        {
            "playerId": "player-1",
            "playerLabel": "Player 1",
            "bbox": {
                "x": 123.4,
                "y": 56.7,
                "width": 89.0,
                "height": 210.5,
            },
            "frameTimeMs": 3123.0,
        }
    )
    assert seed_tracking is not None

    args = _build_detect_serve_args(
        input_video_path=Path("tests/.tmp/input_total.mp4"),
        workspace=Path("tests/.tmp/workspace"),
        left_handed=True,
        seed_tracking=seed_tracking,
    )

    assert args.target_seed_frame_time_ms == 3123.0
    assert args.target_seed_bbox_x == 123.4
    assert args.target_seed_bbox_y == 56.7
    assert args.target_seed_bbox_width == 89.0
    assert args.target_seed_bbox_height == 210.5
    assert args.target_seed_player_id == "player-1"


def test_build_detect_serve_args_disables_seed_for_legacy_player_info() -> None:
    legacy_player_info = {"serve_start_time": 1.23, "player_index": 0, "keypoints": []}
    seed_tracking = _normalize_player_seed(legacy_player_info)
    assert seed_tracking is None

    args = _build_detect_serve_args(
        input_video_path=Path("tests/.tmp/input_total.mp4"),
        workspace=Path("tests/.tmp/workspace"),
        left_handed=False,
        seed_tracking=seed_tracking,
    )

    assert args.target_seed_frame_time_ms is None
    assert args.target_seed_bbox_x is None
    assert args.target_seed_bbox_y is None
    assert args.target_seed_bbox_width is None
    assert args.target_seed_bbox_height is None
    assert args.target_seed_player_id is None


def test_run_total_analysis_form_only_skips_download_upload_and_callback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SERVE_POSE_FORM_ONLY_MODE", "true")

    def fail_if_download_called(*args: object, **kwargs: object) -> None:
        del args
        del kwargs
        raise AssertionError("download must not be called in form-only mode")

    def fail_if_detect_called(*args: object, **kwargs: object) -> dict[str, object]:
        del args
        del kwargs
        raise AssertionError("detect_serve must not be called in form-only mode")

    def fail_if_upload_client_built() -> object:
        raise AssertionError("upload client must not be built in form-only mode")

    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._download_input_video_from_s3",
        fail_if_download_called,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._run_detect_serve",
        fail_if_detect_called,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._build_upload_client",
        fail_if_upload_client_built,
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


def test_run_total_analysis_success_uploads_and_notifies_and_keeps_manifest(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SERVE_POSE_FORM_ONLY_MODE", "false")
    workspace = _make_workspace("total-success")

    clip_dir = workspace / "serve_clips"
    clip_dir.mkdir(parents=True, exist_ok=True)
    clip_1 = clip_dir / "serve_1.mp4"
    clip_2 = clip_dir / "serve_2.mp4"
    clip_1.write_bytes(b"a" * PART_SIZE_BYTES)
    clip_2.write_bytes(b"b" * (PART_SIZE_BYTES + 1))

    class FakeUploadClient:
        def __init__(self) -> None:
            self.started_part_counts: list[int] = []
            self.started_files: list[str] = []
            self.put_calls: list[str] = []
            self.notify_upload_complete_keys: list[str] = []
            self.total_complete_payloads: list[TotalAnalysisCompletePayload] = []
            self.aclosed = False

        async def start_multipart(
            self,
            form: ClipUploadForm,
            *,
            total_analysis_id: UUID,
        ) -> MultipartStartResult:
            assert total_analysis_id == TOTAL_ANALYSIS_ID
            self.started_files.append(form.file_name)
            self.started_part_counts.append(form.part_count)
            return MultipartStartResult(
                analysis_id=UUID("11111111-1111-1111-1111-111111111111"),
                bucket="sub",
                s3_key=f"sub/{TOTAL_ANALYSIS_ID}/{form.file_name}",
                upload_id=f"upload-{form.file_name}",
                parts=[
                    MultipartPart(
                        part_number=part_number,
                        upload_url=f"http://upload/{form.file_name}/{part_number}",
                    )
                    for part_number in range(1, form.part_count + 1)
                ],
            )

        async def put_part(self, upload_url: str, part_bytes: bytes) -> str:
            assert part_bytes
            self.put_calls.append(upload_url)
            return '"etag"'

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
            return {"ok": True}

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
            raise AssertionError("abort must not be called in success case")

        async def notify_upload_complete(self, *, s3_key: str) -> None:
            self.notify_upload_complete_keys.append(s3_key)

        async def notify_total_analysis_complete(
            self,
            *,
            total_analysis_id: UUID,
            payload: TotalAnalysisCompletePayload,
        ) -> None:
            assert total_analysis_id == TOTAL_ANALYSIS_ID
            self.total_complete_payloads.append(payload)

        async def aclose(self) -> None:
            self.aclosed = True

    fake_upload_client = FakeUploadClient()

    def fake_workspace(analysis_id: UUID) -> Path:
        assert analysis_id == TOTAL_ANALYSIS_ID
        return workspace

    def fake_download(s3_bucket: str, s3_key: str, destination_path: Path) -> None:
        assert s3_bucket == "total"
        assert s3_key == "total/user-1/8f2a1b3c/serve.mp4"
        destination_path.write_bytes(b"input")

    def fake_detect(_: object) -> dict[str, object]:
        return {
            "serve_clips": [
                {"clip_path": str(clip_1), "skipped_reason": ""},
                {"clip_path": str(clip_2), "skipped_reason": ""},
            ]
        }

    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service.ensure_analysis_workspace",
        fake_workspace,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._download_input_video_from_s3",
        fake_download,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._run_detect_serve",
        fake_detect,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._build_upload_client",
        lambda: fake_upload_client,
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

    assert fake_upload_client.started_files == ["serve_1.mp4", "serve_2.mp4"]
    assert fake_upload_client.started_part_counts == [1, 2]
    assert len(fake_upload_client.put_calls) == 3
    assert len(fake_upload_client.notify_upload_complete_keys) == 2
    assert [
        payload.status for payload in fake_upload_client.total_complete_payloads
    ] == ["SUCCEEDED"]
    assert fake_upload_client.aclosed is True

    manifest_path = workspace / "clip_upload_manifest.json"
    manifest_payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert len(manifest_payload) == 2
    assert [entry["status"] for entry in manifest_payload] == ["SUCCEEDED", "SUCCEEDED"]
    assert [entry["part_count"] for entry in manifest_payload] == [1, 2]
    assert manifest_payload[0]["upload_id"] == "upload-serve_1.mp4"
    assert manifest_payload[1]["upload_id"] == "upload-serve_2.mp4"

    assert (workspace / "input_total.mp4").exists() is False
    assert (workspace / "input_total.mp4.part").exists() is False
    assert (workspace / "serve_clips").exists() is False
    assert manifest_path.exists() is True


def test_run_total_analysis_aborts_on_upload_failure_and_notifies_failed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SERVE_POSE_FORM_ONLY_MODE", "false")
    workspace = _make_workspace("total-fail")

    clip_dir = workspace / "serve_clips"
    clip_dir.mkdir(parents=True, exist_ok=True)
    clip_1 = clip_dir / "serve_1.mp4"
    clip_2 = clip_dir / "serve_2.mp4"
    clip_1.write_bytes(b"a" * 1024)
    clip_2.write_bytes(b"b" * 1024)

    captured: dict[str, Any] = {
        "start_files": [],
        "abort_called": False,
        "callback_statuses": [],
    }

    class FakeUploadClient:
        async def start_multipart(
            self,
            form: ClipUploadForm,
            *,
            total_analysis_id: UUID,
        ) -> MultipartStartResult:
            del total_analysis_id
            captured["start_files"].append(form.file_name)
            return MultipartStartResult(
                analysis_id=UUID("11111111-1111-1111-1111-111111111111"),
                bucket="sub",
                s3_key=f"sub/{TOTAL_ANALYSIS_ID}/{form.file_name}",
                upload_id=f"upload-{form.file_name}",
                parts=[MultipartPart(part_number=1, upload_url="http://upload/1")],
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
            raise AssertionError("complete must not be called")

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
            captured["abort_called"] = True

        async def notify_upload_complete(self, *, s3_key: str) -> None:
            del s3_key
            raise AssertionError("notify_upload_complete must not be called on failure")

        async def notify_total_analysis_complete(
            self,
            *,
            total_analysis_id: UUID,
            payload: TotalAnalysisCompletePayload,
        ) -> None:
            assert total_analysis_id == TOTAL_ANALYSIS_ID
            captured["callback_statuses"].append(payload.status)

        async def aclose(self) -> None:
            return None

    fake_upload_client = FakeUploadClient()

    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service.ensure_analysis_workspace",
        lambda analysis_id: workspace,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._download_input_video_from_s3",
        lambda s3_bucket, s3_key, destination_path: destination_path.write_bytes(b"input"),
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._run_detect_serve",
        lambda args: {
            "serve_clips": [
                {"clip_path": str(clip_1), "skipped_reason": ""},
                {"clip_path": str(clip_2), "skipped_reason": ""},
            ]
        },
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._build_upload_client",
        lambda: fake_upload_client,
    )

    with pytest.raises(RuntimeError, match="put part failed"):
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

    assert captured["abort_called"] is True
    assert captured["start_files"] == ["serve_1.mp4"]
    assert captured["callback_statuses"] == ["FAILED"]

    manifest_payload = json.loads(
        (workspace / "clip_upload_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest_payload[0]["status"] == "FAILED"
    assert "put part failed" in manifest_payload[0]["error"]
    assert manifest_payload[1]["status"] == "PENDING"
    assert (workspace / "serve_clips").exists() is False


def test_run_total_analysis_raises_when_callback_fails_after_processing_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SERVE_POSE_FORM_ONLY_MODE", "false")
    workspace = _make_workspace("total-callback-fail")

    class FakeUploadClient:
        async def start_multipart(
            self,
            form: ClipUploadForm,
            *,
            total_analysis_id: UUID,
        ) -> MultipartStartResult:
            del form
            del total_analysis_id
            raise AssertionError("multipart should not start when no valid clip")

        async def put_part(self, upload_url: str, part_bytes: bytes) -> str:
            del upload_url
            del part_bytes
            raise AssertionError("not expected")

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
            raise AssertionError("not expected")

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
            raise AssertionError("not expected")

        async def notify_upload_complete(self, *, s3_key: str) -> None:
            del s3_key
            raise AssertionError("not expected")

        async def notify_total_analysis_complete(
            self,
            *,
            total_analysis_id: UUID,
            payload: TotalAnalysisCompletePayload,
        ) -> None:
            del total_analysis_id
            del payload
            raise RuntimeError("callback failed")

        async def aclose(self) -> None:
            return None

    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service.ensure_analysis_workspace",
        lambda analysis_id: workspace,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._download_input_video_from_s3",
        lambda s3_bucket, s3_key, destination_path: destination_path.write_bytes(b"input"),
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._run_detect_serve",
        lambda args: {"serve_clips": [{"clip_path": "", "skipped_reason": ""}]},
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._build_upload_client",
        lambda: FakeUploadClient(),
    )

    with pytest.raises(
        RuntimeError,
        match="Failed to notify total-analysis completion to BE: .*status=FAILED",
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


def test_run_total_analysis_raises_when_no_valid_detected_clip_exists(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SERVE_POSE_FORM_ONLY_MODE", "false")
    workspace = _make_workspace("total-no-clip")
    captured: dict[str, Any] = {"statuses": []}

    class FakeUploadClient:
        async def start_multipart(
            self,
            form: ClipUploadForm,
            *,
            total_analysis_id: UUID,
        ) -> MultipartStartResult:
            del form
            del total_analysis_id
            raise AssertionError("multipart should not start when no valid clip")

        async def put_part(self, upload_url: str, part_bytes: bytes) -> str:
            del upload_url
            del part_bytes
            raise AssertionError("not expected")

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
            raise AssertionError("not expected")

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
            raise AssertionError("not expected")

        async def notify_upload_complete(self, *, s3_key: str) -> None:
            del s3_key
            raise AssertionError("not expected")

        async def notify_total_analysis_complete(
            self,
            *,
            total_analysis_id: UUID,
            payload: TotalAnalysisCompletePayload,
        ) -> None:
            assert total_analysis_id == TOTAL_ANALYSIS_ID
            captured["statuses"].append(payload.status)

        async def aclose(self) -> None:
            return None

    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service.ensure_analysis_workspace",
        lambda analysis_id: workspace,
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._download_input_video_from_s3",
        lambda s3_bucket, s3_key, destination_path: destination_path.write_bytes(b"input"),
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._run_detect_serve",
        lambda args: {
            "serve_clips": [
                {"clip_path": "", "skipped_reason": ""},
                {
                    "clip_path": str(workspace / "serve_clips" / "a.mp4"),
                    "skipped_reason": "invalid",
                },
            ]
        },
    )
    monkeypatch.setattr(
        "ai.apps.serve_pose.total_service._build_upload_client",
        lambda: FakeUploadClient(),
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

    assert captured["statuses"] == ["FAILED"]


def test_upload_single_clip_aborts_on_part_upload_failure() -> None:
    payload = _make_total_payload()
    clip_form = ClipUploadForm(
        file_name="clip_best1.mp4",
        part_count=1,
    )
    captured: dict[str, Any] = {"abort_called": False}

    class FakeUploadClient:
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

        async def notify_total_analysis_complete(
            self,
            *,
            total_analysis_id: UUID,
            payload: TotalAnalysisCompletePayload,
        ) -> None:
            del total_analysis_id
            del payload
            raise AssertionError("not expected")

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

        async def notify_total_analysis_complete(
            self,
            *,
            total_analysis_id: UUID,
            payload: TotalAnalysisCompletePayload,
        ) -> None:
            del total_analysis_id
            del payload
            raise AssertionError("not expected")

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
