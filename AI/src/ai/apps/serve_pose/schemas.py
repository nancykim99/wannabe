from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class WannabeHandedness(StrEnum):
    RIGHT = "RIGHT"
    LEFT = "LEFT"


class SubAnalysisStartRequest(BaseModel):
    """클립 분석 시작 요청."""

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "sub_analysis_id": "aabb1234-e29b-41d4-a716-446655440000",
                "total_analysis_id": "8f2a1b3c-e29b-41d4-a716-446655440000",
                "s3_bucket": "sub",
                "s3_key": "sub/{totalAnalysisId}/{subAnalysisId}/clip_best1.mp4",
                "wannabe_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "wannabe_name": "Carlos Alcaraz",
                "wannabe_handedness": "RIGHT",
            }
        },
    )

    sub_analysis_id: UUID
    total_analysis_id: UUID
    s3_bucket: str
    s3_key: str
    wannabe_id: UUID
    wannabe_name: str
    wannabe_handedness: WannabeHandedness


class SubAnalysisStartAccepted(BaseModel):
    """즉시 반환하는 202 응답."""

    model_config = ConfigDict(populate_by_name=True)

    sub_analysis_id: UUID
    status: str = "accepted"


class TotalAnalysisStartRequest(BaseModel):
    """Total 분석 시작 요청."""

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "total_analysis_id": "8f2a1b3c-e29b-41d4-a716-446655440000",
                "s3_bucket": "total",
                "s3_key": "total/user-1/8f2a1b3c/serve.mp4",
                "player_info": {
                    "playerId": "1",
                    "playerLabel": "Player 1",
                    "bbox": {
                        "x": 640,
                        "y": 160,
                        "width": 280,
                        "height": 700,
                    },
                    "frameTimeMs": 3200,
                },
                "wannabe_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "wannabe_name": "Carlos Alcaraz",
                "wannabe_handedness": "RIGHT",
            }
        },
    )

    total_analysis_id: UUID
    s3_bucket: str
    s3_key: str
    # 신형(권장): playerId/playerLabel/bbox/frameTimeMs
    # bbox.x/y: 원본 프레임 기준 좌상단(left-top) 픽셀 좌표
    # bbox.width/height: 원본 프레임 기준 픽셀 크기
    # 구형(호환): serve_start_time/player_index/keypoints 등
    player_info: dict[str, Any]
    wannabe_id: UUID
    wannabe_name: str
    wannabe_handedness: WannabeHandedness


class TotalAnalysisStartAccepted(BaseModel):
    """즉시 반환되는 total-start 202 응답."""

    model_config = ConfigDict(populate_by_name=True)

    total_analysis_id: UUID
    status: str = "accepted"


class BestWorst(StrEnum):
    BEST1 = "BEST1"
    BEST2 = "BEST2"
    BEST3 = "BEST3"
    WORST1 = "WORST1"
    WORST2 = "WORST2"
    WORST3 = "WORST3"


class ClipUploadForm(BaseModel):
    """BE multipart 업로드 시작 호출에 필요한 clip 메타데이터."""

    file_name: str
    part_count: int = Field(ge=1)
    local_clip_path: str | None = None


class DetectedServeClip(BaseModel):
    """검출 결과로 전달되는 clip 메타데이터."""

    file_name: str
    local_clip_path: str | None = None


class TotalAnalysisCompletePayload(BaseModel):
    """total 분석 완료 통보 payload."""

    status: Literal["SUCCEEDED", "FAILED"]
    progress_pct: int = Field(default=100, ge=0, le=100)
    error_message: str | None = None

    @classmethod
    def success(cls) -> TotalAnalysisCompletePayload:
        """성공 상태 payload를 생성한다."""
        return cls(
            status="SUCCEEDED",
            progress_pct=100,
            error_message=None,
        )

    @classmethod
    def failure(cls, error_message: str) -> TotalAnalysisCompletePayload:
        """실패 상태 payload를 생성한다."""
        return cls(
            status="FAILED",
            progress_pct=100,
            error_message=error_message,
        )


