from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def run_analysis(
    ref_poses: list[list[dict[str, Any]]],
    user_poses: list[list[dict[str, Any]]],
    path: list[tuple[int, int]],
    phase_info: dict[str, Any] | None = None,
    fps: float = 30.0,
) -> dict[str, Any]:
    """이미 추출된 포즈 데이터 + DTW path를 받아 분석 report를 반환합니다.

    Args:
        ref_poses: 레퍼런스 프레임별 랜드마크 리스트.
            각 프레임은 33개 dict: [{"id":0,"x":..,"y":..,"z":..,"visibility":..}, ...]
        user_poses: 사용자 프레임별 랜드마크 리스트. (형식 동일)
        path: DTW alignment path. [(ref_idx, user_idx), ...]
        phase_info: 페이즈 구간 정보 (aligned_timestamps.json 형식).
            {"toss": {"start_ms": 0, "end_ms": 868}, ...}
            None이면 비율 기반 분할 (40%/75%).
        fps: 분석 대상 영상의 FPS.

    Returns:
        {
            "Overall":          {"similarity": {관절별 + "overall"}, "mae": {관절별}},
            "Phase 1 (Toss)":   {"similarity": {...}, "mae": {...}},
            "Phase 2 (Contact)":{"similarity": {...}, "mae": {...}},
            "Phase 3 (Follow)": {"similarity": {...}, "mae": {...}},
        }
    """
    from temp_pdh.math_utils import Landmark, analyze_serve_phases

    logger.info(
        "run_analysis: ref_frames=%d, user_frames=%d, path=%d, phase_info=%s, fps=%.1f",
        len(ref_poses),
        len(user_poses),
        len(path),
        "provided" if phase_info else "None",
        fps,
    )

    # dict → Landmark 변환
    ref_landmarks = [[Landmark.from_dict(d) for d in frame] for frame in ref_poses]
    user_landmarks = [[Landmark.from_dict(d) for d in frame] for frame in user_poses]

    # 분석 실행
    report = analyze_serve_phases(
        path,
        ref_landmarks,
        user_landmarks,
        phase_info=phase_info,
        fps=fps,
    )

    overall = report.get("Overall", {}).get("similarity", {}).get("overall")
    logger.info(
        "run_analysis complete: keys=%s, overall_similarity=%s",
        sorted(report.keys()),
        f"{overall:.2f}" if isinstance(overall, (int, float)) else "n/a",
    )
    return report
