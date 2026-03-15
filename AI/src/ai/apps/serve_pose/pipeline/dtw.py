from __future__ import annotations

from bisect import bisect_left
from typing import Any

import numpy as np

from ai.apps.serve_pose.pipeline.score import extract_angle_feature_vector
from ai.core.logging import get_logger

logger = get_logger(__name__)


def build_dtw_path(
    ref_pose_frames: list[dict[str, Any]],
    user_pose_frames: list[dict[str, Any]],
) -> list[tuple[int, int]]:
    """서브 pose 프레임 시퀀스로부터 전체 길이 DTW 정렬 경로를 만든다."""
    ref_features = _fill_missing_features(_extract_features(ref_pose_frames), label="reference")
    user_features = _fill_missing_features(_extract_features(user_pose_frames), label="user")

    ref_len = len(ref_features)
    user_len = len(user_features)
    if ref_len == 0 or user_len == 0:
        raise RuntimeError("Unable to compute DTW path for empty feature sequences")

    costs = np.full((ref_len + 1, user_len + 1), np.inf, dtype=float)
    moves = np.zeros((ref_len + 1, user_len + 1), dtype=np.int8)
    costs[0, 0] = 0.0

    for ref_index in range(1, ref_len + 1):
        for user_index in range(1, user_len + 1):
            local_cost = float(
                np.linalg.norm(ref_features[ref_index - 1] - user_features[user_index - 1])
            )
            candidates = (
                costs[ref_index - 1, user_index - 1],
                costs[ref_index - 1, user_index],
                costs[ref_index, user_index - 1],
            )
            best_move = int(np.argmin(candidates))
            costs[ref_index, user_index] = local_cost + candidates[best_move]
            moves[ref_index, user_index] = best_move

    path: list[tuple[int, int]] = []
    ref_index = ref_len
    user_index = user_len
    while ref_index > 0 or user_index > 0:
        if ref_index == 0:
            user_index -= 1
            path.append((0, user_index))
            continue
        if user_index == 0:
            ref_index -= 1
            path.append((ref_index, 0))
            continue

        path.append((ref_index - 1, user_index - 1))
        move = moves[ref_index, user_index]
        if move == 0:
            ref_index -= 1
            user_index -= 1
        elif move == 1:
            ref_index -= 1
        else:
            user_index -= 1

    path.reverse()
    logger.info(
        "DTW 경로 생성 완료: ref_frames=%d user_frames=%d path=%d",
        ref_len,
        user_len,
        len(path),
    )
    return path


def _extract_features(pose_frames: list[dict[str, Any]]) -> list[np.ndarray | None]:
    features: list[np.ndarray | None] = []
    for frame in pose_frames:
        vector = extract_angle_feature_vector(frame.get("landmarks", []))
        features.append(np.array(vector, dtype=float) if vector is not None else None)
    return features


def _fill_missing_features(
    features: list[np.ndarray | None],
    *,
    label: str,
) -> list[np.ndarray]:
    valid_indices = [index for index, feature in enumerate(features) if feature is not None]
    if not valid_indices:
        raise RuntimeError(f"No valid pose features extracted for {label} sequence")

    missing_count = len(features) - len(valid_indices)
    if missing_count:
        logger.warning(
            "누락된 DTW feature 보간 수행: sequence=%s missing=%d total=%d",
            label,
            missing_count,
            len(features),
        )

    filled: list[np.ndarray] = []
    first_valid_index = valid_indices[0]
    last_valid_index = valid_indices[-1]
    for index, feature in enumerate(features):
        if feature is not None:
            filled.append(feature.copy())
            continue

        if index < first_valid_index:
            leading_value = features[first_valid_index]
            assert leading_value is not None
            filled.append(leading_value.copy())
            continue

        if index > last_valid_index:
            trailing_value = features[last_valid_index]
            assert trailing_value is not None
            filled.append(trailing_value.copy())
            continue

        right_pointer = bisect_left(valid_indices, index)
        left_index = valid_indices[right_pointer - 1]
        right_index = valid_indices[right_pointer]
        left_value = features[left_index]
        right_value = features[right_index]
        assert left_value is not None
        assert right_value is not None

        alpha = (index - left_index) / (right_index - left_index)
        interpolated = left_value + alpha * (right_value - left_value)
        filled.append(interpolated)
    return filled