class ClipUploadManifestEntry(BaseModel):
    """클립 업로드 manifest 항목."""

    analysis_id: UUID | None = None
    s3_key: str | None = None
    upload_id: str | None = None
    part_count: int = Field(ge=1)
    file_name: str
    status: str
    error: str | None = None


class VideoSection(BaseModel):
    """callback payload에 포함되는 원본 영상 메타데이터."""

    # TODO: callback spec 구현이 확정되면 s3://bucket/key 형식을 강제한다.
    user_serve_video_s3_uri: str


class JointErrorsByPhase(BaseModel):
    """서브 phase별 관절 오차 분해 결과."""

    toss: dict[str, float] = Field(default_factory=dict)
    backswing: dict[str, float] = Field(default_factory=dict)
    finish: dict[str, float] = Field(default_factory=dict)


class SimilaritySection(BaseModel):
    """callback을 위한 유사도 요약 정보."""

    total_score: float
    worst_phase: str
    worst_joint: str
    feedback_message: str
    joint_errors_by_phase: JointErrorsByPhase


class TimelinePhase(BaseModel):
    """단일 서브 phase의 Frame/ms 구간."""

    name: str
    start_frame: int
    end_frame: int
    start_ms: float
    end_ms: float


class TimelineSection(BaseModel):
    """정렬된 사용자 영상 기준 타임라인 정보."""

    fps: float
    total_frames: int
    total_duration_ms: float
    start_frame: int
    end_frame: int
    phases: list[TimelinePhase]
    frame_times_ms: list[float]


class PoseCoordinateSystem(BaseModel):
    """MediaPipe pose landmark 좌표계 설명."""

    x: str
    y: str
    z: str


class PoseLandmark(BaseModel):
    """단일 MediaPipe landmark 좌표."""

    x: float
    y: float
    z: float


class PoseFrame(BaseModel):
    """정렬된 사용자 영상의 단일 프레임 pose 정보."""

    frame_index: int
    time_sec: float
    time_ms: float
    phase: str
    landmarks: list[PoseLandmark] = Field(default_factory=list)


class Pose2DSection(BaseModel):
    """정렬된 사용자 영상에서 추출한 2D pose landmark 정보."""

    type: str
    landmark_count: int
    coordinate_system: PoseCoordinateSystem
    frames: list[PoseFrame]


class MetaSection(BaseModel):
    """callback 스키마 자체에 대한 메타데이터."""

    schema_version: str
    generated_at: str


class ServePoseAnalysisResult(BaseModel):
    """최종 serve-pose callback JSON payload."""

    video: VideoSection
    similarity: SimilaritySection
    timeline: TimelineSection
    pose_2d_reference: Pose2DSection
    pose_2d_user: Pose2DSection
    meta: MetaSection


class SubAnalysisCompletePayload(BaseModel):
    """서브 분석 완료 콜백 payload."""

    model_config = ConfigDict(populate_by_name=True)

    status: Literal["SUCCEEDED", "FAILED"]
    result_json: dict[str, Any] | None = None
    error_message: str | None = None
    total_clip_count: int | None = Field(default=None, alias="total_clip_count", ge=0)

    @classmethod
    def success(
        cls,
        result_json: dict[str, Any],
        *,
        total_clip_count: int | None = None,
    ) -> SubAnalysisCompletePayload:
        """성공 결과 payload를 생성한다."""
        return cls(
            status="SUCCEEDED",
            result_json=result_json,
            error_message=None,
            total_clip_count=total_clip_count,
        )

    @classmethod
    def failure(
        cls,
        error_message: str,
        *,
        total_clip_count: int | None = None,
    ) -> SubAnalysisCompletePayload:
        """실패 결과 payload를 생성한다."""
        return cls(
            status="FAILED",
            result_json=None,
            error_message=error_message,
            total_clip_count=total_clip_count,
        )
