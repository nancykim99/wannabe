from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AnalysisRequest(BaseModel):
    """Spring Boot에서 들어오는 분석 요청."""

    model_config = ConfigDict(populate_by_name=True)

    analysis_id: UUID = Field(..., alias="analysisId")
    video_url: str = Field(..., alias="videoUrl", description="Presigned video download URL")
    wannabe_id: UUID = Field(..., alias="wannabeId")
    callback_url: str = Field(..., alias="callbackUrl", description="Spring callback URL")


class AnalysisAccepted(BaseModel):
    """즉시 반환하는 202 응답."""

    model_config = ConfigDict(populate_by_name=True)

    analysis_id: UUID = Field(..., alias="analysisId")
    status: str = "accepted"


class VideoSection(BaseModel):
    """callback payload에 포함되는 원본 영상 메타데이터."""

    user_serve_video_s3_uri: str


class JointErrorsByPhase(BaseModel):
    """서브 phase별 관절 오차 분해 결과."""

    toss: dict[str, float] = Field(default_factory=dict)
    backswing: dict[str, float] = Field(default_factory=dict)
    finish: dict[str, float] = Field(default_factory=dict)


class SimilaritySection(BaseModel):
    """PDH 리포트에서 파생한 유사도 요약 정보."""

    total_score: float
    worst_phase: str
    worst_joint: str
    feedback_message: str
    joint_errors_by_phase: JointErrorsByPhase


class TimelinePhase(BaseModel):
    """단일 서브 phase의 타임라인 구간."""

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
    pose_2d: Pose2DSection
    meta: MetaSection


class AnalysisCallbackPayload(BaseModel):
    """callback으로 Spring Boot에 전달하는 결과 payload."""

    status: Literal["SUCCEEDED", "FAILED"]
    progress_pct: int | None = Field(default=None, ge=0, le=100)
    result_json: dict[str, Any] | None = None
    error_message: str | None = None

    @classmethod
    def success(
        cls,
        result_json: dict[str, Any],
        *,
        progress_pct: int = 100,
    ) -> AnalysisCallbackPayload:
        """성공 결과 payload를 생성한다."""
        return cls(
            status="SUCCEEDED",
            progress_pct=progress_pct,
            result_json=result_json,
        )

    @classmethod
    def failure(cls, error_message: str) -> AnalysisCallbackPayload:
        """실패 결과 payload를 생성한다."""
        return cls(status="FAILED", error_message=error_message)


ServePoseRequest = AnalysisRequest
ServePoseAccepted = AnalysisAccepted
ServePoseResult = AnalysisCallbackPayload
