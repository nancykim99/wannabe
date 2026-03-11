from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AnalysisRequest(BaseModel):
    """Incoming request from Spring Boot."""

    model_config = ConfigDict(populate_by_name=True)

    analysis_id: UUID = Field(..., alias="analysisId")
    video_url: str = Field(..., alias="videoUrl", description="Presigned video download URL")
    wannabe_id: UUID | None = Field(default=None, alias="wannabeId")
    callback_url: str = Field(..., alias="callbackUrl", description="Spring callback URL")


class AnalysisAccepted(BaseModel):
    """Immediate 202 response."""

    model_config = ConfigDict(populate_by_name=True)

    analysis_id: UUID = Field(..., alias="analysisId")
    status: str = "accepted"


class AnalysisCallbackPayload(BaseModel):
    """Result payload sent to Spring Boot via callback."""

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
        """Build a success payload."""
        return cls(
            status="SUCCEEDED",
            progress_pct=progress_pct,
            result_json=result_json,
        )

    @classmethod
    def failure(cls, error_message: str) -> AnalysisCallbackPayload:
        """Build a failure payload."""
        return cls(status="FAILED", error_message=error_message)


ServePoseRequest = AnalysisRequest
ServePoseAccepted = AnalysisAccepted
ServePoseResult = AnalysisCallbackPayload
