"""Pydantic models for serve-pose API contracts."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ServePoseRequest(BaseModel):
    """Incoming request from Spring Boot."""

    video_path: str = Field(..., description="Path to the input serve video file")
    callback_url: str = Field(..., description="URL to POST results upon completion")
    fps: float = Field(default=30.0, description="Target FPS for analysis")


class ServePoseAccepted(BaseModel):
    """Immediate 202 response."""

    task_id: str
    status: str = "accepted"
    message: str = "Task has been queued for processing"


class ServePoseResult(BaseModel):
    """Result payload sent to Spring Boot via callback."""

    task_id: str
    status: str  # "completed" | "failed"
    output_path: str | None = None
    error: str | None = None
