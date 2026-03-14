from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from ai.core.logging import get_logger

logger = get_logger(__name__)

L_SHOULDER, R_SHOULDER = 11, 12
L_WRIST, R_WRIST = 15, 16


def ms_to_ts(ms: float, fps: float) -> str:
    """밀리초 값을 HH:MM:SS:FF 형식으로 변환한다."""
    total_s = ms / 1000.0
    hours = int(total_s // 3600)
    minutes = int((total_s % 3600) // 60)
    seconds = int(total_s % 60)
    frames = int(round((total_s % 1) * fps))
    if frames >= int(fps):
        frames = max(int(fps) - 1, 0)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}:{frames:02d}"


def detect_phase_markers(
    pose_frames: list[dict[str, Any]],
    *,
    fps: float,
    handed: str = "right",
) -> tuple[dict[str, tuple[Any, ...]], np.ndarray]:
    """샘플링된 pose 프레임에서 toss, backswing, finish 구간 경계를 찾는다."""
    from scipy.ndimage import gaussian_filter1d
    from scipy.signal import find_peaks

    toss_wrist = L_WRIST if handed == "right" else R_WRIST
    hit_wrist = R_WRIST if handed == "right" else L_WRIST

    def extract_series(joint_id: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        frames = np.array([int(frame["frame"]) for frame in pose_frames], dtype=int)
        timestamps = np.array([float(frame["timestamp_ms"]) for frame in pose_frames], dtype=float)

        detected_joint_frames: list[int] = []
        detected_joint_y_values: list[float] = []
        for frame in pose_frames:
            landmarks = frame["landmarks"]
            if frame["detected"] and len(landmarks) > joint_id:
                detected_joint_frames.append(int(frame["frame"]))
                detected_joint_y_values.append(float(landmarks[joint_id]["y"]))

        if len(detected_joint_frames) < 2:
            raise RuntimeError(
                "Insufficient detected pose frames for phase detection: "
                f"joint={joint_id} detected_frames={len(detected_joint_frames)} required>=2"
            )

        y_values = np.interp(frames, detected_joint_frames, detected_joint_y_values)
        return frames, timestamps, y_values

    frames, timestamps, toss_y = extract_series(toss_wrist)
    _, _, swing_y = extract_series(hit_wrist)

    toss_y_smooth = gaussian_filter1d(toss_y, 2.5)
    swing_y_smooth = gaussian_filter1d(swing_y, 2.5)
    toss_vel = np.gradient(toss_y_smooth)
    swing_vel = np.gradient(swing_y_smooth)
    frame_count = len(frames)

    def stamp(index: int) -> str:
        return ms_to_ts(float(timestamps[index]), fps)

    toss_candidates, _ = find_peaks(-toss_y_smooth, prominence=0.02)
    if len(toss_candidates):
        diff = toss_y_smooth[toss_candidates] - swing_y_smooth[toss_candidates]
        toss_peak = int(toss_candidates[int(np.argmin(diff))])
    else:
        toss_peak = int(np.argmin(toss_y_smooth))

    impact_search_start = min(toss_peak + 5, frame_count - 1)
    probe_end = min(toss_peak + 60, frame_count)
    gap_index = next(
        (
            index
            for index in range(impact_search_start, probe_end)
            if index > 0 and timestamps[index] - timestamps[index - 1] > 15_000
        ),
        None,
    )

    if gap_index is not None:
        impact = gap_index - 1
        gap_ms = float(timestamps[gap_index] - timestamps[gap_index - 1])
        backswing_end_ts = float(timestamps[impact]) + gap_ms * 0.15 + 2_000.0
    else:
        impact_end = min(toss_peak + 30, frame_count)
        impact_slice = swing_y[impact_search_start:impact_end]
        if len(impact_slice) == 0:
            raise RuntimeError("Unable to detect impact window for serve phases")
        impact = impact_search_start + int(np.argmin(impact_slice))
        backswing_end_ts = float(timestamps[impact])

    search_start = max(0, toss_peak - 90)
    segment_before = toss_vel[search_start:toss_peak]
    down_before = np.where(segment_before > 0.003)[0]
    toss_start = search_start + int(down_before[-1]) + 1 if len(down_before) else search_start
    toss_end = toss_peak
    backswing_start = toss_end
    backswing_end = impact
    finish_start = backswing_end

    finish_start_ms = float(timestamps[finish_start])
    in_window = timestamps[finish_start:] <= finish_start_ms + 90_000
    finish_search_end = max(finish_start + int(np.sum(in_window)), finish_start + 1)
    finish_vel = swing_vel[finish_start:finish_search_end]
    finish_y = swing_y_smooth[finish_start:finish_search_end]
    impact_y = swing_y_smooth[impact]
    fallen = finish_y > impact_y + 0.04
    slow = np.abs(finish_vel) < 0.005
    done = np.where(fallen & slow)[0]
    finish_end = finish_start + int(done[0]) if len(done) else finish_search_end - 1

    phases = {
        "toss_start": (toss_start, stamp(toss_start)),
        "toss_end": (toss_end, stamp(toss_end)),
        "backswing_start": (backswing_start, stamp(backswing_start)),
        "backswing_end": (backswing_end, ms_to_ts(backswing_end_ts, fps), backswing_end_ts),
        "finish_start": (finish_start, ms_to_ts(backswing_end_ts, fps), backswing_end_ts),
        "finish_end": (finish_end, stamp(finish_end)),
    }
    logger.info(
        "서브 phase 감지 완료: fps=%.3f toss=%s->%s backswing=%s->%s finish=%s->%s",
        fps,
        phases["toss_start"][1],
        phases["toss_end"][1],
        phases["backswing_start"][1],
        phases["backswing_end"][1],
        phases["finish_start"][1],
        phases["finish_end"][1],
    )
    return phases, timestamps


def serialize_phase_markers(
    phases: dict[str, tuple[Any, ...]],
    timestamps: np.ndarray,
) -> dict[str, dict[str, float | str]]:
    """phase marker tuple을 JSON 직렬화 가능한 형태로 바꾼다."""
    serialized: dict[str, dict[str, float | str]] = {}
    for key, values in phases.items():
        index = int(values[0])
        timestamp = str(values[1])
        timestamp_ms = float(values[2]) if len(values) > 2 else float(timestamps[index])
        serialized[key] = {
            "timestamp": timestamp,
            "timestamp_ms": timestamp_ms,
        }
    return serialized


def save_phase_json(phases: dict[str, dict[str, float | str]], output_path: Path) -> None:
    """감지된 phase 메타데이터를 JSON 파일로 저장한다."""
    output_path.write_text(
        json.dumps(phases, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info("phase 메타데이터 저장 완료: path=%s", output_path)
