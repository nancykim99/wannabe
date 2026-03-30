from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from ai.apps.serve_pose.schemas import (
    ClipUploadForm,
    DetectedServeClip,
    TotalAnalysisStartRequest,
)


class ClipProvider(ABC):
    """검출된 클립 정보를 업로드 폼으로 변환하는 인터페이스."""

    @abstractmethod
    def build_clip_forms(
        self,
        payload: TotalAnalysisStartRequest,
        *,
        detected_clips: list[DetectedServeClip] | None = None,
        total_video_path: Path | None = None,
    ) -> list[ClipUploadForm]:
        """검출 결과를 multipart 시작 요청용 clip 폼 목록으로 변환한다.

        목적:
            total 분석 요청 문맥과 검출된 clip 메타데이터를 기반으로
            업로드 오케스트레이션에서 사용할 ClipUploadForm 목록을 생성한다.

        Args:
            payload: total 분석 시작 요청 데이터.
            detected_clips: 외부 검출 단계에서 전달된 clip 메타데이터 목록.
            total_video_path: 로컬 total 영상 경로. 구현체가 필요 시 사용한다.

        Returns:
            list[ClipUploadForm]: 업로드 대상 clip 폼 목록.

        Raises:
            NotImplementedError: 하위 구현체가 메서드를 구현하지 않으면 발생한다.
        """


class PlaceholderClipProvider(ClipProvider):
    """실제 검출 연동 전까지 단순 매핑만 담당하는 임시 구현체."""

    def build_clip_forms(
        self,
        payload: TotalAnalysisStartRequest,
        *,
        detected_clips: list[DetectedServeClip] | None = None,
        total_video_path: Path | None = None,
    ) -> list[ClipUploadForm]:
        """전달받은 검출 clip 목록을 그대로 업로드 폼 목록으로 변환한다.

        목적:
            실제 검출 파이프라인 연동 전 단계에서 외부 주입된 clip 메타데이터를
            upload client가 소비 가능한 ClipUploadForm 구조로 맞춘다.

        Args:
            payload: total 분석 시작 요청 데이터.
            detected_clips: 검출 결과 clip 메타데이터 목록.
            total_video_path: 로컬 total 영상 경로(placeholder 구현에서는 사용하지 않음).

        Returns:
            list[ClipUploadForm]: 입력 clip 목록 순서를 유지한 업로드 폼 목록.

        Raises:
            없음.
        """
        del payload
        del total_video_path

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
