"""serve-pose 분석 서비스 테스트."""

from __future__ import annotations

import asyncio
import shutil
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import httpx
import pytest

from ai.apps.serve_pose import service
from ai.apps.serve_pose.pipeline.align import SLOW_DEBUG_NAME_SUFFIX
from ai.apps.serve_pose.pipeline.phase import ms_to_ts
from ai.apps.serve_pose.pipeline.video import SlowVideoMetadata, VideoMetadata
from ai.apps.serve_pose.schemas import WannabeHandedness
from ai.core.config import get_settings

Payload = dict[str, object]

SUB_ANALYSIS_ID = UUID("3fa85f64-5717-4562-b3fc-2c963f66afa6")
TOTAL_ANALYSIS_ID = UUID("8f2a1b3c-e29b-41d4-a716-446655440000")
WANNABE_ID = UUID("6fa85f64-5717-4562-b3fc-2c963f66afa6")
WANNABE_NAME = "Carlos Alcaraz"
CALLBACK_BASE_URL = "http://be-server:8080"
S3_BUCKET = "sub"
S3_KEY = "sub/8f2a1b3c/3fa85f64/clip_best1.mp4"
TMP_DIR = Path("tests/.tmp/serve_pose_service")


@pytest.fixture(autouse=True)
def _configure_callback_base_url(monkeypatch: pytest.MonkeyPatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("SERVE_POSE_CALLBACK_BASE_URL", CALLBACK_BASE_URL)
    monkeypatch.setenv("S3_ENDPOINT_URL", "http://minio:9000")
    monkeypatch.setenv("S3_ACCESS_KEY_ID", "minio")
    monkeypatch.setenv("S3_SECRET_ACCESS_KEY", "miniopass")
    yield
    get_settings.cache_clear()


def _complete_callback_url(sub_analysis_id: UUID = SUB_ANALYSIS_ID) -> str:
    return f"{CALLBACK_BASE_URL}/api/v1/analyses/sub/{sub_analysis_id}/complete"


def _make_workspace(sub_analysis_id: UUID = SUB_ANALYSIS_ID) -> Path:
    workspace = TMP_DIR / str(sub_analysis_id)
    if workspace.exists():
        if workspace.is_dir():
            shutil.rmtree(workspace)
        else:
            workspace.unlink()
    workspace.mkdir(parents=True, exist_ok=True)
    return workspace


def _make_local_dir(name: str) -> Path:
    directory = TMP_DIR / name
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def test_build_complete_callback_url_uses_fixed_path() -> None:
    assert (
        service._build_complete_callback_url(
            "http://be-server:8080/",
            SUB_ANALYSIS_ID,
        )
        == _complete_callback_url()
    )


def test_complete_callback_response_validator_requires_non_empty_file_url() -> None:
    valid_response = httpx.Response(
        status_code=200,
        json={"status": "OK", "code": 200, "message": "ok", "data": None},
    )
    invalid_data_response = httpx.Response(
        status_code=200,
        json={"status": "OK", "code": 200, "data": "   "},
    )
    invalid_schema_response = httpx.Response(
        status_code=200,
        json={"status": "OK", "code": 200, "data": None},
    )
    invalid_json_response = httpx.Response(status_code=200, content=b"{not-a-json")
    non_dict_payload_response = httpx.Response(
        status_code=200,
        json=["OK", 200, "s3://bucket/result.json"],
    )
    unread_stream_response = httpx.Response(
        status_code=200,
        stream=httpx.ByteStream(b'{"status":"OK","code":200,"message":"ok","data":null}'),
    )

    assert service._is_complete_callback_response_valid(valid_response) is True
    assert service._is_complete_callback_response_valid(invalid_data_response) is False
    assert service._is_complete_callback_response_valid(invalid_schema_response) is False
    assert service._is_complete_callback_response_valid(invalid_json_response) is False
    assert service._is_complete_callback_response_valid(non_dict_payload_response) is False
    assert service._is_complete_callback_response_valid(unread_stream_response) is False


def test_run_analysis_sends_success_callback_and_keeps_workspace_artifacts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """분석이 성공하면 SUCCEEDED callback을 전송해야 한다."""
    workspace = _make_workspace()
    local_input_file = workspace / "input.mp4"
    reference_file = workspace / "reference.mp4"
    captured: Payload = {}

    def fake_workspace(analysis_id: UUID) -> Path:
        captured["workspace"] = workspace
        return workspace

    def fake_get_reference_video_path(wannabe_id: UUID) -> Path:
        captured["reference_lookup_wannabe_id"] = wannabe_id
        return reference_file

    def fake_analyze_video(
        user_video_path: Path,
        *,
        analysis_id: UUID,
        video_url: str,
        reference_video_path: Path,
        handedness: str = "right",
    ) -> Payload:
        captured["video_path"] = user_video_path
        captured["analysis_id"] = analysis_id
        captured["analysis_video_url"] = video_url
        captured["reference_video_path"] = reference_video_path
        captured["handedness"] = handedness
        return {
            "video": {},
            "similarity": {},
            "timeline": {},
            "pose_2d_reference": {},
            "pose_2d_user": {},
            "meta": {},
        }

    def fake_download_input_video_from_s3(
        s3_bucket: str,
        s3_key: str,
        destination_path: Path,
    ) -> None:
        captured["download_bucket"] = s3_bucket
        captured["download_key"] = s3_key
        captured["download_destination"] = destination_path
        destination_path.write_bytes(b"video")

    async def fake_send_callback_async(
        callback_url: str,
        payload: Payload,
        **kwargs: object,
    ) -> bool:
        captured["callback_url"] = callback_url
        captured["payload"] = payload
        captured["callback_kwargs"] = kwargs
        return True

    monkeypatch.setattr(service, "ensure_analysis_workspace", fake_workspace)
    monkeypatch.setattr(service, "get_reference_video_path", fake_get_reference_video_path)
    monkeypatch.setattr(service, "_download_input_video_from_s3", fake_download_input_video_from_s3)
    monkeypatch.setattr(service, "_analyze_video", fake_analyze_video)
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    asyncio.run(
        service.run_analysis(
            sub_analysis_id=SUB_ANALYSIS_ID,
            total_analysis_id=TOTAL_ANALYSIS_ID,
            s3_bucket=S3_BUCKET,
            s3_key=S3_KEY,
            wannabe_id=WANNABE_ID,
            wannabe_name=WANNABE_NAME,
            wannabe_handedness=WannabeHandedness.RIGHT,
        )
    )

    assert captured["video_path"] == local_input_file
    assert captured["analysis_id"] == SUB_ANALYSIS_ID
    assert captured["analysis_video_url"] == f"s3://{S3_BUCKET}/{S3_KEY}"
    assert captured["download_bucket"] == S3_BUCKET
    assert captured["download_key"] == S3_KEY
    assert captured["download_destination"] == local_input_file
    assert captured["reference_lookup_wannabe_id"] == WANNABE_ID
    assert captured["reference_video_path"] == reference_file
    assert captured["handedness"] == "right"
    assert captured["callback_url"] == _complete_callback_url()
    assert captured["callback_kwargs"]["api_key_header_name"] == "X-AI-Key"
    assert captured["callback_kwargs"]["retry_on_client_errors"] is False
    assert callable(captured["callback_kwargs"]["response_validator"])
    assert captured["payload"] == {
        "status": "SUCCEEDED",
        "result_json": {
            "video": {},
            "similarity": {},
            "timeline": {},
            "pose_2d_reference": {},
            "pose_2d_user": {},
            "meta": {},
        },
        "error_message": None,
        "total_clip_count": None,
    }
    assert local_input_file.exists() is False


def test_run_analysis_sends_failed_callback_when_download_fails_and_cleans_temp_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """S3 다운로드 실패를 FAILED callback으로 매핑하고 `.part` 정리를 검증한다."""
    workspace = _make_workspace()
    local_input_file = workspace / "input.mp4"
    part_file = Path(f"{local_input_file}.part")
    captured: Payload = {}

    monkeypatch.setattr(service, "ensure_analysis_workspace", lambda analysis_id: workspace)

    def fake_download_input_video_from_s3(
        s3_bucket: str,
        s3_key: str,
        destination_path: Path,
    ) -> None:
        part_file.write_bytes(b"partial")
        raise RuntimeError("download exploded")

    async def fake_send_callback_async(
        callback_url: str,
        payload: Payload,
        **kwargs: object,
    ) -> bool:
        captured["callback_url"] = callback_url
        captured["payload"] = payload
        captured["callback_kwargs"] = kwargs
        return True

    monkeypatch.setattr(service, "_download_input_video_from_s3", fake_download_input_video_from_s3)
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    asyncio.run(
        service.run_analysis(
            sub_analysis_id=SUB_ANALYSIS_ID,
            total_analysis_id=TOTAL_ANALYSIS_ID,
            s3_bucket=S3_BUCKET,
            s3_key=S3_KEY,
            wannabe_id=WANNABE_ID,
            wannabe_name=WANNABE_NAME,
            wannabe_handedness=WannabeHandedness.RIGHT,
        )
    )

    assert captured["callback_url"] == _complete_callback_url()
    assert captured["callback_kwargs"]["api_key_header_name"] == "X-AI-Key"
    assert captured["callback_kwargs"]["retry_on_client_errors"] is False
    assert captured["payload"]["status"] == "FAILED"
    assert captured["payload"]["result_json"] is None
    assert "download exploded" in str(captured["payload"]["error_message"])
    assert local_input_file.exists() is False
    assert part_file.exists() is False


def test_run_analysis_normalizes_s3_key_before_download(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace = _make_workspace()
    reference_file = workspace / "reference.mp4"
    captured: Payload = {}

    monkeypatch.setattr(service, "ensure_analysis_workspace", lambda analysis_id: workspace)
    monkeypatch.setattr(service, "get_reference_video_path", lambda wannabe_id: reference_file)

    def fake_download_input_video_from_s3(
        s3_bucket: str,
        s3_key: str,
        destination_path: Path,
    ) -> None:
        captured["download_bucket"] = s3_bucket
        captured["download_key"] = s3_key
        destination_path.write_bytes(b"video")

    def fake_analyze_video(
        user_video_path: Path,
        *,
        analysis_id: UUID,
        video_url: str,
        reference_video_path: Path,
        handedness: str = "right",
    ) -> Payload:
        captured["analysis_video_url"] = video_url
        return {"video": {}, "similarity": {}, "timeline": {}, "pose_2d": {}, "meta": {}}

    async def fake_send_callback_async(
        callback_url: str,
        payload: Payload,
        **kwargs: object,
    ) -> bool:
        return True

    monkeypatch.setattr(service, "_download_input_video_from_s3", fake_download_input_video_from_s3)
    monkeypatch.setattr(service, "_analyze_video", fake_analyze_video)
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    asyncio.run(
        service.run_analysis(
            sub_analysis_id=SUB_ANALYSIS_ID,
            total_analysis_id=TOTAL_ANALYSIS_ID,
            s3_bucket=S3_BUCKET,
            s3_key=f"/{S3_KEY}",
            wannabe_id=WANNABE_ID,
            wannabe_name=WANNABE_NAME,
            wannabe_handedness=WannabeHandedness.RIGHT,
        )
    )

    assert captured["download_bucket"] == S3_BUCKET
    assert captured["download_key"] == S3_KEY
    assert captured["analysis_video_url"] == f"s3://{S3_BUCKET}/{S3_KEY}"


def test_run_analysis_sends_failed_callback_when_analysis_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """분석 실패 시 산출물을 보존하고 BE에 실패를 알려야 한다."""
    workspace = _make_workspace()
    local_input_file = workspace / "input.mp4"
    reference_file = workspace / "reference.mp4"
    captured: Payload = {}

    monkeypatch.setattr(service, "ensure_analysis_workspace", lambda analysis_id: workspace)

    def fake_analyze_video(
        user_video_path: Path,
        *,
        analysis_id: UUID,
        video_url: str,
        reference_video_path: Path,
        handedness: str = "right",
    ) -> Payload:
        raise ValueError("analysis exploded")

    def fake_download_input_video_from_s3(
        s3_bucket: str,
        s3_key: str,
        destination_path: Path,
    ) -> None:
        destination_path.write_bytes(b"video")

    async def fake_send_callback_async(
        callback_url: str,
        payload: Payload,
        **kwargs: object,
    ) -> bool:
        captured["callback_url"] = callback_url
        captured["payload"] = payload
        captured["callback_kwargs"] = kwargs
        return True

    monkeypatch.setattr(service, "get_reference_video_path", lambda wannabe_id: reference_file)
    monkeypatch.setattr(service, "_download_input_video_from_s3", fake_download_input_video_from_s3)
    monkeypatch.setattr(service, "_analyze_video", fake_analyze_video)
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    asyncio.run(
        service.run_analysis(
            sub_analysis_id=SUB_ANALYSIS_ID,
            total_analysis_id=TOTAL_ANALYSIS_ID,
            s3_bucket=S3_BUCKET,
            s3_key=S3_KEY,
            wannabe_id=WANNABE_ID,
            wannabe_name=WANNABE_NAME,
            wannabe_handedness=WannabeHandedness.RIGHT,
        )
    )

    assert captured["payload"] == {
        "status": "FAILED",
        "result_json": None,
        "error_message": "analysis exploded",
        "total_clip_count": None,
    }
    assert captured["callback_url"] == _complete_callback_url()
    assert captured["callback_kwargs"]["api_key_header_name"] == "X-AI-Key"
    assert captured["callback_kwargs"]["retry_on_client_errors"] is False
    assert local_input_file.exists() is False


def test_run_analysis_maps_left_handedness_for_pipeline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """요청의 LEFT handedness는 pipeline 'left'로 매핑해야 한다."""
    workspace = _make_workspace()
    local_input_file = workspace / "input.mp4"
    reference_file = workspace / "reference.mp4"
    captured: Payload = {}

    monkeypatch.setattr(service, "ensure_analysis_workspace", lambda analysis_id: workspace)
    monkeypatch.setattr(service, "get_reference_video_path", lambda wannabe_id: reference_file)

    def fake_analyze_video(
        user_video_path: Path,
        *,
        analysis_id: UUID,
        video_url: str,
        reference_video_path: Path,
        handedness: str = "right",
    ) -> Payload:
        captured["handedness"] = handedness
        return {
            "video": {},
            "similarity": {},
            "timeline": {},
            "pose_2d_reference": {},
            "pose_2d_user": {},
            "meta": {},
        }

    def fake_download_input_video_from_s3(
        s3_bucket: str,
        s3_key: str,
        destination_path: Path,
    ) -> None:
        destination_path.write_bytes(b"video")

    async def fake_send_callback_async(
        callback_url: str,
        payload: Payload,
        **kwargs: object,
    ) -> bool:
        captured["callback_url"] = callback_url
        captured["payload"] = payload
        captured["callback_kwargs"] = kwargs
        return True

    monkeypatch.setattr(service, "_download_input_video_from_s3", fake_download_input_video_from_s3)
    monkeypatch.setattr(service, "_analyze_video", fake_analyze_video)
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    asyncio.run(
        service.run_analysis(
            sub_analysis_id=SUB_ANALYSIS_ID,
            total_analysis_id=TOTAL_ANALYSIS_ID,
            s3_bucket=S3_BUCKET,
            s3_key=S3_KEY,
            wannabe_id=WANNABE_ID,
            wannabe_name=WANNABE_NAME,
            wannabe_handedness=WannabeHandedness.LEFT,
        )
    )

    assert captured["handedness"] == "left"
    assert captured["callback_url"] == _complete_callback_url()
    assert captured["callback_kwargs"]["api_key_header_name"] == "X-AI-Key"
    assert captured["callback_kwargs"]["retry_on_client_errors"] is False
    assert captured["payload"]["error_message"] is None
    assert local_input_file.exists() is False


def test_run_analysis_sets_total_clip_count_from_detect_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sub_workspace = _make_workspace(SUB_ANALYSIS_ID)
    total_workspace = _make_workspace(TOTAL_ANALYSIS_ID)
    local_input_file = sub_workspace / "input.mp4"
    reference_file = sub_workspace / "reference.mp4"
    detect_result_file = total_workspace / "detect_serve_result.json"
    detect_result_file.write_text('{"serve_count": 7}', encoding="utf-8")
    captured: Payload = {}

    def fake_workspace(analysis_id: UUID) -> Path:
        if analysis_id == SUB_ANALYSIS_ID:
            return sub_workspace
        if analysis_id == TOTAL_ANALYSIS_ID:
            return total_workspace
        raise AssertionError(f"Unexpected analysis id: {analysis_id}")

    def fake_analyze_video(
        user_video_path: Path,
        *,
        analysis_id: UUID,
        video_url: str,
        reference_video_path: Path,
        handedness: str = "right",
    ) -> Payload:
        return {
            "video": {},
            "similarity": {},
            "timeline": {},
            "pose_2d_reference": {},
            "pose_2d_user": {},
            "meta": {},
        }

    def fake_download_input_video_from_s3(
        s3_bucket: str,
        s3_key: str,
        destination_path: Path,
    ) -> None:
        destination_path.write_bytes(b"video")

    async def fake_send_callback_async(
        callback_url: str,
        payload: Payload,
        **kwargs: object,
    ) -> bool:
        captured["callback_url"] = callback_url
        captured["payload"] = payload
        return True

    monkeypatch.setattr(service, "ensure_analysis_workspace", fake_workspace)
    monkeypatch.setattr(service, "get_reference_video_path", lambda _: reference_file)
    monkeypatch.setattr(service, "_download_input_video_from_s3", fake_download_input_video_from_s3)
    monkeypatch.setattr(service, "_analyze_video", fake_analyze_video)
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    asyncio.run(
        service.run_analysis(
            sub_analysis_id=SUB_ANALYSIS_ID,
            total_analysis_id=TOTAL_ANALYSIS_ID,
            s3_bucket=S3_BUCKET,
            s3_key=S3_KEY,
            wannabe_id=WANNABE_ID,
            wannabe_name=WANNABE_NAME,
            wannabe_handedness=WannabeHandedness.RIGHT,
        )
    )

    assert captured["callback_url"] == _complete_callback_url()
    assert captured["payload"]["status"] == "SUCCEEDED"
    assert captured["payload"]["total_clip_count"] == 7
    assert local_input_file.exists() is False


def test_run_analysis_keeps_total_clip_count_on_failed_analysis(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sub_workspace = _make_workspace(SUB_ANALYSIS_ID)
    total_workspace = _make_workspace(TOTAL_ANALYSIS_ID)
    local_input_file = sub_workspace / "input.mp4"
    reference_file = sub_workspace / "reference.mp4"
    detect_result_file = total_workspace / "detect_serve_result.json"
    detect_result_file.write_text('{"serve_count": 9}', encoding="utf-8")
    captured: Payload = {}

    def fake_workspace(analysis_id: UUID) -> Path:
        if analysis_id == SUB_ANALYSIS_ID:
            return sub_workspace
        if analysis_id == TOTAL_ANALYSIS_ID:
            return total_workspace
        raise AssertionError(f"Unexpected analysis id: {analysis_id}")

    def fake_download_input_video_from_s3(
        s3_bucket: str,
        s3_key: str,
        destination_path: Path,
    ) -> None:
        destination_path.write_bytes(b"video")

    def fake_analyze_video(
        user_video_path: Path,
        *,
        analysis_id: UUID,
        video_url: str,
        reference_video_path: Path,
        handedness: str = "right",
    ) -> Payload:
        raise RuntimeError("analysis exploded")

    async def fake_send_callback_async(
        callback_url: str,
        payload: Payload,
        **kwargs: object,
    ) -> bool:
        captured["callback_url"] = callback_url
        captured["payload"] = payload
        return True

    monkeypatch.setattr(service, "ensure_analysis_workspace", fake_workspace)
    monkeypatch.setattr(service, "get_reference_video_path", lambda _: reference_file)
    monkeypatch.setattr(service, "_download_input_video_from_s3", fake_download_input_video_from_s3)
    monkeypatch.setattr(service, "_analyze_video", fake_analyze_video)
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    asyncio.run(
        service.run_analysis(
            sub_analysis_id=SUB_ANALYSIS_ID,
            total_analysis_id=TOTAL_ANALYSIS_ID,
            s3_bucket=S3_BUCKET,
            s3_key=S3_KEY,
            wannabe_id=WANNABE_ID,
            wannabe_name=WANNABE_NAME,
            wannabe_handedness=WannabeHandedness.RIGHT,
        )
    )

    assert captured["callback_url"] == _complete_callback_url()
    assert captured["payload"]["status"] == "FAILED"
    assert captured["payload"]["total_clip_count"] == 9
    assert "analysis exploded" in str(captured["payload"]["error_message"])
    assert local_input_file.exists() is False


def test_run_analysis_sets_total_clip_count_null_when_detect_result_missing(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    sub_workspace = _make_workspace(SUB_ANALYSIS_ID)
    total_workspace = _make_workspace(TOTAL_ANALYSIS_ID)
    reference_file = sub_workspace / "reference.mp4"
    captured: Payload = {}

    def fake_workspace(analysis_id: UUID) -> Path:
        if analysis_id == SUB_ANALYSIS_ID:
            return sub_workspace
        if analysis_id == TOTAL_ANALYSIS_ID:
            return total_workspace
        raise AssertionError(f"Unexpected analysis id: {analysis_id}")

    def fake_download_input_video_from_s3(
        s3_bucket: str,
        s3_key: str,
        destination_path: Path,
    ) -> None:
        destination_path.write_bytes(b"video")

    async def fake_send_callback_async(
        callback_url: str,
        payload: Payload,
        **kwargs: object,
    ) -> bool:
        captured["payload"] = payload
        return True

    monkeypatch.setattr(service, "ensure_analysis_workspace", fake_workspace)
    monkeypatch.setattr(service, "get_reference_video_path", lambda _: reference_file)
    monkeypatch.setattr(service, "_download_input_video_from_s3", fake_download_input_video_from_s3)
    monkeypatch.setattr(
        service,
        "_analyze_video",
        lambda *args, **kwargs: {
            "video": {},
            "similarity": {},
            "timeline": {},
            "pose_2d_reference": {},
            "pose_2d_user": {},
            "meta": {},
        },
    )
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    caplog.set_level("WARNING", logger="ai.apps.serve_pose.service")
    asyncio.run(
        service.run_analysis(
            sub_analysis_id=SUB_ANALYSIS_ID,
            total_analysis_id=TOTAL_ANALYSIS_ID,
            s3_bucket=S3_BUCKET,
            s3_key=S3_KEY,
            wannabe_id=WANNABE_ID,
            wannabe_name=WANNABE_NAME,
            wannabe_handedness=WannabeHandedness.RIGHT,
        )
    )

    assert captured["payload"]["status"] == "SUCCEEDED"
    assert captured["payload"]["total_clip_count"] is None
    assert any(
        "detect_serve result file not found; total_clip_count is null" in message
        for message in caplog.messages
    )


@pytest.mark.parametrize(
    ("raw_payload", "expected_warning_fragment"),
    [
        ("{not-valid-json", "Failed to read detect_serve result; total_clip_count is null"),
        (
            '{"serve_count":"invalid"}',
            "Invalid serve_count in detect_serve result; total_clip_count",
        ),
    ],
)
def test_run_analysis_sets_total_clip_count_null_when_detect_result_invalid(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    raw_payload: str,
    expected_warning_fragment: str,
) -> None:
    sub_workspace = _make_workspace(SUB_ANALYSIS_ID)
    total_workspace = _make_workspace(TOTAL_ANALYSIS_ID)
    reference_file = sub_workspace / "reference.mp4"
    detect_result_file = total_workspace / "detect_serve_result.json"
    detect_result_file.write_text(raw_payload, encoding="utf-8")
    captured: Payload = {}

    def fake_workspace(analysis_id: UUID) -> Path:
        if analysis_id == SUB_ANALYSIS_ID:
            return sub_workspace
        if analysis_id == TOTAL_ANALYSIS_ID:
            return total_workspace
        raise AssertionError(f"Unexpected analysis id: {analysis_id}")

    def fake_download_input_video_from_s3(
        s3_bucket: str,
        s3_key: str,
        destination_path: Path,
    ) -> None:
        destination_path.write_bytes(b"video")

    async def fake_send_callback_async(
        callback_url: str,
        payload: Payload,
        **kwargs: object,
    ) -> bool:
        captured["payload"] = payload
        return True

    monkeypatch.setattr(service, "ensure_analysis_workspace", fake_workspace)
    monkeypatch.setattr(service, "get_reference_video_path", lambda _: reference_file)
    monkeypatch.setattr(service, "_download_input_video_from_s3", fake_download_input_video_from_s3)
    monkeypatch.setattr(
        service,
        "_analyze_video",
        lambda *args, **kwargs: {
            "video": {},
            "similarity": {},
            "timeline": {},
            "pose_2d_reference": {},
            "pose_2d_user": {},
            "meta": {},
        },
    )
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    caplog.set_level("WARNING", logger="ai.apps.serve_pose.service")
    asyncio.run(
        service.run_analysis(
            sub_analysis_id=SUB_ANALYSIS_ID,
            total_analysis_id=TOTAL_ANALYSIS_ID,
            s3_bucket=S3_BUCKET,
            s3_key=S3_KEY,
            wannabe_id=WANNABE_ID,
            wannabe_name=WANNABE_NAME,
            wannabe_handedness=WannabeHandedness.RIGHT,
        )
    )

    assert captured["payload"]["status"] == "SUCCEEDED"
    assert captured["payload"]["total_clip_count"] is None
    assert any(expected_warning_fragment in message for message in caplog.messages)


def test_analyze_video_keeps_slow_videos_when_pose_extraction_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """pose 추출 실패 시 JSON/debug 산출물 저장 전에 중단해야 한다."""
    analysis_id = SUB_ANALYSIS_ID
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

    def fake_slow_video(input_path: Path, output_path: Path) -> SlowVideoMetadata:
        output_path.write_bytes(input_path.read_bytes())
        return SlowVideoMetadata(original_fps=30.0, slow_factor=30.0, has_audio=False)

    monkeypatch.setattr(
        service,
        "ensure_analysis_workspace",
        lambda requested_analysis_id: workspace,
    )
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


def test_convert_phase_timestamps_to_original_time_uses_explicit_slow_factor() -> None:
    """slow-video 타임스탬프는 원본 시간축으로 변환해야 한다."""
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
        slow_factor=29.97,
    )

    assert converted["toss_start"]["timestamp_ms"] == pytest.approx(33.3667000334)
    assert converted["toss_start"]["timestamp"] == ms_to_ts(
        converted["toss_start"]["timestamp_ms"],
        29.97,
    )
    assert converted["toss_end"]["timestamp_ms"] == pytest.approx(100.0)
    assert converted["toss_end"]["timestamp"] == "00:00:00:03"


def test_convert_phase_timestamps_to_original_time_uses_non_matching_slow_factor() -> None:
    phases = {
        "toss_start": {
            "timestamp": "00:00:30:00",
            "timestamp_ms": 30_000.0,
        },
    }

    converted = service._convert_phase_timestamps_to_original_time(
        phases,
        original_fps=30.0,
        slow_factor=10.0,
    )

    assert converted["toss_start"]["timestamp_ms"] == pytest.approx(3_000.0)
    assert converted["toss_start"]["timestamp"] == "00:00:03:00"


def test_analyze_video_converts_slow_phase_timestamps_before_service_align(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """서비스 정렬은 원본 영상을 사용하고 로컬 debug는 slow-video 산출물을 유지해야 한다."""
    analysis_id = SUB_ANALYSIS_ID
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
                "pose_2d_reference": {},
                "pose_2d_user": {},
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

    def fake_slow_video(input_path: Path, output_path: Path) -> SlowVideoMetadata:
        output_path.write_bytes(input_path.read_bytes())
        return SlowVideoMetadata(original_fps=30.0, slow_factor=30.0, has_audio=False)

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
    dense_pose_extract_calls: list[Path] = []
    build_result_kwargs: dict[str, object] = {}

    def fake_extract_dense_pose(aligned_path: Path) -> list[dict[str, object]]:
        dense_pose_extract_calls.append(aligned_path)
        return []

    def fake_build_analysis_result(**kwargs: object) -> FakeResult:
        build_result_kwargs.update(kwargs)
        return FakeResult()

    monkeypatch.setattr(service, "extract_dense_pose", fake_extract_dense_pose)
    monkeypatch.setattr(service, "build_analysis_result", fake_build_analysis_result)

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
        "pose_2d_reference": {},
        "pose_2d_user": {},
        "meta": {},
    }
    assert dense_pose_extract_calls == [
        workspace / "output2_aligned.mp4",
        workspace / "output_aligned.mp4",
    ]
    assert build_result_kwargs["dense_pose_reference_frames"] == []
    assert build_result_kwargs["dense_pose_user_frames"] == []
    assert build_result_kwargs["aligned_timeline_video_path"] == workspace / "output2_aligned.mp4"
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


def test_analyze_video_uses_slow_factor_when_converting_phase_timestamps(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    analysis_id = SUB_ANALYSIS_ID
    temp_dir = _make_local_dir("analyze-video-slow-factor")
    workspace = temp_dir / "analysis"
    user_video = temp_dir / "user.mp4"
    reference_video = temp_dir / "reference.mp4"
    user_video.write_bytes(b"user")
    reference_video.write_bytes(b"reference")
    workspace.mkdir(parents=True, exist_ok=True)

    align_calls: list[dict[str, object]] = []
    serialize_calls = {"count": 0}

    class FakeResult:
        def model_dump(self) -> dict[str, object]:
            return {
                "video": {},
                "similarity": {},
                "timeline": {},
                "pose_2d_reference": {},
                "pose_2d_user": {},
                "meta": {},
            }

    def fake_read_video_metadata(video_path: Path) -> VideoMetadata:
        if video_path in (reference_video, user_video):
            return VideoMetadata(fps=30.0, total_frames=120, width=1920, height=1080)
        raise AssertionError(f"Unexpected metadata request: {video_path}")

    def fake_slow_video(input_path: Path, output_path: Path) -> SlowVideoMetadata:
        output_path.write_bytes(input_path.read_bytes())
        return SlowVideoMetadata(original_fps=30.0, slow_factor=10.0, has_audio=False)

    def fake_extract_pose_from_slow_video(video_path: Path) -> list[dict[str, object]]:
        return [{"frame": 0, "timestamp_ms": 0.0, "detected": True, "landmarks": []}]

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
                "target_phases": target_phases,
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

    monkeypatch.setattr(service, "ensure_analysis_workspace", lambda analysis_id: workspace)
    monkeypatch.setattr(service, "read_video_metadata", fake_read_video_metadata)
    monkeypatch.setattr(service, "slow_video", fake_slow_video)
    monkeypatch.setattr(service, "extract_pose_from_slow_video", fake_extract_pose_from_slow_video)
    monkeypatch.setattr(
        service,
        "detect_phase_markers",
        lambda pose_frames, *, fps, handed: ({}, object()),
    )
    monkeypatch.setattr(service, "serialize_phase_markers", fake_serialize_phase_markers)
    monkeypatch.setattr(service, "save_phase_json", lambda phases, output_path: None)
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

    service._analyze_video(
        user_video,
        analysis_id=analysis_id,
        video_url=user_video.resolve().as_uri(),
        reference_video_path=reference_video,
        emit_slow_debug_artifacts=False,
    )

    assert len(align_calls) == 1
    assert align_calls[0]["name_suffix"] == ""
    assert align_calls[0]["fps"] == 30.0
    assert align_calls[0]["ref_phases"]["toss_start"]["timestamp_ms"] == pytest.approx(3_000.0)
    assert align_calls[0]["ref_phases"]["finish_end"]["timestamp_ms"] == pytest.approx(12_000.0)
    assert align_calls[0]["target_phases"]["toss_start"]["timestamp_ms"] == pytest.approx(1_500.0)
    assert align_calls[0]["target_phases"]["finish_end"]["timestamp_ms"] == pytest.approx(10_500.0)


def test_analyze_video_normalizes_user_fps_on_mismatch(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    analysis_id = SUB_ANALYSIS_ID
    temp_dir = _make_local_dir("analyze-video-fps-normalize-mismatch")
    workspace = temp_dir / "analysis"
    user_video = temp_dir / "user.mp4"
    reference_video = temp_dir / "reference.mp4"
    normalized_user_video = workspace / "input_user_normalized.mp4"
    user_slow_path = workspace / "user_slow.mp4"
    user_video.write_bytes(b"user")
    reference_video.write_bytes(b"reference")
    workspace.mkdir(parents=True, exist_ok=True)
    captured: Payload = {}

    def _phase_payload() -> dict[str, dict[str, float | str]]:
        return {
            "toss_start": {"timestamp": "00:00:00:00", "timestamp_ms": 0.0},
            "toss_end": {"timestamp": "00:00:00:10", "timestamp_ms": 333.0},
            "backswing_start": {"timestamp": "00:00:00:10", "timestamp_ms": 333.0},
            "backswing_end": {"timestamp": "00:00:00:20", "timestamp_ms": 666.0},
            "finish_start": {"timestamp": "00:00:00:20", "timestamp_ms": 666.0},
            "finish_end": {"timestamp": "00:00:00:30", "timestamp_ms": 1_000.0},
        }

    class FakeResult:
        def model_dump(self) -> dict[str, object]:
            return {
                "video": {},
                "similarity": {},
                "timeline": {},
                "pose_2d_reference": {},
                "pose_2d_user": {},
                "meta": {},
            }

    def fake_read_video_metadata(video_path: Path) -> VideoMetadata:
        if video_path == reference_video:
            return VideoMetadata(fps=30.0, total_frames=120, width=1920, height=1080)
        if video_path == user_video:
            return VideoMetadata(fps=59.94, total_frames=240, width=1920, height=1080)
        if video_path == normalized_user_video:
            return VideoMetadata(fps=30.0, total_frames=120, width=1920, height=1080)
        if video_path == user_slow_path:
            return VideoMetadata(fps=30.0, total_frames=3_600, width=1920, height=1080)
        raise AssertionError(f"Unexpected metadata request: {video_path}")

    def fake_normalize_video_fps(
        input_path: Path,
        output_path: Path,
        *,
        target_fps: float,
    ) -> VideoMetadata:
        captured["normalize_input_path"] = input_path
        captured["normalize_output_path"] = output_path
        captured["normalize_target_fps"] = target_fps
        output_path.write_bytes(b"normalized")
        return VideoMetadata(fps=30.0, total_frames=120, width=1920, height=1080)

    def fake_slow_video(input_path: Path, output_path: Path) -> SlowVideoMetadata:
        captured.setdefault("slow_inputs", []).append(input_path)
        output_path.write_bytes(b"slow")
        return SlowVideoMetadata(original_fps=30.0, slow_factor=30.0, has_audio=False)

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
        captured["align_target_video"] = target_video
        captured["align_fps"] = fps
        return SimpleNamespace(
            user_aligned_path=workspace / "output_aligned.mp4",
            reference_aligned_path=workspace / "output2_aligned.mp4",
            phase_info={"toss": {"start_ms": 0.0, "end_ms": 1_000.0}},
            phase_info_path=workspace / "aligned_timestamps.json",
        )

    def fake_run_scoring_analysis(
        reference_pose_frames: list[dict[str, object]],
        user_pose_frames: list[dict[str, object]],
        dtw_path: list[tuple[int, int]],
        *,
        phase_info: dict[str, object],
        fps: float,
    ) -> dict[str, object]:
        captured["score_fps"] = fps
        return {}

    monkeypatch.setattr(service, "ensure_analysis_workspace", lambda _: workspace)
    monkeypatch.setattr(service, "read_video_metadata", fake_read_video_metadata)
    monkeypatch.setattr(service, "normalize_video_fps", fake_normalize_video_fps)
    monkeypatch.setattr(service, "slow_video", fake_slow_video)
    monkeypatch.setattr(
        service,
        "extract_pose_from_slow_video",
        lambda _: [{"frame": 0, "timestamp_ms": 0.0, "detected": True, "landmarks": []}],
    )
    monkeypatch.setattr(service, "detect_phase_markers", lambda *args, **kwargs: ({}, object()))
    monkeypatch.setattr(
        service,
        "serialize_phase_markers",
        lambda *args, **kwargs: _phase_payload(),
    )
    monkeypatch.setattr(service, "save_phase_json", lambda *args, **kwargs: None)
    monkeypatch.setattr(service, "align_videos", fake_align_videos)
    monkeypatch.setattr(service, "build_dtw_path", lambda *args, **kwargs: [])
    monkeypatch.setattr(service, "run_scoring_analysis", fake_run_scoring_analysis)
    monkeypatch.setattr(service, "extract_dense_pose", lambda _: [])
    monkeypatch.setattr(service, "build_analysis_result", lambda **kwargs: FakeResult())

    caplog.set_level("WARNING", logger="ai.apps.serve_pose.service")
    service._analyze_video(
        user_video,
        analysis_id=analysis_id,
        video_url=user_video.resolve().as_uri(),
        reference_video_path=reference_video,
        emit_slow_debug_artifacts=False,
    )

    assert captured["normalize_input_path"] == user_video
    assert captured["normalize_output_path"] == normalized_user_video
    assert captured["normalize_target_fps"] == 30.0
    assert captured["align_target_video"] == normalized_user_video
    assert captured["align_fps"] == 30.0
    assert captured["score_fps"] == 30.0
    assert captured["slow_inputs"] == [reference_video, normalized_user_video]
    assert any(
        "Reference/user FPS mismatch resolved by normalization" in message
        for message in caplog.messages
    )


def test_analyze_video_skips_fps_normalization_when_match(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    analysis_id = SUB_ANALYSIS_ID
    temp_dir = _make_local_dir("analyze-video-fps-normalize-match")
    workspace = temp_dir / "analysis"
    user_video = temp_dir / "user.mp4"
    reference_video = temp_dir / "reference.mp4"
    user_video.write_bytes(b"user")
    reference_video.write_bytes(b"reference")
    workspace.mkdir(parents=True, exist_ok=True)
    captured: Payload = {}

    def _phase_payload() -> dict[str, dict[str, float | str]]:
        return {
            "toss_start": {"timestamp": "00:00:00:00", "timestamp_ms": 0.0},
            "toss_end": {"timestamp": "00:00:00:10", "timestamp_ms": 333.0},
            "backswing_start": {"timestamp": "00:00:00:10", "timestamp_ms": 333.0},
            "backswing_end": {"timestamp": "00:00:00:20", "timestamp_ms": 666.0},
            "finish_start": {"timestamp": "00:00:00:20", "timestamp_ms": 666.0},
            "finish_end": {"timestamp": "00:00:00:30", "timestamp_ms": 1_000.0},
        }

    class FakeResult:
        def model_dump(self) -> dict[str, object]:
            return {
                "video": {},
                "similarity": {},
                "timeline": {},
                "pose_2d_reference": {},
                "pose_2d_user": {},
                "meta": {},
            }

    def fake_read_video_metadata(video_path: Path) -> VideoMetadata:
        if video_path in (reference_video, user_video):
            return VideoMetadata(fps=30.0, total_frames=120, width=1920, height=1080)
        raise AssertionError(f"Unexpected metadata request: {video_path}")

    def fake_slow_video(input_path: Path, output_path: Path) -> SlowVideoMetadata:
        captured.setdefault("slow_inputs", []).append(input_path)
        output_path.write_bytes(b"slow")
        return SlowVideoMetadata(original_fps=30.0, slow_factor=30.0, has_audio=False)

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
        captured["align_target_video"] = target_video
        captured["align_fps"] = fps
        return SimpleNamespace(
            user_aligned_path=workspace / "output_aligned.mp4",
            reference_aligned_path=workspace / "output2_aligned.mp4",
            phase_info={"toss": {"start_ms": 0.0, "end_ms": 1_000.0}},
            phase_info_path=workspace / "aligned_timestamps.json",
        )

    monkeypatch.setattr(service, "ensure_analysis_workspace", lambda _: workspace)
    monkeypatch.setattr(service, "read_video_metadata", fake_read_video_metadata)
    monkeypatch.setattr(
        service,
        "normalize_video_fps",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("normalize_video_fps should not be called when fps matches")
        ),
    )
    monkeypatch.setattr(service, "slow_video", fake_slow_video)
    monkeypatch.setattr(
        service,
        "extract_pose_from_slow_video",
        lambda _: [{"frame": 0, "timestamp_ms": 0.0, "detected": True, "landmarks": []}],
    )
    monkeypatch.setattr(service, "detect_phase_markers", lambda *args, **kwargs: ({}, object()))
    monkeypatch.setattr(
        service,
        "serialize_phase_markers",
        lambda *args, **kwargs: _phase_payload(),
    )
    monkeypatch.setattr(service, "save_phase_json", lambda *args, **kwargs: None)
    monkeypatch.setattr(service, "align_videos", fake_align_videos)
    monkeypatch.setattr(service, "build_dtw_path", lambda *args, **kwargs: [])
    monkeypatch.setattr(service, "run_scoring_analysis", lambda *args, **kwargs: {})
    monkeypatch.setattr(service, "extract_dense_pose", lambda _: [])
    monkeypatch.setattr(
        service,
        "build_analysis_result",
        lambda **kwargs: SimpleNamespace(model_dump=lambda: {}),
    )

    service._analyze_video(
        user_video,
        analysis_id=analysis_id,
        video_url=user_video.resolve().as_uri(),
        reference_video_path=reference_video,
        emit_slow_debug_artifacts=False,
    )

    assert captured["slow_inputs"] == [reference_video, user_video]
    assert captured["align_target_video"] == user_video
    assert captured["align_fps"] == 30.0


def test_run_analysis_sends_failed_callback_when_fps_normalization_fails_and_cleans_artifacts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace = _make_workspace()
    local_input_file = workspace / "input.mp4"
    normalized_user_video = workspace / "input_user_normalized.mp4"
    reference_file = workspace / "reference.mp4"
    captured: Payload = {}

    monkeypatch.setattr(service, "ensure_analysis_workspace", lambda _: workspace)
    monkeypatch.setattr(service, "get_reference_video_path", lambda _: reference_file)

    def fake_download_input_video_from_s3(
        s3_bucket: str,
        s3_key: str,
        destination_path: Path,
    ) -> None:
        destination_path.write_bytes(b"video")

    def fake_read_video_metadata(video_path: Path) -> VideoMetadata:
        if video_path == reference_file:
            return VideoMetadata(fps=30.0, total_frames=120, width=1920, height=1080)
        if video_path == local_input_file:
            return VideoMetadata(fps=59.94, total_frames=240, width=1920, height=1080)
        raise AssertionError(f"Unexpected metadata request: {video_path}")

    def fake_normalize_video_fps(
        input_path: Path,
        output_path: Path,
        *,
        target_fps: float,
    ) -> VideoMetadata:
        output_path.write_bytes(b"normalized")
        raise RuntimeError("normalize exploded")

    async def fake_send_callback_async(
        callback_url: str,
        payload: Payload,
        **kwargs: object,
    ) -> bool:
        captured["callback_url"] = callback_url
        captured["payload"] = payload
        captured["callback_kwargs"] = kwargs
        return True

    monkeypatch.setattr(service, "_download_input_video_from_s3", fake_download_input_video_from_s3)
    monkeypatch.setattr(service, "read_video_metadata", fake_read_video_metadata)
    monkeypatch.setattr(service, "normalize_video_fps", fake_normalize_video_fps)
    monkeypatch.setattr(service, "send_callback_async", fake_send_callback_async)

    asyncio.run(
        service.run_analysis(
            sub_analysis_id=SUB_ANALYSIS_ID,
            total_analysis_id=TOTAL_ANALYSIS_ID,
            s3_bucket=S3_BUCKET,
            s3_key=S3_KEY,
            wannabe_id=WANNABE_ID,
            wannabe_name=WANNABE_NAME,
            wannabe_handedness=WannabeHandedness.RIGHT,
        )
    )

    assert captured["callback_url"] == _complete_callback_url()
    assert captured["callback_kwargs"]["api_key_header_name"] == "X-AI-Key"
    assert captured["callback_kwargs"]["retry_on_client_errors"] is False
    assert captured["payload"]["status"] == "FAILED"
    assert "normalize exploded" in str(captured["payload"]["error_message"])
    assert local_input_file.exists() is False
    assert normalized_user_video.exists() is False
