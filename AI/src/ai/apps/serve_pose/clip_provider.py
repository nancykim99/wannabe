from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from ai.apps.serve_pose.schemas import BestWorst, ClipUploadForm, TotalAnalysisStartRequest

_DEFAULT_BEST_WORST_ORDER: tuple[BestWorst, ...] = (
    BestWorst.BEST1,
    BestWorst.BEST2,
    BestWorst.BEST3,
    BestWorst.WORST1,
    BestWorst.WORST2,
    BestWorst.WORST3,
)


class ClipProvider(ABC):
    """Interface for generating upload forms for sub clips."""

    @abstractmethod
    def build_clip_forms(
        self,
        payload: TotalAnalysisStartRequest,
        *,
        total_video_path: Path | None = None,
    ) -> list[ClipUploadForm]:
        """total 영상 기반 clip 업로드 폼 목록을 생성한다.

        목적:
            total 분석 요청을 입력으로 받아 sub clip 업로드에 필요한 폼 목록을 구성한다.

        Args:
            payload: total 분석 시작 요청 데이터.
            total_video_path: 로컬 total 영상 경로. 구현체가 필요 시 사용한다.

        Returns:
            list[ClipUploadForm]: 업로드 대상 clip 폼 목록.

        Raises:
            NotImplementedError: 하위 구현체가 메서드를 구현하지 않으면 발생한다.
        """


class PlaceholderClipProvider(ClipProvider):
    """Temporary clip provider that exposes fixed forms only."""

    def build_clip_forms(
        self,
        payload: TotalAnalysisStartRequest,
        *,
        total_video_path: Path | None = None,
    ) -> list[ClipUploadForm]:
        """고정된 placeholder clip 업로드 폼 목록을 반환한다.

        목적:
            실제 clip 추출 서비스 연동 전 테스트 가능한 기본 업로드 폼을 제공한다.

        Args:
            payload: total 분석 시작 요청 데이터.
            total_video_path: 로컬 total 영상 경로(placeholder 구현에서는 사용하지 않음).

        Returns:
            list[ClipUploadForm]: BEST/WORST 고정 순서의 clip 업로드 폼 목록.

        Raises:
            없음.
        """
        del payload
        del total_video_path

        # TODO: Replace this placeholder with the real clip generation service.
        return [
            ClipUploadForm(
                file_name=f"clip_{best_worst.value.lower()}.mp4",
                best_worst=best_worst,
                part_count=1,
                local_clip_path=None,
            )
            for best_worst in _DEFAULT_BEST_WORST_ORDER
        ]
