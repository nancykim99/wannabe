"""서브 자세 분석을 위한 수학 유틸리티"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(slots=True)
class Landmark:
    """MediaPipe Landmark 호환 경량 wrapper.

    ``.x``, ``.y``, ``.z`` 속성 접근을 지원하여 원본 math_utils 로직을
    수정 없이 사용할 수 있도록 합니다.
    """

    x: float
    y: float
    z: float
    visibility: float = 1.0

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Landmark:
        """dict(id, x, y, z, visibility) → Landmark 변환.

        upstream에서 전달되는 포즈 데이터 형식:
        {"id": 0, "x": 0.5, "y": 0.3, "z": -0.1, "visibility": 0.99}
        """
        return cls(
            x=float(d["x"]),
            y=float(d["y"]),
            z=float(d["z"]),
            visibility=float(d.get("visibility", 1.0)),
        )


def calculate_angle(p1: Landmark, p2: Landmark, p3: Landmark) -> float:
    """세 개의 3D 좌표점을 이용하여 p2를 꼭짓점으로 하는 사이 각도를 계산합니다.

    반환값은 0도에서 180도 사이의 각도입니다.
    """
    v_p1 = np.array([p1.x, p1.y, p1.z])
    v_p2 = np.array([p2.x, p2.y, p2.z])
    v_p3 = np.array([p3.x, p3.y, p3.z])

    v1 = v_p1 - v_p2
    v2 = v_p3 - v_p2

    cosine_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
    cosine_angle = np.clip(cosine_angle, -1.0, 1.0)

    angle = np.arccos(cosine_angle)
    return float(np.degrees(angle))


def extract_key_angles(landmarks: list[Landmark]) -> dict[str, float]:
    """랜드마크 리스트에서 테니스 서브 관련 주요 관절 각도를 추출합니다.

    MediaPipe Pose 인덱스::

        12: right shoulder, 14: right elbow, 16: right wrist
        23: left hip, 24: right hip
        25: left knee, 26: right knee
        27: left ankle, 28: right ankle
    """
    # landmarks 길이 검사
    if not landmarks or len(landmarks) < 29:
        return {}

    angles: dict[str, float] = {}

    # TODO: 왼쪽 팔, 어깨 각도 추가
    # 1. 오른쪽 팔꿈치 각도 (어깨 - 팔꿈치 - 손목)
    angles["RightElbow"] = calculate_angle(landmarks[12], landmarks[14], landmarks[16])

    # 2. 오른쪽 무릎 각도 (오른쪽 골반 - 오른쪽 무릎 - 오른쪽 발목)
    angles["RightKnee"] = calculate_angle(landmarks[24], landmarks[26], landmarks[28])

    # 3. 왼쪽 무릎 각도 (왼쪽 골반 - 왼쪽 무릎 - 왼쪽 발목)
    angles["LeftKnee"] = calculate_angle(landmarks[23], landmarks[25], landmarks[27])

    # 4. 오른쪽 어깨 회전 각도 (골반 - 어깨 - 팔꿈치)
    angles["RightShoulder"] = calculate_angle(landmarks[24], landmarks[12], landmarks[14])

    return angles


def calculate_similarity_for_path(
    path_subset: list[tuple[int, int]],
    ref_poses: list[list[Landmark]],
    user_poses: list[list[Landmark]],
) -> tuple[dict[str, float], dict[str, float]]:
    """주어진 DTW 경로 부분집합에 대해 MAE와 유사도 점수(0~100)를 계산합니다."""
    # TODO: 왼쪽 팔, 어깨 각도 추가
    target_keys = ["RightElbow", "RightKnee", "LeftKnee", "RightShoulder"]
    error_sums: dict[str, float] = dict.fromkeys(target_keys, 0.0)
    counts: dict[str, int] = dict.fromkeys(target_keys, 0)

    for i, j in path_subset:
        # [CHANGED] ref_frames[i][1] → ref_poses[i]
        ref_angles = extract_key_angles(ref_poses[i])
        user_angles = extract_key_angles(user_poses[j])

        for key in target_keys:
            if key in ref_angles and key in user_angles:
                error = abs(ref_angles[key] - user_angles[key])
                error_sums[key] += error
                counts[key] += 1

    mae: dict[str, float] = {}
    similarity_scores: dict[str, float] = {}
    overall_score = 0.0
    valid_keys = 0

    for key in target_keys:
        if counts[key] > 0:
            avg_err = error_sums[key] / counts[key]
            mae[key] = avg_err
            # 스케일링: 오차 0도=100점, 오차 40도=0점으로 선형 스케일 (하한 0)
            score = max(0.0, 100.0 - (avg_err / 40.0) * 100.0)
            similarity_scores[key] = score
            overall_score += score
            valid_keys += 1

    if valid_keys > 0:
        similarity_scores["overall"] = overall_score / valid_keys
    else:
        similarity_scores["overall"] = 0.0

    return similarity_scores, mae


def analyze_serve_phases(
    path: list[tuple[int, int]],
    ref_poses: list[list[Landmark]],
    user_poses: list[list[Landmark]],
    phase_info: dict[str, Any] | None = None,
    fps: float = 30.0,
) -> dict[str, Any]:
    """서브 동작을 3개 페이즈로 나누어 구간별 유사도를 반환합니다.

    phase_info가 있으면 ms 기반 구간 분할, 없으면 비율 기반:
        - Phase 1 (Toss): 0 ~ 40%
        - Phase 2 (Contact): 40% ~ 75%
        - Phase 3 (Follow): 75% ~ 100%
    """
    total_len = len(path)
    if total_len == 0:
        return {}

    phases: dict[str, list[tuple[int, int]]] = {}
    if phase_info:
        for p_name, p_data in phase_info.items():
            start_f = min(int(p_data.get("start_ms", 0) / 1000.0 * fps), total_len - 1)
            end_f = min(int(p_data.get("end_ms", 0) / 1000.0 * fps), total_len - 1)

            report_key = p_name
            if p_name == "toss":
                report_key = "Phase 1 (Toss)"
            elif p_name == "backswing":
                report_key = "Phase 2 (Contact)"
            elif p_name == "finish":
                report_key = "Phase 3 (Follow)"

            p_subset = [pt for idx, pt in enumerate(path) if start_f <= idx <= end_f]
            phases[report_key] = p_subset
    else:
        idx1 = int(total_len * 0.40)
        idx2 = int(total_len * 0.75)

        phases = {
            "Phase 1 (Toss)": path[:idx1],
            "Phase 2 (Contact)": path[idx1:idx2],
            "Phase 3 (Follow)": path[idx2:],
        }

    report: dict[str, Any] = {}

    # 전체 유사도
    overall_sim, overall_mae = calculate_similarity_for_path(path, ref_poses, user_poses)
    report["Overall"] = {"similarity": overall_sim, "mae": overall_mae}

    # 각 구간별 유사도
    for phase_name, p_subset in phases.items():
        if len(p_subset) > 0:
            sim, mae = calculate_similarity_for_path(p_subset, ref_poses, user_poses)
            report[phase_name] = {"similarity": sim, "mae": mae}
        else:
            report[phase_name] = {"similarity": {"overall": 0.0}, "mae": {}}

    return report
