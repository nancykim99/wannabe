from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from ai.apps.serve_pose.schemas import TimelineSection

LANDMARK_COUNT = 33
MODE_CONSERVATIVE = "conservative"
MODE_HYBRID = "hybrid"
MODE_AGGRESSIVE = "aggressive"
VALID_MODES = {MODE_CONSERVATIVE, MODE_HYBRID, MODE_AGGRESSIVE}


@dataclass(frozen=True, slots=True)
class PoseStabilizationConfig:
    mode: str = MODE_HYBRID
    ratio_min: float = 0.5
    ratio_max: float = 1.5
    joint_delta_max: float = 0.25
    interp_max_gap: int = 6
    ema_alpha: float = 0.35
    relax_enabled: bool = True
    relax_backswing_tail_ratio: float = 0.30
    relax_joint_delta_multiplier: float = 3.0
    relax_disable_ratio_check: bool = True
    relax_ema_alpha: float = 0.85


@dataclass(frozen=True, slots=True)
class _FrameMetrics:
    bbox_w: float
    bbox_h: float
    bbox_area: float
    shoulder: float
    hip: float


def stabilize_dense_pose_frames(
    dense_pose_frames: list[dict[str, Any]],
    timeline: TimelineSection,
    config: PoseStabilizationConfig,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    total_frames = max(int(timeline.total_frames), len(timeline.frame_times_ms))
    if total_frames <= 0:
        return [], _empty_stats()

    mode = _normalize_mode(config.mode)
    tensor = np.full((total_frames, LANDMARK_COUNT, 3), np.nan, dtype=np.float32)
    stats = _empty_stats()
    relaxed_mask = _build_relaxed_phase_mask(
        total_frames=total_frames,
        timeline=timeline,
        config=config,
    )
    stats["relaxed_frames"] = int(np.count_nonzero(relaxed_mask))

    frame_map: dict[int, list[dict[str, Any]]] = {}
    for frame_payload in dense_pose_frames:
        frame_index = _to_int(frame_payload.get("frame"))
        if frame_index is None or not (0 <= frame_index < total_frames):
            continue
        landmarks_payload = frame_payload.get("landmarks")
        if isinstance(landmarks_payload, list):
            frame_map[frame_index] = landmarks_payload

    for frame_index in range(total_frames):
        landmarks_payload = frame_map.get(frame_index)
        if not landmarks_payload:
            stats["empty_input_frames"] += 1
            continue

        for fallback_index, point in enumerate(landmarks_payload):
            if not isinstance(point, dict):
                continue
            point_index = _to_int(point.get("id"))
            if point_index is None:
                point_index = fallback_index
            if not (0 <= point_index < LANDMARK_COUNT):
                continue
            tensor[frame_index, point_index, 0] = _to_float(point.get("x"))
            tensor[frame_index, point_index, 1] = _to_float(point.get("y"))
            tensor[frame_index, point_index, 2] = _to_float(point.get("z"))

    _invalidate_out_of_range_points(tensor=tensor, stats=stats)

    if mode != MODE_CONSERVATIVE:
        _invalidate_ratio_anomaly_frames(
            tensor=tensor,
            mode=mode,
            ratio_min=float(config.ratio_min),
            ratio_max=float(config.ratio_max),
            relaxed_mask=relaxed_mask,
            relax_disable_ratio_check=bool(config.relax_disable_ratio_check),
            stats=stats,
        )
        _invalidate_joint_delta_points(
            tensor=tensor,
            mode=mode,
            joint_delta_max=float(config.joint_delta_max),
            relaxed_mask=relaxed_mask,
            relax_joint_delta_multiplier=max(float(config.relax_joint_delta_multiplier), 1.0),
            stats=stats,
        )

    _fill_missing_tensor(
        tensor=tensor,
        max_gap=max(int(config.interp_max_gap), 0),
        stats=stats,
    )

    if mode == MODE_AGGRESSIVE:
        _apply_median_filter(tensor=tensor, radius=2)

    if mode in {MODE_HYBRID, MODE_AGGRESSIVE}:
        _apply_ema(
            tensor=tensor,
            alpha=float(config.ema_alpha),
            relaxed_mask=relaxed_mask,
            relaxed_alpha=float(config.relax_ema_alpha),
        )

    np.nan_to_num(tensor[:, :, 0], copy=False, nan=0.0, posinf=1.0, neginf=0.0)
    np.nan_to_num(tensor[:, :, 1], copy=False, nan=0.0, posinf=1.0, neginf=0.0)
    np.nan_to_num(tensor[:, :, 2], copy=False, nan=0.0, posinf=0.0, neginf=0.0)
    tensor[:, :, 0] = np.clip(tensor[:, :, 0], 0.0, 1.0)
    tensor[:, :, 1] = np.clip(tensor[:, :, 1], 0.0, 1.0)

    stabilized_frames: list[dict[str, Any]] = []
    for frame_index in range(total_frames):
        stabilized_frames.append(
            {
                "frame": frame_index,
                "landmarks": [
                    {
                        "x": float(tensor[frame_index, joint_index, 0]),
                        "y": float(tensor[frame_index, joint_index, 1]),
                        "z": float(tensor[frame_index, joint_index, 2]),
                    }
                    for joint_index in range(LANDMARK_COUNT)
                ],
            }
        )
    return stabilized_frames, stats


def _empty_stats() -> dict[str, int]:
    return {
        "relaxed_frames": 0,
        "empty_input_frames": 0,
        "out_of_range_points": 0,
        "ratio_check_skipped_relaxed_frames": 0,
        "ratio_anomaly_frames": 0,
        "ratio_anomaly_frames_relaxed": 0,
        "ratio_anomaly_frames_non_relaxed": 0,
        "joint_delta_anomaly_points": 0,
        "joint_delta_anomaly_points_relaxed": 0,
        "joint_delta_anomaly_points_non_relaxed": 0,
        "linear_interpolated_points": 0,
        "leading_hold_points": 0,
        "trailing_hold_points": 0,
        "gap_hold_points": 0,
        "all_missing_joint_dims": 0,
    }


def _normalize_mode(mode: str) -> str:
    normalized = (mode or "").strip().lower()
    if normalized not in VALID_MODES:
        return MODE_HYBRID
    return normalized


def _to_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


def _to_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not np.isfinite(value):
            return None
        return int(value)
    try:
        parsed = int(str(value))
    except (TypeError, ValueError):
        return None
    return parsed


def _build_relaxed_phase_mask(
    *,
    total_frames: int,
    timeline: TimelineSection,
    config: PoseStabilizationConfig,
) -> np.ndarray:
    mask = np.zeros(total_frames, dtype=bool)
    if total_frames <= 0 or not bool(config.relax_enabled):
        return mask

    finish_range = _phase_frame_range(
        timeline=timeline,
        phase_name="finish",
        total_frames=total_frames,
    )
    if finish_range is None:
        return mask

    finish_start, finish_end = finish_range
    mask[finish_start : finish_end + 1] = True

    backswing_range = _phase_frame_range(
        timeline=timeline,
        phase_name="backswing",
        total_frames=total_frames,
    )
    if backswing_range is None:
        return mask

    backswing_start, backswing_end = backswing_range
    backswing_len = backswing_end - backswing_start + 1
    if backswing_len <= 0:
        return mask

    tail_ratio = min(max(float(config.relax_backswing_tail_ratio), 0.0), 1.0)
    if tail_ratio <= 0.0:
        return mask

    tail_len = max(1, int(np.ceil(backswing_len * tail_ratio)))
    tail_start = max(backswing_start, backswing_end - tail_len + 1)
    mask[tail_start : backswing_end + 1] = True
    return mask


def _phase_frame_range(
    *,
    timeline: TimelineSection,
    phase_name: str,
    total_frames: int,
) -> tuple[int, int] | None:
    for phase in timeline.phases:
        if str(phase.name).strip().lower() != phase_name:
            continue
        start = max(int(phase.start_frame), 0)
        end = min(int(phase.end_frame), total_frames - 1)
        if end < start:
            return None
        return start, end
    return None


def _invalidate_out_of_range_points(*, tensor: np.ndarray, stats: dict[str, int]) -> None:
    x = tensor[:, :, 0]
    y = tensor[:, :, 1]
    invalid_mask = (
        (~np.isfinite(x))
        | (~np.isfinite(y))
        | (x < 0.0)
        | (x > 1.0)
        | (y < 0.0)
        | (y > 1.0)
    )
    stats["out_of_range_points"] += int(np.count_nonzero(invalid_mask))
    tensor[invalid_mask] = np.nan


def _invalidate_ratio_anomaly_frames(
    *,
    tensor: np.ndarray,
    mode: str,
    ratio_min: float,
    ratio_max: float,
    relaxed_mask: np.ndarray,
    relax_disable_ratio_check: bool,
    stats: dict[str, int],
) -> None:
    if mode == MODE_AGGRESSIVE:
        effective_min = ratio_min
        effective_max = ratio_max
    else:
        # Hybrid mode should only suppress severe frame collapses/expansions.
        effective_min = ratio_min * 0.6
        effective_max = ratio_max * 1.8

    frame_metrics = [_compute_frame_metrics(tensor[index]) for index in range(tensor.shape[0])]

    for frame_index in range(1, tensor.shape[0]):
        if bool(relaxed_mask[frame_index]) and relax_disable_ratio_check:
            stats["ratio_check_skipped_relaxed_frames"] += 1
            continue

        current = frame_metrics[frame_index]
        previous = frame_metrics[frame_index - 1]
        if current is None or previous is None:
            continue

        anomaly_count = 0
        for current_value, previous_value in (
            (current.bbox_w, previous.bbox_w),
            (current.bbox_h, previous.bbox_h),
            (current.bbox_area, previous.bbox_area),
        ):
            ratio = _safe_ratio(current_value, previous_value)
            if ratio is None:
                continue
            if ratio < effective_min or ratio > effective_max:
                anomaly_count += 1

        if anomaly_count >= 2:
            tensor[frame_index, :, :] = np.nan
            stats["ratio_anomaly_frames"] += 1
            if bool(relaxed_mask[frame_index]):
                stats["ratio_anomaly_frames_relaxed"] += 1
            else:
                stats["ratio_anomaly_frames_non_relaxed"] += 1


def _safe_ratio(current: float, previous: float) -> float | None:
    if not np.isfinite(current) or not np.isfinite(previous):
        return None
    if previous == 0.0:
        return None
    return current / previous


def _compute_frame_metrics(frame_tensor: np.ndarray) -> _FrameMetrics | None:
    valid_mask = np.isfinite(frame_tensor[:, 0]) & np.isfinite(frame_tensor[:, 1])
    if int(np.count_nonzero(valid_mask)) < 2:
        return None

    valid_x = frame_tensor[valid_mask, 0]
    valid_y = frame_tensor[valid_mask, 1]
    bbox_w = float(np.max(valid_x) - np.min(valid_x))
    bbox_h = float(np.max(valid_y) - np.min(valid_y))
    bbox_area = bbox_w * bbox_h

    shoulder = _distance_if_valid(frame_tensor, left=11, right=12)
    hip = _distance_if_valid(frame_tensor, left=23, right=24)
    return _FrameMetrics(
        bbox_w=bbox_w,
        bbox_h=bbox_h,
        bbox_area=bbox_area,
        shoulder=shoulder,
        hip=hip,
    )


def _distance_if_valid(frame_tensor: np.ndarray, *, left: int, right: int) -> float:
    left_xy = frame_tensor[left, :2]
    right_xy = frame_tensor[right, :2]
    if not np.isfinite(left_xy).all() or not np.isfinite(right_xy).all():
        return float("nan")
    delta = left_xy - right_xy
    return float(np.hypot(delta[0], delta[1]))


def _invalidate_joint_delta_points(
    *,
    tensor: np.ndarray,
    mode: str,
    joint_delta_max: float,
    relaxed_mask: np.ndarray,
    relax_joint_delta_multiplier: float,
    stats: dict[str, int],
) -> None:
    if mode == MODE_AGGRESSIVE:
        effective_joint_delta_max = joint_delta_max
    else:
        effective_joint_delta_max = joint_delta_max * 1.6

    for joint_index in range(LANDMARK_COUNT):
        last_valid_xy: np.ndarray | None = None
        for frame_index in range(tensor.shape[0]):
            current_xy = tensor[frame_index, joint_index, :2]
            if not np.isfinite(current_xy).all():
                continue

            if last_valid_xy is not None:
                delta = np.abs(current_xy - last_valid_xy)
                threshold = effective_joint_delta_max
                if bool(relaxed_mask[frame_index]):
                    threshold *= relax_joint_delta_multiplier
                if float(np.max(delta)) > threshold:
                    tensor[frame_index, joint_index, :] = np.nan
                    stats["joint_delta_anomaly_points"] += 1
                    if bool(relaxed_mask[frame_index]):
                        stats["joint_delta_anomaly_points_relaxed"] += 1
                    else:
                        stats["joint_delta_anomaly_points_non_relaxed"] += 1
                    continue

            last_valid_xy = current_xy.copy()


def _fill_missing_tensor(
    *,
    tensor: np.ndarray,
    max_gap: int,
    stats: dict[str, int],
) -> None:
    frame_count = tensor.shape[0]
    for joint_index in range(LANDMARK_COUNT):
        for dim_index in range(3):
            series = tensor[:, joint_index, dim_index]
            valid_indices = np.flatnonzero(np.isfinite(series))

            if valid_indices.size == 0:
                series[:] = 0.0
                stats["all_missing_joint_dims"] += 1
                continue

            first_valid = int(valid_indices[0])
            if first_valid > 0:
                series[:first_valid] = series[first_valid]
                stats["leading_hold_points"] += first_valid

            last_valid = int(valid_indices[-1])
            if last_valid < frame_count - 1:
                trailing_count = frame_count - 1 - last_valid
                series[last_valid + 1 :] = series[last_valid]
                stats["trailing_hold_points"] += trailing_count

            for left_index, right_index in zip(valid_indices[:-1], valid_indices[1:], strict=False):
                left = int(left_index)
                right = int(right_index)
                gap = right - left - 1
                if gap <= 0:
                    continue
                if gap <= max_gap:
                    delta = (series[right] - series[left]) / float(gap + 1)
                    for offset in range(1, gap + 1):
                        series[left + offset] = series[left] + delta * offset
                    stats["linear_interpolated_points"] += gap
                else:
                    series[left + 1 : right] = series[left]
                    stats["gap_hold_points"] += gap

            tensor[:, joint_index, dim_index] = series


def _apply_median_filter(*, tensor: np.ndarray, radius: int) -> None:
    if radius <= 0:
        return
    frame_count = tensor.shape[0]
    for joint_index in range(LANDMARK_COUNT):
        for dim_index in range(3):
            values = tensor[:, joint_index, dim_index]
            filtered = np.empty_like(values)
            for frame_index in range(frame_count):
                start = max(0, frame_index - radius)
                end = min(frame_count, frame_index + radius + 1)
                filtered[frame_index] = float(np.median(values[start:end]))
            tensor[:, joint_index, dim_index] = filtered


def _apply_ema(
    *,
    tensor: np.ndarray,
    alpha: float,
    relaxed_mask: np.ndarray,
    relaxed_alpha: float,
) -> None:
    bounded_alpha = min(max(alpha, 0.0), 1.0)
    bounded_relaxed_alpha = min(max(relaxed_alpha, 0.0), 1.0)
    if bounded_alpha <= 0.0:
        return
    for joint_index in range(LANDMARK_COUNT):
        for dim_index in range(3):
            values = tensor[:, joint_index, dim_index]
            smoothed = np.empty_like(values)
            smoothed[0] = values[0]
            for frame_index in range(1, values.shape[0]):
                frame_alpha = (
                    bounded_relaxed_alpha
                    if bool(relaxed_mask[frame_index])
                    else bounded_alpha
                )
                smoothed[frame_index] = (
                    frame_alpha * values[frame_index]
                    + (1.0 - frame_alpha) * smoothed[frame_index - 1]
                )
            tensor[:, joint_index, dim_index] = smoothed
