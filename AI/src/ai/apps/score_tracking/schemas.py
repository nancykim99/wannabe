"""Pydantic models for score-tracking API contracts."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ScoreTrackingRequest(BaseModel):
    """Incoming request from Spring Boot."""

    video_path: str = Field(..., description="Path to the match video file")
    callback_url: str = Field(..., description="URL to POST results upon completion")
    fps: float = Field(default=30.0, description="Target FPS for analysis")


class ScoreTrackingAccepted(BaseModel):
    """Immediate 202 response."""

    task_id: str
    status: str = "accepted"
    message: str = "Task has been queued for processing"


class ScoreTrackingResult(BaseModel):
    """Result payload sent to Spring Boot via callback."""

    task_id: str
    status: str  # "completed" | "failed"
    output_path: str | None = None
    error: str | None = None
