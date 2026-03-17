"""PDH 프로토타입을 서비스 런타임용으로 옮긴 pose 유사도 점수화 로직."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from ai.core.logging import get_logger

logger = get_logger(__name__)

TARGET_KEYS = ["RightElbow", "RightKnee", "LeftKnee", "RightShoulder"]


@dataclass(slots=True)
class Landmark:
    """점수 계산에 사용하는 최소 MediaPipe landmark 래퍼."""

    x: float
    y: float
    z: float
    visibility: float = 1.0

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> Landmark:
        return cls(
            x=float(payload["x"]),
            y=float(payload["y"]),
            z=float(payload["z"]),
            visibility=float(payload.get("visibility", 1.0)),
        )


def calculate_angle(p1: Landmark, p2: Landmark, p3: Landmark) -> float:
    """`p2`를 중심으로 하는 3차원 각도를 계산한다."""
    v_p1 = np.array([p1.x, p1.y, p1.z])
    v_p2 = np.array([p2.x, p2.y, p2.z])
    v_p3 = np.array([p3.x, p3.y, p3.z])

    v1 = v_p1 - v_p2
    v2 = v_p3 - v_p2
    cosine_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
    cosine_angle = np.clip(cosine_angle, -1.0, 1.0)
    return float(np.degrees(np.arccos(cosine_angle)))


def extract_key_angles(landmarks: list[Landmark]) -> dict[str, float]:
    """PDH 점수화에 사용하는 4개 핵심 관절 각도를 추출한다."""
    if not landmarks or len(landmarks) < 29:
        return {}

    return {
        "RightElbow": calculate_angle(landmarks[12], landmarks[14], landmarks[16]),
        "RightKnee": calculate_angle(landmarks[24], landmarks[26], landmarks[28]),
        "LeftKnee": calculate_angle(landmarks[23], landmarks[25], landmarks[27]),
        "RightShoulder": calculate_angle(landmarks[24], landmarks[12], landmarks[14]),
    }


def extract_angle_feature_vector(landmark_payloads: list[dict[str, Any]]) -> list[float] | None:
    """원시 landmark dict 목록으로부터 DTW용 feature vector를 만든다."""
    if len(landmark_payloads) < 29:
        return None
    landmarks = [Landmark.from_dict(point) for point in landmark_payloads]
    angles = extract_key_angles(landmarks)
    if any(key not in angles for key in TARGET_KEYS):
        return None
    return [angles[key] for key in TARGET_KEYS]


def run_scoring_analysis(
    ref_pose_frames: list[dict[str, Any]],
    user_pose_frames: list[dict[str, Any]],
    path: list[tuple[int, int]],
    *,
    phase_info: dict[str, Any] | None = None,
    fps: float = 30.0,
) -> dict[str, Any]:
    """원시 pose 프레임을 입력으로 PDH 스타일 점수화 파이프라인을 실행한다."""
    ref_poses = [frame["landmarks"] for frame in ref_pose_frames]
    user_poses = [frame["landmarks"] for frame in user_pose_frames]

    logger.info(
        "점수화 분석 시작: ref_frames=%d user_frames=%d path=%d fps=%.3f",
        len(ref_poses),
        len(user_poses),
        len(path),
        fps,
    )

    ref_landmarks = [[Landmark.from_dict(point) for point in frame] for frame in ref_poses]
    user_landmarks = [[Landmark.from_dict(point) for point in frame] for frame in user_poses]
    report = analyze_serve_phases(
        path,
        ref_landmarks,
        user_landmarks,
        phase_info=phase_info,
        fps=fps,
    )
    logger.info("점수화 분석 완료: sections=%s", sorted(report.keys()))
    return report


def calculate_similarity_for_path(
    path_subset: list[tuple[int, int]],
    ref_poses: list[list[Landmark]],
    user_poses: list[list[Landmark]],
) -> tuple[dict[str, float], dict[str, float]]:
    """DTW 경로 일부에 대한 관절별 유사도와 MAE를 계산한다."""
    error_sums: dict[str, float] = dict.fromkeys(TARGET_KEYS, 0.0)
    counts: dict[str, int] = dict.fromkeys(TARGET_KEYS, 0)

    for ref_index, user_index in path_subset:
        ref_angles = extract_key_angles(ref_poses[ref_index])
        user_angles = extract_key_angles(user_poses[user_index])
        for key in TARGET_KEYS:
            if key in ref_angles and key in user_angles:
                error = abs(ref_angles[key] - user_angles[key])
                error_sums[key] += error
                counts[key] += 1

    mae: dict[str, float] = {}
    similarity_scores: dict[str, float] = {}
    overall_score = 0.0
    valid_keys = 0
    for key in TARGET_KEYS:
        if counts[key] > 0:
            average_error = error_sums[key] / counts[key]
            mae[key] = average_error
            score = max(0.0, 100.0 - (average_error / 40.0) * 100.0)
            similarity_scores[key] = score
            overall_score += score
            valid_keys += 1

    similarity_scores["overall"] = overall_score / valid_keys if valid_keys > 0 else 0.0
    return similarity_scores, mae


def analyze_serve_phases(
    path: list[tuple[int, int]],
    ref_poses: list[list[Landmark]],
    user_poses: list[list[Landmark]],
    phase_info: dict[str, Any] | None = None,
    fps: float = 30.0,
) -> dict[str, Any]:
    """서브 동작을 phase 단위로 나누고 각 phase별 점수를 계산한다."""
    total_len = len(path)
    if total_len == 0:
        return {}

    if phase_info:
        phases: dict[str, list[tuple[int, int]]] = {}
        for phase_name, phase_data in phase_info.items():
            start_frame = min(
                int(float(phase_data.get("start_ms", 0)) / 1000.0 * fps),
                total_len - 1,
            )
            end_frame = min(int(float(phase_data.get("end_ms", 0)) / 1000.0 * fps), total_len - 1)
            report_key = _phase_report_key(phase_name)
            phases[report_key] = [
                point for index, point in enumerate(path) if start_frame <= index <= end_frame
            ]
    else:
        split_1 = int(total_len * 0.40)
        split_2 = int(total_len * 0.75)
        phases = {
            "Phase 1 (Toss)": path[:split_1],
            "Phase 2 (Contact)": path[split_1:split_2],
            "Phase 3 (Follow)": path[split_2:],
        }

    report: dict[str, Any] = {}
    overall_similarity, overall_mae = calculate_similarity_for_path(path, ref_poses, user_poses)
    report["Overall"] = {"similarity": overall_similarity, "mae": overall_mae}

    for phase_name, phase_path in phases.items():
        if phase_path:
            similarity, mae = calculate_similarity_for_path(phase_path, ref_poses, user_poses)
            report[phase_name] = {"similarity": similarity, "mae": mae}
        else:
            report[phase_name] = {"similarity": {"overall": 0.0}, "mae": {}}

    return report


def _phase_report_key(phase_name: str) -> str:
    if phase_name == "toss":
        return "Phase 1 (Toss)"
    if phase_name == "backswing":
        return "Phase 2 (Contact)"
    if phase_name == "finish":
        return "Phase 3 (Follow)"
    return phase_name
