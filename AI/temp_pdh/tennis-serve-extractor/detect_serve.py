from __future__ import annotations

import argparse
import json
import logging
import os
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

try:
    import cv2
except ModuleNotFoundError:  # pragma: no cover - exercised at runtime environment.
    cv2 = None  # type: ignore[assignment]

try:
    import tensorflow as tf
except ModuleNotFoundError:  # pragma: no cover - exercised at runtime environment.
    tf = None  # type: ignore[assignment]

try:
    import onnxruntime as ort
except ModuleNotFoundError:  # pragma: no cover - exercised at runtime environment.
    ort = None  # type: ignore[assignment]


EXCLUDED_KEYPOINTS = ("left_eye", "right_eye", "left_ear", "right_ear")
# MoveNet 17개 키포인트 인덱스 중 RNN feature에 사용하는 13개:
# 0:nose, 5:left_shoulder, 6:right_shoulder, 7:left_elbow, 8:right_elbow,
# 9:left_wrist, 10:right_wrist, 11:left_hip, 12:right_hip,
# 13:left_knee, 14:right_knee, 15:left_ankle, 16:right_ankle
FEATURE_KEYPOINT_INDICES = (0, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16)
FEATURE_KEYPOINT_COUNT = 13
CLASS_INDEX_SERVE = 3
EXPECTED_FEATURE_LENGTH = 26
YOLO_INPUT_SIZE = 640
YOLO_PERSON_CLASS_ID = 0
YOLO_CONFIDENCE_THRESHOLD = 0.25
YOLO_NMS_THRESHOLD = 0.45
POSE_CROP_SIZE = 192
BBOX_HOLD_FRAMES = 8
BBOX_MIN_HEIGHT_RATIO = 0.08
BBOX_MIN_AREA_RATIO = 0.004
BBOX_MIN_ASPECT_RATIO = 0.18
BBOX_MAX_ASPECT_RATIO = 1.35
BBOX_MIN_HEIGHT_KEEP_RATIO = 0.55
BBOX_MIN_WIDTH_KEEP_RATIO = 0.45
BBOX_MAX_CENTER_SHIFT_RATIO = 0.60
BBOX_MAX_TOP_DROP_RATIO = 0.35
TORSO_CONFIDENCE_THRESHOLD = 0.20
FEATURE_MISSING_CONFIDENCE_THRESHOLD = 0.0
FEATURE_HOLD_MAX_FRAMES = 8
SERVE_CLIP_START_OFFSET_FRAMES = 70
SERVE_CLIP_END_OFFSET_FRAMES = 20
SERVE_CLIP_CROP_DEFAULT_WIDTH = 360
SERVE_CLIP_CROP_DEFAULT_HEIGHT = 800
SERVE_CLIP_ASPECT_WIDTH = 9
SERVE_CLIP_ASPECT_HEIGHT = 20
SERVE_CLIP_CROP_EMA_ALPHA = 0.35
SEED_MATCH_WINDOW_FRAMES = 2
SEED_MATCH_MIN_IOU = 0.10
SEED_LINK_MIN_IOU = 0.15
SEED_LINK_MIN_SCORE = 0.35
SEED_LINK_IOU_WEIGHT = 0.7
SEED_LINK_CONFIDENCE_WEIGHT = 0.3
PROGRESS_LOG_STEP_PCT = 5
DEFAULT_CPU_THREADS = 4
RECOVERABLE_POSE_INPUT_ERROR_MESSAGES = frozenset(
    {
        "width_overflow_after_height_resize",
        "subframe must be non-empty",
        "target shape must be positive",
        "MoveNet crop is empty after sanitization.",
    }
)
CropBox = tuple[int, int, int, int]

logger = logging.getLogger(__name__)


def _resolve_runtime_threads() -> int:
    raw_value = os.getenv("SERVE_POSE_CPU_THREADS", "").strip()
    if raw_value:
        try:
            parsed = int(raw_value)
            if parsed > 0:
                return parsed
        except ValueError:
            logger.warning(
                "Invalid SERVE_POSE_CPU_THREADS value=%s; using auto thread count.",
                raw_value,
            )

    cpu_count = os.cpu_count() or 1
    return max(1, min(DEFAULT_CPU_THREADS, cpu_count))


def _coerce_analysis_id(value: object) -> str | None:
    if isinstance(value, str):
        normalized = value.strip()
        if normalized:
            return normalized
    return None


def _estimate_video_frame_count(cap: Any) -> int:
    if cv2 is None or not hasattr(cap, "get"):
        return 0

    try:
        frame_count = float(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    except Exception:
        return 0

    if not np.isfinite(frame_count) or frame_count <= 0.0:
        return 0
    return max(int(round(frame_count)), 0)


def _compute_progress_pct(*, processed: int, total: int) -> int:
    if total <= 0:
        return 0
    bounded = max(0, min(processed, total))
    return max(0, min(int((bounded * 100) / total), 100))


def _log_detect_stage(
    *,
    stage: str,
    status: str,
    analysis_id: str | None,
    stage_started_at: float,
    progress_pct: int | str,
    processed: int | str,
    total: int | str,
    detail: str = "",
) -> None:
    elapsed_ms = (time.perf_counter() - stage_started_at) * 1000.0
    logger.info(
        "serve-pose perf: cycle=detect_serve analysis_id=%s stage=%s status=%s "
        "progress_pct=%s processed=%s total=%s elapsed_ms=%.3f detail=%s",
        analysis_id or "-",
        stage,
        status,
        progress_pct,
        processed,
        total,
        elapsed_ms,
        detail if detail else "-",
    )


@dataclass
class StageProgressLogger:
    stage: str
    analysis_id: str | None
    total: int
    started_at: float = field(default_factory=time.perf_counter)
    _last_progress_boundary: int = field(default=0, init=False)

    def start(self) -> None:
        _log_detect_stage(
            stage=self.stage,
            status="start",
            analysis_id=self.analysis_id,
            stage_started_at=self.started_at,
            progress_pct=0,
            processed=0,
            total=max(self.total, 0),
        )

    def progress(self, processed: int) -> None:
        if self.total <= 0:
            return
        progress_pct = _compute_progress_pct(processed=processed, total=self.total)
        boundary = (progress_pct // PROGRESS_LOG_STEP_PCT) * PROGRESS_LOG_STEP_PCT
        if boundary <= 0 or boundary <= self._last_progress_boundary:
            return
        self._last_progress_boundary = boundary
        _log_detect_stage(
            stage=self.stage,
            status="progress",
            analysis_id=self.analysis_id,
            stage_started_at=self.started_at,
            progress_pct=boundary,
            processed=max(0, min(processed, self.total)),
            total=self.total,
        )

    def ok(self, *, processed: int, detail: str = "") -> None:
        if self.total > 0:
            progress_pct = _compute_progress_pct(processed=processed, total=self.total)
            bounded_processed = max(0, min(processed, self.total))
            total_value: int | str = self.total
        else:
            progress_pct = 100 if processed > 0 else 0
            bounded_processed = max(processed, 0)
            total_value = "-"

        _log_detect_stage(
            stage=self.stage,
            status="ok",
            analysis_id=self.analysis_id,
            stage_started_at=self.started_at,
            progress_pct=progress_pct,
            processed=bounded_processed,
            total=total_value,
            detail=detail,
        )


def _require_runtime_dependencies() -> None:
    if cv2 is None:
        raise RuntimeError(
            "opencv-python is required to read videos. "
            "Install dependencies from AI/requirements-serve-pose.txt."
        )
    if tf is None:
        raise RuntimeError(
            "tensorflow-cpu is required to run MoveNet and tennis_rnn.h5. "
            "Install dependencies from AI/requirements-serve-pose.txt."
        )
    if ort is None:
        raise RuntimeError(
            "onnxruntime is required to run YOLO person detection. "
            "Install dependencies from AI/requirements-serve-pose.txt."
        )


@dataclass(frozen=True)
class ServeEvent:
    frame_id: int
    serve_probability: float


@dataclass
class ServeClipRecord:
    event_frame_id: int
    clip_start_frame: int
    clip_end_frame: int
    clip_path: str = ""
    skipped_reason: str = ""

    def to_result_dict(self) -> dict[str, Any]:
        return {
            "event_frame_id": self.event_frame_id,
            "clip_start_frame": self.clip_start_frame,
            "clip_end_frame": self.clip_end_frame,
            "clip_path": self.clip_path,
            "skipped_reason": self.skipped_reason,
        }


@dataclass(frozen=True)
class DetectionPaths:
    video_path: Path
    yolo_path: Path
    movenet_path: Path
    rnn_path: Path
    json_out: Path
    serve_clips_dir: Path | None
    debug_video_out: Path | None
    debug_crop_video_out: Path | None


@dataclass
class DetectionCounters:
    frame_count: int = 0
    yolo_detected_frames: int = 0
    yolo_missed_frames: int = 0
    bbox_rejected_frames: int = 0
    hold_used_frames: int = 0
    pose_rejected_frames: int = 0


@dataclass
class FeatureHoldState:
    last_coords: np.ndarray = field(
        default_factory=lambda: np.zeros((FEATURE_KEYPOINT_COUNT, 2), dtype=np.float32)
    )
    hold_ages: np.ndarray = field(
        default_factory=lambda: np.zeros(FEATURE_KEYPOINT_COUNT, dtype=np.int32)
    )
    has_last: np.ndarray = field(
        default_factory=lambda: np.zeros(FEATURE_KEYPOINT_COUNT, dtype=bool)
    )


@dataclass
class TrackingState:
    last_person_box: CropBox | None = None
    last_good_yolo_box: CropBox | None = None
    hold_remaining: int = 0
    extractor: MoveNetPoseExtractor | None = None
    feature_hold_state: FeatureHoldState = field(default_factory=FeatureHoldState)


@dataclass(frozen=True)
class SeedTrackingRequest:
    frame_time_ms: float
    bbox: CropBox
    player_id: str | None = None


@dataclass(frozen=True)
class SeedMatchResult:
    frame_id: int | None
    box: CropBox | None
    matched_iou: float
    match_strategy: str


@dataclass
class FrameStepOutput:
    feature_vector: np.ndarray | None
    selected_person_box: CropBox | None
    pose_crop_box: CropBox | None
    clip_person_box: CropBox | None
    debug_keypoints: np.ndarray | None
    yolo_mode: str
    box_status: str


@dataclass
class DetectionRuntime:
    detector: ServeDetector
    yolo_detector: YoloPersonDetector
    cap: Any
    debug_writer: Any | None
    debug_crop_writer: Any | None


@dataclass(frozen=True)
class PersonDetection:
    box: CropBox
    confidence: float


@dataclass(frozen=True)
class ResizePadMeta:
    source_width: int
    source_height: int
    target_width: int
    target_height: int
    scale: float
    pad_x: float
    pad_y: float


def _sanitize_crop_box(
    box: CropBox,
    *,
    frame_width: int,
    frame_height: int,
) -> CropBox:
    left, top, right, bottom = box
    left = max(0, min(int(left), max(frame_width - 1, 0)))
    top = max(0, min(int(top), max(frame_height - 1, 0)))
    right = max(left + 1, min(int(right), frame_width))
    bottom = max(top + 1, min(int(bottom), frame_height))
    return (left, top, right, bottom)


def _extract_crop(frame: np.ndarray, x: int, y: int, cw: int, ch: int) -> np.ndarray:
    if cw <= 0 or ch <= 0:
        raise ValueError(f"crop width/height must be positive: cw={cw}, ch={ch}")

    frame_height, frame_width = frame.shape[:2]
    if frame.ndim == 2:
        canvas = np.zeros((ch, cw), dtype=frame.dtype)
    else:
        canvas = np.zeros((ch, cw, frame.shape[2]), dtype=frame.dtype)

    src_x1 = max(0, x)
    src_y1 = max(0, y)
    src_x2 = min(frame_width, x + cw)
    src_y2 = min(frame_height, y + ch)
    if src_x1 >= src_x2 or src_y1 >= src_y2:
        return canvas

    dst_x1 = src_x1 - x
    dst_y1 = src_y1 - y
    dst_x2 = dst_x1 + (src_x2 - src_x1)
    dst_y2 = dst_y1 + (src_y2 - src_y1)
    canvas[dst_y1:dst_y2, dst_x1:dst_x2] = frame[src_y1:src_y2, src_x1:src_x2]
    return canvas


def _calculate_person_crop_box(
    person_box: CropBox,
    frame_width: int,
    frame_height: int,
) -> tuple[int, int, int, int]:
    person_left, person_top, person_right, person_bottom = _sanitize_crop_box(
        person_box,
        frame_width=frame_width,
        frame_height=frame_height,
    )
    person_width = max(person_right - person_left, 1)
    person_height = max(person_bottom - person_top, 1)
    left_margin = person_width // 4
    crop_height = max(
        person_height * 2,
        int(np.ceil(person_width * SERVE_CLIP_ASPECT_HEIGHT / SERVE_CLIP_ASPECT_WIDTH)),
        1,
    )
    crop_width = max(
        1,
        int(round(crop_height * SERVE_CLIP_ASPECT_WIDTH / SERVE_CLIP_ASPECT_HEIGHT)),
    )
    crop_x = person_left - left_margin
    crop_y = person_top - (person_height // 2)
    return crop_x, crop_y, crop_width, crop_height


def _resized_width_after_height_resize(
    *,
    source_width: int,
    source_height: int,
    target_height: int,
) -> int:
    if source_width <= 0 or source_height <= 0 or target_height <= 0:
        return 0
    scale = float(target_height) / float(source_height)
    return max(1, int(round(float(source_width) * scale)))


def _is_candidate_bbox_valid(
    candidate_box: CropBox,
    *,
    frame_width: int,
    frame_height: int,
    last_good_box: CropBox | None,
    target_width: int = POSE_CROP_SIZE,
    target_height: int = POSE_CROP_SIZE,
) -> tuple[bool, str]:
    left, top, right, bottom = candidate_box
    width = max(right - left, 1)
    height = max(bottom - top, 1)
    area = width * height
    frame_area = max(frame_width * frame_height, 1)
    aspect_ratio = width / height

    if height < frame_height * BBOX_MIN_HEIGHT_RATIO:
        return False, "small_height"
    if area < frame_area * BBOX_MIN_AREA_RATIO:
        return False, "small_area"
    if aspect_ratio < BBOX_MIN_ASPECT_RATIO or aspect_ratio > BBOX_MAX_ASPECT_RATIO:
        return False, "bad_aspect"
    resized_width = _resized_width_after_height_resize(
        source_width=width,
        source_height=height,
        target_height=target_height,
    )
    if resized_width > target_width:
        return False, "width_overflow_after_height_resize"

    if last_good_box is None:
        return True, "ok"

    p_left, p_top, p_right, p_bottom = last_good_box
    prev_width = max(p_right - p_left, 1)
    prev_height = max(p_bottom - p_top, 1)

    if height < prev_height * BBOX_MIN_HEIGHT_KEEP_RATIO:
        return False, "shrink_height"
    if width < prev_width * BBOX_MIN_WIDTH_KEEP_RATIO:
        return False, "shrink_width"

    prev_center_x = (p_left + p_right) / 2.0
    prev_center_y = (p_top + p_bottom) / 2.0
    center_x = (left + right) / 2.0
    center_y = (top + bottom) / 2.0
    center_shift = float(np.hypot(center_x - prev_center_x, center_y - prev_center_y))
    prev_diag = float(np.hypot(prev_width, prev_height))
    if center_shift > prev_diag * BBOX_MAX_CENTER_SHIFT_RATIO:
        return False, "center_jump"

    top_drop = top - p_top
    if top_drop > prev_height * BBOX_MAX_TOP_DROP_RATIO:
        return False, "top_drop"

    return True, "ok"


def _is_torso_pose_valid(
    keypoints_with_scores: np.ndarray,
    *,
    min_confidence: float = TORSO_CONFIDENCE_THRESHOLD,
) -> bool:
    keypoints = keypoints_with_scores.reshape(17, 3)
    confidences = keypoints[:, 2]
    shoulders = int(confidences[5] >= min_confidence) + int(confidences[6] >= min_confidence)
    hips = int(confidences[11] >= min_confidence) + int(confidences[12] >= min_confidence)
    torso_visible = shoulders + hips
    return shoulders >= 1 and hips >= 1 and torso_visible >= 3


def _is_recoverable_pose_input_error(exc: ValueError) -> bool:
    return str(exc).strip() in RECOVERABLE_POSE_INPUT_ERROR_MESSAGES


def _resize_subframe_by_height_with_center_pad(
    subframe: np.ndarray,
    *,
    target_width: int,
    target_height: int,
) -> tuple[np.ndarray, int, int, int, int]:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        raise RuntimeError("OpenCV is not available.")

    source_height, source_width = subframe.shape[:2]
    if source_height <= 0 or source_width <= 0:
        raise ValueError("subframe must be non-empty")
    if target_width <= 0 or target_height <= 0:
        raise ValueError("target shape must be positive")

    resized_width = _resized_width_after_height_resize(
        source_width=source_width,
        source_height=source_height,
        target_height=target_height,
    )
    if resized_width > target_width:
        raise ValueError("width_overflow_after_height_resize")

    resized = cv2.resize(
        subframe,
        (resized_width, target_height),
        interpolation=cv2.INTER_LINEAR,
    )
    canvas = np.zeros((target_height, target_width, 3), dtype=subframe.dtype)
    pad_x = (target_width - resized_width) // 2
    pad_y = 0
    canvas[:, pad_x : pad_x + resized_width] = resized
    return canvas, pad_x, pad_y, source_width, source_height


def _select_lowest_person_box(detections: list[PersonDetection]) -> CropBox:
    selected = max(
        detections,
        key=lambda item: (
            (item.box[1] + item.box[3]) / 2.0,
            item.confidence,
            item.box[3] - item.box[1],
        ),
    )
    return selected.box


def _resolve_yolo_input_size(input_shape: list[Any]) -> int:
    if len(input_shape) >= 4:
        height = input_shape[-2]
        width = input_shape[-1]
        if isinstance(height, int) and height > 0 and isinstance(width, int) and width > 0:
            return int(max(height, width))

    for dim in reversed(input_shape):
        if isinstance(dim, int) and dim >= 32:
            return int(dim)
    return YOLO_INPUT_SIZE


def _prepare_yolo_input(
    image_bgr: np.ndarray,
    *,
    input_size: int,
) -> tuple[np.ndarray, float, int, int]:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        raise RuntimeError("OpenCV is not available.")

    image_height, image_width = image_bgr.shape[:2]
    if image_height <= 0 or image_width <= 0:
        raise RuntimeError("Invalid image shape for YOLO input.")

    scale = min(input_size / image_width, input_size / image_height)
    resized_width = max(1, int(round(image_width * scale)))
    resized_height = max(1, int(round(image_height * scale)))
    resized = cv2.resize(
        image_bgr,
        (resized_width, resized_height),
        interpolation=cv2.INTER_LINEAR,
    )

    canvas = np.full((input_size, input_size, 3), 114, dtype=np.uint8)
    pad_x = (input_size - resized_width) // 2
    pad_y = (input_size - resized_height) // 2
    canvas[pad_y : pad_y + resized_height, pad_x : pad_x + resized_width] = resized

    rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)
    tensor = rgb.astype(np.float32) / 255.0
    tensor = np.transpose(tensor, (2, 0, 1))[None, ...]
    return tensor, scale, pad_x, pad_y


def _flatten_nms_indices(indices: Any) -> list[int]:
    if indices is None:
        return []
    if isinstance(indices, tuple):
        if not indices:
            return []
        indices = indices[0]
    if hasattr(indices, "flatten"):
        return [int(index) for index in indices.flatten().tolist()]
    return [int(index) for index in indices]


def _normalize_yolo_rows(prediction: Any) -> np.ndarray | None:
    raw = np.array(prediction)
    squeezed = np.squeeze(raw)
    if squeezed.ndim == 1:
        return None
    if squeezed.ndim == 2:
        rows = squeezed
    elif squeezed.ndim == 3:
        rows = squeezed[0]
    else:
        return None
    if rows.ndim != 2:
        return None
    if rows.shape[0] < rows.shape[1] and rows.shape[0] in (6, 7, 84, 85):
        rows = rows.T
    if rows.shape[1] < 6:
        return None
    return rows


def _parse_yolo_row(
    row: np.ndarray,
    *,
    row_width: int,
) -> tuple[int, float, float, float, float, float]:
    if row_width == 6:
        x1, y1, x2, y2, confidence, class_id_raw = row[:6]
        return int(class_id_raw), float(confidence), float(x1), float(y1), float(x2), float(y2)

    if row_width >= 85:
        center_x, center_y, box_width, box_height, objectness = row[:5]
        class_scores = row[5:]
        class_id = int(np.argmax(class_scores))
        confidence = float(objectness) * float(class_scores[class_id])
        return (
            class_id,
            confidence,
            float(center_x - box_width / 2.0),
            float(center_y - box_height / 2.0),
            float(center_x + box_width / 2.0),
            float(center_y + box_height / 2.0),
        )

    center_x, center_y, box_width, box_height = row[:4]
    class_scores = row[4:]
    class_id = int(np.argmax(class_scores))
    confidence = float(class_scores[class_id])
    return (
        class_id,
        confidence,
        float(center_x - box_width / 2.0),
        float(center_y - box_height / 2.0),
        float(center_x + box_width / 2.0),
        float(center_y + box_height / 2.0),
    )


def _map_candidate_box_to_frame(
    *,
    box_x1: float,
    box_y1: float,
    box_x2: float,
    box_y2: float,
    scale: float,
    pad_x: int,
    pad_y: int,
    image_width: int,
    image_height: int,
) -> CropBox:
    mapped_x1 = int(round((box_x1 - pad_x) / scale))
    mapped_y1 = int(round((box_y1 - pad_y) / scale))
    mapped_x2 = int(round((box_x2 - pad_x) / scale))
    mapped_y2 = int(round((box_y2 - pad_y) / scale))
    return _sanitize_crop_box(
        (mapped_x1, mapped_y1, mapped_x2, mapped_y2),
        frame_width=image_width,
        frame_height=image_height,
    )


def _decode_yolo_predictions(
    prediction: Any,
    *,
    scale: float,
    pad_x: int,
    pad_y: int,
    image_width: int,
    image_height: int,
) -> list[PersonDetection]:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        raise RuntimeError("OpenCV is not available.")

    rows = _normalize_yolo_rows(prediction)
    if rows is None:
        return []
    row_width = int(rows.shape[1])

    candidate_boxes_xyxy: list[CropBox] = []
    candidate_boxes_xywh: list[list[int]] = []
    candidate_confidences: list[float] = []
    for row in rows:
        class_id, confidence, box_x1, box_y1, box_x2, box_y2 = _parse_yolo_row(
            np.asarray(row),
            row_width=row_width,
        )

        if class_id != YOLO_PERSON_CLASS_ID or confidence < YOLO_CONFIDENCE_THRESHOLD:
            continue

        mapped_box = _map_candidate_box_to_frame(
            box_x1=box_x1,
            box_y1=box_y1,
            box_x2=box_x2,
            box_y2=box_y2,
            scale=scale,
            pad_x=pad_x,
            pad_y=pad_y,
            image_width=image_width,
            image_height=image_height,
        )
        box_left, box_top, box_right, box_bottom = mapped_box
        box_width = max(box_right - box_left, 1)
        box_height = max(box_bottom - box_top, 1)
        candidate_boxes_xyxy.append(mapped_box)
        candidate_boxes_xywh.append([box_left, box_top, box_width, box_height])
        candidate_confidences.append(float(confidence))

    if not candidate_boxes_xyxy:
        return []
    if len(candidate_boxes_xyxy) == 1:
        return [
            PersonDetection(
                box=candidate_boxes_xyxy[0],
                confidence=candidate_confidences[0],
            )
        ]

    nms_indices = cv2.dnn.NMSBoxes(
        candidate_boxes_xywh,
        candidate_confidences,
        YOLO_CONFIDENCE_THRESHOLD,
        YOLO_NMS_THRESHOLD,
    )
    selected_indices = _flatten_nms_indices(nms_indices)
    if not selected_indices:
        return []

    return [
        PersonDetection(
            box=candidate_boxes_xyxy[index],
            confidence=candidate_confidences[index],
        )
        for index in selected_indices
        if 0 <= index < len(candidate_boxes_xyxy)
    ]


class YoloPersonDetector:
    def __init__(self, model_path: Path) -> None:
        _require_runtime_dependencies()
        if ort is None:  # pragma: no cover - guarded by dependency check.
            raise RuntimeError("onnxruntime is not available.")

        runtime_threads = _resolve_runtime_threads()
        session_options = ort.SessionOptions()
        session_options.intra_op_num_threads = runtime_threads
        session_options.inter_op_num_threads = 1
        session_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self.model_path = model_path.resolve()
        self.session = ort.InferenceSession(
            str(self.model_path),
            sess_options=session_options,
            providers=["CPUExecutionProvider"],
        )
        input_meta = self.session.get_inputs()[0]
        self.input_name = str(input_meta.name)
        self.input_size = _resolve_yolo_input_size(list(input_meta.shape))
        logger.info(
            "YOLO runtime initialized: model=%s threads=%s input_size=%s",
            self.model_path,
            runtime_threads,
            self.input_size,
        )

    def detect(self, image_bgr: np.ndarray) -> list[PersonDetection]:
        tensor, scale, pad_x, pad_y = _prepare_yolo_input(image_bgr, input_size=self.input_size)
        outputs = self.session.run(None, {self.input_name: tensor})
        if not outputs:
            return []
        image_height, image_width = image_bgr.shape[:2]
        return _decode_yolo_predictions(
            outputs[0],
            scale=scale,
            pad_x=pad_x,
            pad_y=pad_y,
            image_width=image_width,
            image_height=image_height,
        )


def _detect_person_boxes_in_region(
    frame: np.ndarray,
    *,
    detect_person: Callable[[np.ndarray], list[PersonDetection]],
    region: CropBox,
) -> list[PersonDetection]:
    frame_height, frame_width = frame.shape[:2]
    region = _sanitize_crop_box(region, frame_width=frame_width, frame_height=frame_height)
    left, top, right, bottom = region
    roi = frame[top:bottom, left:right]
    if roi.size == 0:
        return []
    if left == 0 and top == 0 and right == frame_width and bottom == frame_height:
        return detect_person(frame)

    mapped: list[PersonDetection] = []
    for detection in detect_person(roi):
        box_left, box_top, box_right, box_bottom = detection.box
        mapped_box = _sanitize_crop_box(
            (
                left + box_left,
                top + box_top,
                left + box_right,
                top + box_bottom,
            ),
            frame_width=frame_width,
            frame_height=frame_height,
        )
        mapped.append(PersonDetection(box=mapped_box, confidence=detection.confidence))
    return mapped


def _select_person_box_with_fallback(
    frame: np.ndarray,
    *,
    detect_person: Callable[[np.ndarray], list[PersonDetection]],
    last_person_box: CropBox | None,
) -> tuple[CropBox | None, str]:
    frame_height, frame_width = frame.shape[:2]
    full_frame = (0, 0, frame_width, frame_height)

    if last_person_box is not None:
        tracked = _detect_person_boxes_in_region(
            frame,
            detect_person=detect_person,
            region=last_person_box,
        )
        if tracked:
            return _select_lowest_person_box(tracked), "tracked"

    full = _detect_person_boxes_in_region(
        frame,
        detect_person=detect_person,
        region=full_frame,
    )
    if full:
        return _select_lowest_person_box(full), "full"
    return None, "miss"


def _box_iou(a: CropBox, b: CropBox) -> float:
    a_left, a_top, a_right, a_bottom = a
    b_left, b_top, b_right, b_bottom = b
    ix1 = max(a_left, b_left)
    iy1 = max(a_top, b_top)
    ix2 = min(a_right, b_right)
    iy2 = min(a_bottom, b_bottom)
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    if inter <= 0:
        return 0.0
    a_area = max(a_right - a_left, 1) * max(a_bottom - a_top, 1)
    b_area = max(b_right - b_left, 1) * max(b_bottom - b_top, 1)
    union = max(a_area + b_area - inter, 1)
    return float(inter) / float(union)


def _box_center_distance(a: CropBox, b: CropBox) -> float:
    a_left, a_top, a_right, a_bottom = a
    b_left, b_top, b_right, b_bottom = b
    a_cx = (a_left + a_right) / 2.0
    a_cy = (a_top + a_bottom) / 2.0
    b_cx = (b_left + b_right) / 2.0
    b_cy = (b_top + b_bottom) / 2.0
    return float(np.hypot(a_cx - b_cx, a_cy - b_cy))


def _build_seed_tracking_request(args: argparse.Namespace) -> SeedTrackingRequest | None:
    frame_time = getattr(args, "target_seed_frame_time_ms", None)
    bbox_x = getattr(args, "target_seed_bbox_x", None)
    bbox_y = getattr(args, "target_seed_bbox_y", None)
    bbox_w = getattr(args, "target_seed_bbox_width", None)
    bbox_h = getattr(args, "target_seed_bbox_height", None)
    if (
        frame_time is None
        or bbox_x is None
        or bbox_y is None
        or bbox_w is None
        or bbox_h is None
    ):
        return None

    try:
        frame_time_ms = float(frame_time)
        x = float(bbox_x)
        y = float(bbox_y)
        width = float(bbox_w)
        height = float(bbox_h)
    except (TypeError, ValueError):
        return None

    if (
        (not np.isfinite(frame_time_ms))
        or (not np.isfinite(x))
        or (not np.isfinite(y))
        or (not np.isfinite(width))
        or (not np.isfinite(height))
        or frame_time_ms < 0.0
        or width <= 0.0
        or height <= 0.0
    ):
        return None

    left = int(round(x))
    top = int(round(y))
    right = left + max(1, int(round(width)))
    bottom = top + max(1, int(round(height)))
    player_id_raw = getattr(args, "target_seed_player_id", None)
    player_id = (
        str(player_id_raw)
        if isinstance(player_id_raw, str) and player_id_raw.strip()
        else None
    )
    return SeedTrackingRequest(
        frame_time_ms=frame_time_ms,
        bbox=(left, top, right, bottom),
        player_id=player_id,
    )


def _resolve_seed_frame_id(*, frame_time_ms: float, fps: float, frame_count: int) -> int:
    if frame_count <= 0:
        return 1
    if not np.isfinite(fps) or fps <= 0.0:
        fps = 30.0
    zero_based = int(round((frame_time_ms / 1000.0) * fps))
    return max(1, min(frame_count, zero_based + 1))


def _collect_pass1_candidates(
    *,
    cap: Any,
    detect_person: Callable[[np.ndarray], list[PersonDetection]],
    progress_logger: StageProgressLogger | None = None,
) -> tuple[list[list[PersonDetection]], int]:
    frame_candidates: list[list[PersonDetection]] = []
    frame_count = 0
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret or frame is None:
            break
        frame_count += 1
        frame_height, frame_width = frame.shape[:2]
        detections = _detect_person_boxes_in_region(
            frame,
            detect_person=detect_person,
            region=(0, 0, frame_width, frame_height),
        )
        frame_candidates.append(detections)
        if progress_logger is not None:
            progress_logger.progress(frame_count)
    return frame_candidates, frame_count


def _select_seed_match(
    *,
    frame_candidates: list[list[PersonDetection]],
    requested_seed_box: CropBox,
    resolved_seed_frame_id: int,
) -> SeedMatchResult:
    frame_count = len(frame_candidates)
    if frame_count == 0:
        return SeedMatchResult(
            frame_id=None,
            box=None,
            matched_iou=0.0,
            match_strategy="no_frames",
        )

    left = max(1, resolved_seed_frame_id - SEED_MATCH_WINDOW_FRAMES)
    right = min(frame_count, resolved_seed_frame_id + SEED_MATCH_WINDOW_FRAMES)

    best_iou = -1.0
    best_iou_frame: int | None = None
    best_iou_box: CropBox | None = None

    best_distance = float("inf")
    best_distance_frame: int | None = None
    best_distance_box: CropBox | None = None
    best_distance_iou = 0.0

    for frame_id in range(left, right + 1):
        for detection in frame_candidates[frame_id - 1]:
            candidate_box = detection.box
            score_iou = _box_iou(requested_seed_box, candidate_box)
            if score_iou > best_iou:
                best_iou = score_iou
                best_iou_frame = frame_id
                best_iou_box = candidate_box

            distance = _box_center_distance(requested_seed_box, candidate_box)
            if distance < best_distance:
                best_distance = distance
                best_distance_frame = frame_id
                best_distance_box = candidate_box
                best_distance_iou = score_iou

    if best_iou_frame is not None and best_iou_box is not None and best_iou >= SEED_MATCH_MIN_IOU:
        return SeedMatchResult(
            frame_id=best_iou_frame,
            box=best_iou_box,
            matched_iou=max(best_iou, 0.0),
            match_strategy="iou_match",
        )

    if best_distance_frame is not None and best_distance_box is not None:
        return SeedMatchResult(
            frame_id=best_distance_frame,
            box=best_distance_box,
            matched_iou=max(best_distance_iou, 0.0),
            match_strategy="center_distance_match",
        )

    return SeedMatchResult(
        frame_id=None,
        box=None,
        matched_iou=0.0,
        match_strategy="no_seed_candidate",
    )


def _select_link_candidate(
    *,
    candidates: list[PersonDetection],
    anchor_box: CropBox,
) -> tuple[CropBox | None, float, float]:
    best_box: CropBox | None = None
    best_iou = 0.0
    best_score = -1.0
    for candidate in candidates:
        iou_score = _box_iou(anchor_box, candidate.box)
        score = (SEED_LINK_IOU_WEIGHT * iou_score) + (
            SEED_LINK_CONFIDENCE_WEIGHT * float(candidate.confidence)
        )
        if score > best_score:
            best_score = score
            best_iou = iou_score
            best_box = candidate.box
    if best_box is None:
        return None, 0.0, 0.0
    return best_box, best_iou, max(best_score, 0.0)


def _link_seed_track_boxes(
    *,
    frame_candidates: list[list[PersonDetection]],
    seed_frame_id: int,
    seed_box: CropBox,
) -> list[CropBox | None]:
    frame_count = len(frame_candidates)
    tracked_boxes: list[CropBox | None] = [None] * frame_count
    if frame_count <= 0:
        return tracked_boxes

    tracked_boxes[seed_frame_id - 1] = seed_box

    anchor = seed_box
    for frame_id in range(seed_frame_id + 1, frame_count + 1):
        selected_box, iou_score, score = _select_link_candidate(
            candidates=frame_candidates[frame_id - 1],
            anchor_box=anchor,
        )
        if selected_box is not None and (
            iou_score >= SEED_LINK_MIN_IOU or score >= SEED_LINK_MIN_SCORE
        ):
            tracked_boxes[frame_id - 1] = selected_box
            anchor = selected_box

    anchor = seed_box
    for frame_id in range(seed_frame_id - 1, 0, -1):
        selected_box, iou_score, score = _select_link_candidate(
            candidates=frame_candidates[frame_id - 1],
            anchor_box=anchor,
        )
        if selected_box is not None and (
            iou_score >= SEED_LINK_MIN_IOU or score >= SEED_LINK_MIN_SCORE
        ):
            tracked_boxes[frame_id - 1] = selected_box
            anchor = selected_box

    return tracked_boxes


def _box_to_result_dict(box: CropBox | None) -> dict[str, int] | None:
    if box is None:
        return None
    left, top, right, bottom = box
    return {
        "x1": int(left),
        "y1": int(top),
        "x2": int(right),
        "y2": int(bottom),
    }


def _serialize_tracked_player_boxes(boxes: list[CropBox | None]) -> list[dict[str, Any]]:
    return [
        {
            "frame_id": frame_id,
            "bbox": _box_to_result_dict(box),
        }
        for frame_id, box in enumerate(boxes, start=1)
    ]


class MoveNetPoseExtractor:
    """MoveNet(TFLite) wrapper + ROI tracker."""

    KEYPOINT_DICT = {
        "nose": 0,
        "left_eye": 1,
        "right_eye": 2,
        "left_ear": 3,
        "right_ear": 4,
        "left_shoulder": 5,
        "right_shoulder": 6,
        "left_elbow": 7,
        "right_elbow": 8,
        "left_wrist": 9,
        "right_wrist": 10,
        "left_hip": 11,
        "right_hip": 12,
        "left_knee": 13,
        "right_knee": 14,
        "left_ankle": 15,
        "right_ankle": 16,
    }
    EDGES = {
        (0, 1): "m",
        (0, 2): "c",
        (1, 3): "m",
        (2, 4): "c",
        (0, 5): "m",
        (0, 6): "c",
        (5, 7): "m",
        (7, 9): "m",
        (6, 8): "c",
        (8, 10): "c",
        (5, 6): "y",
        (5, 11): "m",
        (6, 12): "c",
        (11, 12): "y",
        (11, 13): "m",
        (13, 15): "m",
        (12, 14): "c",
        (14, 16): "c",
    }
    COLORS = {"c": (255, 255, 0), "m": (255, 0, 255), "y": (0, 255, 255)}

    def __init__(
        self,
        model_path: Path,
        input_scale: str = "auto",
    ) -> None:
        _require_runtime_dependencies()
        if tf is None:  # pragma: no cover - guarded by _require_runtime_dependencies.
            raise RuntimeError("TensorFlow is not available.")

        runtime_threads = _resolve_runtime_threads()
        try:
            self.interpreter = tf.lite.Interpreter(
                model_path=str(model_path),
                num_threads=runtime_threads,
            )
        except TypeError:
            self.interpreter = tf.lite.Interpreter(model_path=str(model_path))
        self.interpreter.allocate_tensors()
        logger.info(
            "MoveNet runtime initialized: model=%s threads=%s input_scale=%s",
            model_path,
            runtime_threads,
            input_scale,
        )

        input_details = self.interpreter.get_input_details()[0]
        output_details = self.interpreter.get_output_details()[0]

        self.input_index = input_details["index"]
        self.output_index = output_details["index"]
        self.input_dtype = np.dtype(input_details["dtype"])
        self.input_scale = input_scale

        input_shape = input_details["shape"]
        if len(input_shape) != 4:
            raise ValueError(f"Unexpected MoveNet input shape: {input_shape}")
        self.input_height = int(input_shape[1])
        self.input_width = int(input_shape[2])

        self.keypoints_with_scores = np.zeros((1, 1, 17, 3), dtype=np.float32)
        self.keypoints_pixels_frame = np.zeros((17, 3), dtype=np.float32)
        self.last_pose_crop_box: CropBox | None = None

    def extract(self, frame: np.ndarray, *, crop_box: CropBox) -> None:
        if tf is None:  # pragma: no cover - guarded by _require_runtime_dependencies.
            raise RuntimeError("TensorFlow is not available.")

        frame_height, frame_width = frame.shape[:2]
        crop_box = _sanitize_crop_box(
            crop_box,
            frame_width=frame_width,
            frame_height=frame_height,
        )
        left, top, right, bottom = crop_box
        subframe = frame[top:bottom, left:right]
        if subframe.size == 0:
            raise RuntimeError("MoveNet crop is empty after sanitization.")
        input_image, resize_meta = self._prepare_input(subframe)

        self.interpreter.set_tensor(self.input_index, input_image)
        self.interpreter.invoke()
        self.keypoints_with_scores = self.interpreter.get_tensor(self.output_index)
        self.keypoints_pixels_frame = self._transform_to_frame_coordinates(
            self.keypoints_with_scores,
            crop_box=crop_box,
            resize_meta=resize_meta,
        )
        self.last_pose_crop_box = crop_box

    def discard(self, keypoints: tuple[str, ...]) -> None:
        for keypoint in keypoints:
            idx = self.KEYPOINT_DICT[keypoint]
            self.keypoints_with_scores[0, 0, idx, 2] = 0.0
            self.keypoints_pixels_frame[idx, 2] = 0.0

    def _prepare_input(self, subframe: np.ndarray) -> tuple[np.ndarray, ResizePadMeta]:
        if tf is None:  # pragma: no cover - guarded by _require_runtime_dependencies.
            raise RuntimeError("TensorFlow is not available.")

        padded, pad_x, pad_y, source_width, source_height = (
            _resize_subframe_by_height_with_center_pad(
                subframe,
                target_width=self.input_width,
                target_height=self.input_height,
            )
        )
        prepared_np = np.expand_dims(padded, axis=0)

        if self.input_scale == "auto":
            if np.issubdtype(self.input_dtype, np.floating):
                prepared = prepared_np.astype(np.float32) / 255.0
            else:
                prepared = prepared_np
        elif self.input_scale == "0_255":
            prepared = prepared_np
        elif self.input_scale == "0_1":
            prepared = prepared_np.astype(np.float32) / 255.0
        else:
            raise ValueError(f"Unsupported input_scale: {self.input_scale}")

        scale = float(self.input_height) / float(source_height)

        resize_meta = ResizePadMeta(
            source_width=source_width,
            source_height=source_height,
            target_width=self.input_width,
            target_height=self.input_height,
            scale=scale,
            pad_x=float(pad_x),
            pad_y=float(pad_y),
        )

        return prepared.astype(self.input_dtype), resize_meta

    def _transform_to_frame_coordinates(
        self,
        keypoints_from_tf: np.ndarray,
        *,
        crop_box: CropBox,
        resize_meta: ResizePadMeta,
    ) -> np.ndarray:
        points = np.squeeze(keypoints_from_tf).astype(np.float32)
        if points.shape != (17, 3):
            raise ValueError(f"Unexpected keypoint shape from MoveNet: {points.shape}")

        ys = points[:, 0] * resize_meta.target_height
        xs = points[:, 1] * resize_meta.target_width
        ys = (ys - resize_meta.pad_y) / resize_meta.scale
        xs = (xs - resize_meta.pad_x) / resize_meta.scale
        ys = np.clip(ys, 0.0, max(resize_meta.source_height - 1, 0))
        xs = np.clip(xs, 0.0, max(resize_meta.source_width - 1, 0))

        left, top, _, _ = crop_box
        frame_points = np.stack(
            [
                ys + float(top),
                xs + float(left),
                points[:, 2],
            ],
            axis=1,
        )
        return frame_points


def build_feature_vector(
    keypoints_with_scores: np.ndarray,
    *,
    left_handed: bool = False,
    hold_state: FeatureHoldState | None = None,
) -> np.ndarray | None:
    """MoveNet 키포인트를 RNN 입력용 26차원 feature(13관절 x [y, x])로 변환한다."""
    keypoints = keypoints_with_scores.reshape(17, 3).copy()
    # 왼손잡이 분석 모드에서는 x축 좌표를 미러링해 우손 기준 feature 형태로 맞춘다.
    if left_handed:
        keypoints[:, 1] = 1.0 - keypoints[:, 1]

    # 모델 입력으로 사용하는 13개 관절만 고정 인덱스로 선택한다.
    feature_keypoints = keypoints[np.array(FEATURE_KEYPOINT_INDICES, dtype=np.int32)]
    coords = feature_keypoints[:, :2].astype(np.float32)
    confidences = feature_keypoints[:, 2]
    is_missing = confidences <= FEATURE_MISSING_CONFIDENCE_THRESHOLD

    # hold 상태가 없으면 기존 정책대로 결측 관절이 하나라도 있으면 프레임을 폐기한다.
    if hold_state is None:
        if np.any(is_missing):
            return None
        feature = coords.reshape(EXPECTED_FEATURE_LENGTH).astype(np.float32)
        return feature

    # hold 적용 경로: 현재 프레임 좌표와 직전 유효 좌표를 관절 단위로 병합한다.
    resolved_coords = np.zeros((FEATURE_KEYPOINT_COUNT, 2), dtype=np.float32)
    next_last_coords = hold_state.last_coords.copy()
    next_hold_ages = hold_state.hold_ages.copy()
    next_has_last = hold_state.has_last.copy()

    for joint_index in range(FEATURE_KEYPOINT_COUNT):
        if not is_missing[joint_index]:
            resolved_coords[joint_index] = coords[joint_index]
            next_last_coords[joint_index] = coords[joint_index]
            next_hold_ages[joint_index] = 0
            next_has_last[joint_index] = True
            continue

        can_hold = next_has_last[joint_index] and (
            next_hold_ages[joint_index] < FEATURE_HOLD_MAX_FRAMES
        )
        # 초기 결측(이력 없음) 또는 hold 만료는 신뢰할 수 없는 프레임으로 간주해 폐기한다.
        if not can_hold:
            return None

        resolved_coords[joint_index] = next_last_coords[joint_index]
        next_hold_ages[joint_index] += 1

    # 모든 관절이 유효하면 다음 프레임에서 재사용할 hold 상태를 갱신한다.
    hold_state.last_coords = next_last_coords
    hold_state.hold_ages = next_hold_ages
    hold_state.has_last = next_has_last

    feature = resolved_coords.reshape(EXPECTED_FEATURE_LENGTH).astype(np.float32)
    if feature.shape[0] != EXPECTED_FEATURE_LENGTH:
        return None

    return feature


class ServeDetector:
    def __init__(
        self,
        predictor: Callable[[np.ndarray], np.ndarray],
        *,
        window_size: int,
        threshold: float,
        cooldown_frames: int,
    ) -> None:
        if window_size <= 0:
            raise ValueError("window_size must be > 0")
        if cooldown_frames < 0:
            raise ValueError("cooldown_frames must be >= 0")

        self.predictor = predictor
        self.window_size = window_size
        self.threshold = threshold
        self.cooldown_frames = cooldown_frames

        self.features_pool: list[np.ndarray] = []
        self.valid_frame_count = 0
        self.window_count = 0
        self.max_serve_probability = 0.0
        self.last_serve_probability = 0.0
        self.frames_since_last_event = cooldown_frames
        self.serve_events: list[ServeEvent] = []

    def update(self, frame_id: int, feature_vector: np.ndarray | None) -> None:
        event_detected = False

        if feature_vector is not None:
            self.valid_frame_count += 1
            self.features_pool.append(feature_vector)

            if len(self.features_pool) == self.window_size:
                features_seq = np.asarray(self.features_pool, dtype=np.float32).reshape(
                    1, self.window_size, EXPECTED_FEATURE_LENGTH
                )
                probs = np.asarray(self.predictor(features_seq), dtype=np.float32).reshape(-1)
                if probs.size < CLASS_INDEX_SERVE + 1:
                    raise ValueError(
                        "RNN output must include serve index "
                        f"{CLASS_INDEX_SERVE}, got shape {probs.shape}"
                    )

                self.window_count += 1
                serve_prob = float(probs[CLASS_INDEX_SERVE])
                self.max_serve_probability = max(self.max_serve_probability, serve_prob)
                self.last_serve_probability = serve_prob

                if (
                    serve_prob >= self.threshold
                    and self.frames_since_last_event >= self.cooldown_frames
                ):
                    self.serve_events.append(
                        ServeEvent(frame_id=frame_id, serve_probability=serve_prob)
                    )
                    self.frames_since_last_event = 0
                    event_detected = True

                self.features_pool = self.features_pool[1:]

        if not event_detected:
            self.frames_since_last_event += 1

    def to_result(
        self,
        *,
        video_path: Path,
        frame_count: int,
        left_handed: bool,
        input_scale: str,
    ) -> dict[str, Any]:
        insufficient_data = self.valid_frame_count < self.window_size
        insufficient_reason = (
            f"valid_frame_count({self.valid_frame_count}) < window_size({self.window_size})"
            if insufficient_data
            else ""
        )

        serve_count = len(self.serve_events)
        serve_detected = (serve_count >= 1) and (not insufficient_data)

        return {
            "video_path": str(video_path),
            "serve_detected": serve_detected,
            "serve_count": serve_count,
            "serve_events": [
                {
                    "frame_id": event.frame_id,
                    "serve_probability": round(event.serve_probability, 6),
                }
                for event in self.serve_events
            ],
            "max_serve_probability": round(self.max_serve_probability, 6),
            "frame_count": frame_count,
            "valid_frame_count": self.valid_frame_count,
            "window_count": self.window_count,
            "window_size": self.window_size,
            "threshold": self.threshold,
            "cooldown_frames": self.cooldown_frames,
            "left_handed": left_handed,
            "input_scale": input_scale,
            "insufficient_data": insufficient_data,
            "insufficient_reason": insufficient_reason,
        }


def _build_predictor(model: Any) -> Callable[[np.ndarray], np.ndarray]:
    def predict(features_seq: np.ndarray) -> np.ndarray:
        output = model(features_seq, training=False)
        if hasattr(output, "numpy"):
            output = output.numpy()
        output_np = np.asarray(output, dtype=np.float32)
        if output_np.ndim == 2:
            output_np = output_np[0]
        return output_np

    return predict


def _warn_serve_clip_skip(*, index: int, event_frame_id: int, reason: str) -> None:
    logger.warning(
        "Skipped serve clip: index=%s event_frame_id=%s reason=%s",
        index,
        event_frame_id,
        reason,
    )


def _mark_clip_skipped(
    record: ServeClipRecord,
    *,
    index: int,
    reason: str,
) -> None:
    record.skipped_reason = reason
    _warn_serve_clip_skip(
        index=index,
        event_frame_id=record.event_frame_id,
        reason=record.skipped_reason,
    )


def _mark_all_clips_skipped(
    clip_records: list[ServeClipRecord],
    *,
    reason: str,
) -> None:
    for index, record in enumerate(clip_records, start=1):
        skip_reason = record.skipped_reason if record.skipped_reason else reason
        _mark_clip_skipped(record, index=index, reason=skip_reason)


def _build_serve_clip_records(
    serve_events: list[ServeEvent],
    *,
    frame_count: int,
    start_offset_frames: int = SERVE_CLIP_START_OFFSET_FRAMES,
    end_offset_frames: int = SERVE_CLIP_END_OFFSET_FRAMES,
) -> list[ServeClipRecord]:
    records: list[ServeClipRecord] = []
    for event in serve_events:
        start_raw = int(event.frame_id) - start_offset_frames
        end_raw = int(event.frame_id) + end_offset_frames
        clip_start = max(1, start_raw)
        clip_end = min(frame_count, end_raw)
        skipped_reason = ""
        if clip_start > clip_end:
            skipped_reason = (
                "invalid_range_after_clamp("
                f"start={clip_start}, end={clip_end}, frame_count={frame_count})"
            )
        records.append(
            ServeClipRecord(
                event_frame_id=int(event.frame_id),
                clip_start_frame=clip_start,
                clip_end_frame=clip_end,
                skipped_reason=skipped_reason,
            )
        )
    logger.info(
        "Serve clip records built: serve_event_count=%s clip_record_count=%s frame_count=%s",
        len(serve_events),
        len(records),
        frame_count,
    )
    return records


def _seek_to_frame_with_discard(*, cap: Any, start_frame: int) -> str | None:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        raise RuntimeError("OpenCV is not available.")

    target_index = max(int(start_frame) - 1, 0)
    seek_ok = cap.set(cv2.CAP_PROP_POS_FRAMES, float(target_index))
    if not seek_ok:
        return f"set_failed(target_index={target_index})"

    get_fn = getattr(cap, "get", None)
    if not callable(get_fn):
        logger.warning(
            "Seek fallback without position probe: start_frame=%s reason=no_cap_get",
            start_frame,
        )
        return None

    reported_position = get_fn(cv2.CAP_PROP_POS_FRAMES)
    if not np.isfinite(reported_position):
        logger.warning(
            "Seek fallback without finite position: start_frame=%s reported_position=%s",
            start_frame,
            reported_position,
        )
        return None

    current_index = max(int(round(float(reported_position))), 0)
    if current_index >= target_index:
        return None

    discard_count = target_index - current_index
    for discarded in range(discard_count):
        ret, _ = cap.read()
        if not ret:
            return (
                "discard_failed("
                f"discarded={discarded + 1}, required={discard_count}, "
                f"target_index={target_index})"
            )
    return None


def _write_single_serve_clip(
    *,
    cap: Any,
    serve_clips_dir: Path,
    index: int,
    record: ServeClipRecord,
    width: int,
    height: int,
    fps: float,
    crop_person: bool = False,
    crop_width: int = SERVE_CLIP_CROP_DEFAULT_WIDTH,
    crop_height: int = SERVE_CLIP_CROP_DEFAULT_HEIGHT,
    frame_person_boxes: list[CropBox | None] | None = None,
) -> None:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        raise RuntimeError("OpenCV is not available.")
    if record.skipped_reason:
        _warn_serve_clip_skip(
            index=index,
            event_frame_id=record.event_frame_id,
            reason=record.skipped_reason,
        )
        return

    start = int(record.clip_start_frame)
    end = int(record.clip_end_frame)
    expected_frames = max(end - start + 1, 0)
    output_path = serve_clips_dir / f"serve_{index}_{start}_{end}.mp4"
    seek_error = _seek_to_frame_with_discard(cap=cap, start_frame=start)
    if seek_error:
        _mark_clip_skipped(
            record,
            index=index,
            reason=f"failed_to_seek_start_frame({seek_error})",
        )
        return
    if crop_person and (crop_width <= 0 or crop_height <= 0):
        _mark_clip_skipped(
            record,
            index=index,
            reason=f"invalid_crop_size(crop_width={crop_width}, crop_height={crop_height})",
        )
        return

    output_width = crop_width if crop_person else width
    output_height = crop_height if crop_person else height

    writer = cv2.VideoWriter(
        str(output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (output_width, output_height),
    )
    if not writer.isOpened():
        writer.release()
        _mark_clip_skipped(record, index=index, reason=f"failed_to_open_writer:{output_path}")
        return

    written_frames = 0
    last_smoothed_crop_box: tuple[float, float, float, float] | None = None
    try:
        for frame_offset in range(expected_frames):
            ret, frame = cap.read()
            if not ret or frame is None:
                break

            if crop_person:
                frame_height, frame_width = frame.shape[:2]
                frame_index = start - 1 + frame_offset
                person_box: CropBox | None = None
                if frame_person_boxes is not None and 0 <= frame_index < len(frame_person_boxes):
                    person_box = frame_person_boxes[frame_index]

                raw_crop_box: tuple[float, float, float, float]
                if person_box is not None:
                    raw_x, raw_y, raw_w, raw_h = _calculate_person_crop_box(
                        person_box,
                        frame_width=frame_width,
                        frame_height=frame_height,
                    )
                    raw_crop_box = (
                        float(raw_x),
                        float(raw_y),
                        float(raw_w),
                        float(raw_h),
                    )
                elif last_smoothed_crop_box is not None:
                    raw_crop_box = last_smoothed_crop_box
                else:
                    fallback_height = max(frame_height, 1)
                    fallback_width = max(
                        1,
                        int(
                            round(
                                fallback_height
                                * SERVE_CLIP_ASPECT_WIDTH
                                / SERVE_CLIP_ASPECT_HEIGHT
                            )
                        ),
                    )
                    fallback_x = (frame_width - fallback_width) // 2
                    fallback_y = (frame_height - fallback_height) // 2
                    raw_crop_box = (
                        float(fallback_x),
                        float(fallback_y),
                        float(fallback_width),
                        float(fallback_height),
                    )

                if last_smoothed_crop_box is None:
                    smoothed_crop_box = raw_crop_box
                else:
                    alpha = SERVE_CLIP_CROP_EMA_ALPHA
                    prev_x, prev_y, prev_w, prev_h = last_smoothed_crop_box
                    raw_x, raw_y, raw_w, raw_h = raw_crop_box
                    smoothed_crop_box = (
                        (alpha * raw_x) + ((1.0 - alpha) * prev_x),
                        (alpha * raw_y) + ((1.0 - alpha) * prev_y),
                        max(1.0, (alpha * raw_w) + ((1.0 - alpha) * prev_w)),
                        max(1.0, (alpha * raw_h) + ((1.0 - alpha) * prev_h)),
                    )
                last_smoothed_crop_box = smoothed_crop_box

                smooth_x, smooth_y, smooth_w, smooth_h = smoothed_crop_box
                crop_x = int(round(smooth_x))
                crop_y = int(round(smooth_y))
                crop_w = max(1, int(round(smooth_w)))
                crop_h = max(1, int(round(smooth_h)))
                cropped = _extract_crop(frame, crop_x, crop_y, crop_w, crop_h)
                frame_to_write = cv2.resize(
                    cropped,
                    (crop_width, crop_height),
                    interpolation=cv2.INTER_LINEAR,
                )
            else:
                frame_to_write = frame

            writer.write(frame_to_write)
            written_frames += 1
    finally:
        writer.release()

    if written_frames != expected_frames:
        logger.warning(
            "Serve clip read range mismatch: "
            "index=%s event_frame_id=%s start_frame=%s end_frame=%s "
            "written_frames=%s expected_frames=%s status=FAILED",
            index,
            record.event_frame_id,
            start,
            end,
            written_frames,
            expected_frames,
        )
        output_path.unlink(missing_ok=True)
        _mark_clip_skipped(
            record,
            index=index,
            reason=(
                f"failed_to_read_full_range(written={written_frames}, expected={expected_frames})"
            ),
        )
        return

    record.clip_path = str(output_path.resolve())
    record.skipped_reason = ""
    logger.info(
        "Serve clip exported: index=%s event_frame_id=%s start_frame=%s end_frame=%s "
        "written_frames=%s expected_frames=%s status=SUCCEEDED clip_path=%s",
        index,
        record.event_frame_id,
        start,
        end,
        written_frames,
        expected_frames,
        record.clip_path,
    )


def _export_serve_clips(
    *,
    video_path: Path,
    serve_clips_dir: Path,
    clip_records: list[ServeClipRecord],
    crop_person: bool = False,
    crop_width: int = SERVE_CLIP_CROP_DEFAULT_WIDTH,
    crop_height: int = SERVE_CLIP_CROP_DEFAULT_HEIGHT,
    frame_person_boxes: list[CropBox | None] | None = None,
    analysis_id: str | None = None,
) -> list[ServeClipRecord]:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        raise RuntimeError("OpenCV is not available.")
    progress_logger = StageProgressLogger(
        stage="clip_export",
        analysis_id=analysis_id,
        total=len(clip_records),
    )
    progress_logger.start()
    if not clip_records:
        progress_logger.ok(processed=0, detail="clip_count=0")
        return []

    logger.info(
        "Serve clip export start: "
        "video_path=%s clip_count=%s crop_person=%s crop_width=%s crop_height=%s",
        video_path,
        len(clip_records),
        crop_person,
        crop_width,
        crop_height,
    )
    serve_clips_dir.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        cap.release()
        _mark_all_clips_skipped(
            clip_records,
            reason=f"failed_to_open_video:{video_path}",
        )
        progress_logger.ok(
            processed=len(clip_records),
            detail=(
                "exported_count=0 "
                f"skipped_count={len(clip_records)} "
                "reason=failed_to_open_video"
            ),
        )
        return clip_records

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = float(cap.get(cv2.CAP_PROP_FPS))
    if (not np.isfinite(fps)) or fps <= 0:
        fps = 30.0

    if width <= 0 or height <= 0:
        cap.release()
        _mark_all_clips_skipped(
            clip_records,
            reason=f"invalid_video_shape(width={width}, height={height})",
        )
        progress_logger.ok(
            processed=len(clip_records),
            detail=f"exported_count=0 skipped_count={len(clip_records)} reason=invalid_video_shape",
        )
        return clip_records

    try:
        for index, record in enumerate(clip_records, start=1):
            _write_single_serve_clip(
                cap=cap,
                serve_clips_dir=serve_clips_dir,
                index=index,
                record=record,
                width=width,
                height=height,
                fps=fps,
                crop_person=crop_person,
                crop_width=crop_width,
                crop_height=crop_height,
                frame_person_boxes=frame_person_boxes,
            )
            progress_logger.progress(index)
    finally:
        cap.release()

    exported_count = sum(1 for record in clip_records if record.clip_path)
    skipped_count = sum(1 for record in clip_records if record.skipped_reason)
    logger.info(
        "Serve clip export completed: "
        "video_path=%s clip_count=%s exported_count=%s skipped_count=%s",
        video_path,
        len(clip_records),
        exported_count,
        skipped_count,
    )
    progress_logger.ok(
        processed=len(clip_records),
        detail=f"exported_count={exported_count} skipped_count={skipped_count}",
    )
    return clip_records


def _collect_serve_clips(
    *,
    video_path: Path,
    serve_events: list[ServeEvent],
    frame_count: int,
    serve_clips_dir: Path | None,
    crop_person: bool = False,
    crop_width: int = SERVE_CLIP_CROP_DEFAULT_WIDTH,
    crop_height: int = SERVE_CLIP_CROP_DEFAULT_HEIGHT,
    frame_person_boxes: list[CropBox | None] | None = None,
    analysis_id: str | None = None,
) -> list[dict[str, Any]]:
    if serve_clips_dir is None:
        return []
    clip_records = _build_serve_clip_records(serve_events, frame_count=frame_count)
    exported_records = _export_serve_clips(
        video_path=video_path,
        serve_clips_dir=serve_clips_dir,
        clip_records=clip_records,
        crop_person=crop_person,
        crop_width=crop_width,
        crop_height=crop_height,
        frame_person_boxes=frame_person_boxes,
        analysis_id=analysis_id,
    )
    return [record.to_result_dict() for record in exported_records]


def _draw_keypoints(
    frame: np.ndarray, keypoints_pixels: np.ndarray, confidence_threshold: float = 0.01
) -> None:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        return
    for ky, kx, kp_conf in keypoints_pixels:
        if kp_conf > confidence_threshold:
            cv2.circle(frame, (int(kx), int(ky)), 3, (0, 255, 0), -1)


def _draw_edges(
    frame: np.ndarray, keypoints_pixels: np.ndarray, confidence_threshold: float = 0.01
) -> None:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        return
    for (p1, p2), color in MoveNetPoseExtractor.EDGES.items():
        y1, x1, c1 = keypoints_pixels[p1]
        y2, x2, c2 = keypoints_pixels[p2]
        if c1 > confidence_threshold and c2 > confidence_threshold:
            cv2.line(
                frame,
                (int(x1), int(y1)),
                (int(x2), int(y2)),
                MoveNetPoseExtractor.COLORS[color],
                2,
            )


def _draw_box(
    frame: np.ndarray,
    box: CropBox | None,
    *,
    color: tuple[int, int, int],
    label: str,
) -> None:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        return
    if box is None:
        return
    left, top, right, bottom = box
    top_left = (left, top)
    bottom_right = (right, bottom)
    cv2.rectangle(frame, top_left, bottom_right, color, 2)
    cv2.putText(
        frame,
        label,
        (left, max(15, top - 8)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        color,
        2,
    )


def _draw_debug_overlay(
    frame: np.ndarray,
    frame_id: int,
    detector: ServeDetector,
    *,
    yolo_mode: str,
    yolo_box: CropBox | None,
    pose_crop_box: CropBox | None,
    box_status: str,
) -> None:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        return
    is_event = bool(detector.serve_events and detector.serve_events[-1].frame_id == frame_id)
    event_color = (0, 255, 0) if is_event else (0, 0, 255)

    cv2.putText(
        frame, f"Frame: {frame_id}", (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2
    )
    cv2.putText(
        frame,
        f"ServeProb(last): {detector.last_serve_probability:.4f}",
        (20, 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 165, 255),
        2,
    )
    cv2.putText(
        frame,
        f"ServeCount: {len(detector.serve_events)}",
        (20, 90),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        event_color,
        2,
    )
    cv2.putText(
        frame,
        f"ValidFrames: {detector.valid_frame_count} / Window: {detector.window_size}",
        (20, 120),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 165, 255),
        2,
    )
    cv2.putText(
        frame,
        f"YOLO mode: {yolo_mode}",
        (20, 150),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 165, 255) if yolo_mode != "miss" else (0, 0, 255),
        2,
    )
    _draw_box(frame, yolo_box, color=(0, 255, 255), label="yolo_person")
    _draw_box(frame, pose_crop_box, color=(255, 200, 0), label="pose_source_box")
    cv2.putText(
        frame,
        f"BBox: {box_status}",
        (20, 180),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 200, 0),
        2,
    )

    if is_event:
        cv2.putText(
            frame,
            "SERVE EVENT",
            (20, 210),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            event_color,
            2,
        )


def _zoom_keypoints_to_crop_canvas(
    keypoints_pixels_frame: np.ndarray,
    *,
    crop_box: CropBox,
    canvas_width: int,
    canvas_height: int,
) -> np.ndarray:
    left, top, right, bottom = crop_box
    crop_width = max(right - left, 1)
    crop_height = max(bottom - top, 1)

    zoomed = keypoints_pixels_frame.astype(np.float32).copy()
    zoomed[:, 1] = ((zoomed[:, 1] - float(left)) / float(crop_width)) * float(canvas_width)
    zoomed[:, 0] = ((zoomed[:, 0] - float(top)) / float(crop_height)) * float(canvas_height)
    zoomed[:, 1] = np.clip(zoomed[:, 1], 0.0, float(max(canvas_width - 1, 0)))
    zoomed[:, 0] = np.clip(zoomed[:, 0], 0.0, float(max(canvas_height - 1, 0)))
    return zoomed


def _render_pose_crop_debug_frame(
    frame: np.ndarray,
    *,
    frame_id: int,
    detector: ServeDetector,
    pose_crop_box: CropBox | None,
    keypoints_pixels_frame: np.ndarray | None,
    yolo_mode: str,
    box_status: str,
) -> np.ndarray:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        return frame.copy()

    frame_height, frame_width = frame.shape[:2]
    canvas = np.zeros_like(frame)
    has_pose_crop = False

    if pose_crop_box is not None:
        crop_box = _sanitize_crop_box(
            pose_crop_box,
            frame_width=frame_width,
            frame_height=frame_height,
        )
        left, top, right, bottom = crop_box
        crop = frame[top:bottom, left:right]
        if crop.size > 0:
            has_pose_crop = True
            canvas = cv2.resize(crop, (frame_width, frame_height), interpolation=cv2.INTER_LINEAR)
            if keypoints_pixels_frame is not None:
                zoomed_keypoints = _zoom_keypoints_to_crop_canvas(
                    keypoints_pixels_frame,
                    crop_box=crop_box,
                    canvas_width=frame_width,
                    canvas_height=frame_height,
                )
                _draw_edges(canvas, zoomed_keypoints)
                _draw_keypoints(canvas, zoomed_keypoints)
            cv2.putText(
                canvas,
                "Zoom: pose_source_box",
                (20, frame_height - 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 200, 0),
                2,
            )

    if not has_pose_crop:
        cv2.putText(
            canvas,
            "YOLO miss (no pose crop)",
            (20, max(frame_height // 2, 40)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (0, 0, 255),
            2,
        )

    _draw_debug_overlay(
        canvas,
        frame_id,
        detector,
        yolo_mode=yolo_mode,
        yolo_box=None,
        pose_crop_box=None,
        box_status=box_status,
    )
    return canvas


def _create_debug_writer(cap: Any, output_path: Path) -> Any:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        raise RuntimeError("OpenCV is not available.")

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = float(cap.get(cv2.CAP_PROP_FPS))
    if (not np.isfinite(fps)) or fps <= 0:
        fps = 30.0

    output_path.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(
        str(output_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height)
    )
    if not writer.isOpened():
        raise RuntimeError(f"Failed to open debug video writer: {output_path}")
    return writer


def _load_rnn_model(rnn_path: Path) -> Any:
    if tf is None:  # pragma: no cover - guarded by dependency check.
        raise RuntimeError("TensorFlow is not available.")

    try:
        return tf.keras.models.load_model(str(rnn_path), compile=False)
    except TypeError as exc:
        message = str(exc)
        if "GRU" not in message or "time_major" not in message:
            raise

        class CompatibleGRU(tf.keras.layers.GRU):
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                kwargs.pop("time_major", None)
                super().__init__(*args, **kwargs)

        logger.info(
            "Applying GRU compatibility loader for legacy model config "
            "(removed `time_major` argument)."
        )
        return tf.keras.models.load_model(
            str(rnn_path), compile=False, custom_objects={"GRU": CompatibleGRU}
        )


def parse_args() -> argparse.Namespace:
    base_dir = Path(__file__).resolve().parent
    ai_dir = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Detect tennis serve events from a video.")
    parser.add_argument("--video", required=True, help="Path to input video file.")
    parser.add_argument(
        "--yolo",
        default=str((ai_dir / "weights" / "yolo11n.onnx").resolve()),
        help="Path to YOLO ONNX model used for person detection.",
    )
    parser.add_argument(
        "--movenet",
        default=str(base_dir / "movenet.tflite"),
        help="Path to MoveNet TFLite model.",
    )
    parser.add_argument(
        "--rnn",
        default=str(base_dir / "tennis_rnn.h5"),
        help="Path to tennis RNN model (.h5).",
    )
    parser.add_argument(
        "--json-out",
        default=str(base_dir / "serve_result.json"),
        help="Path to output JSON result.",
    )
    parser.add_argument(
        "--window-size", type=int, default=30, help="Number of valid frames per RNN window."
    )
    parser.add_argument(
        "--threshold", type=float, default=0.98, help="Serve probability threshold."
    )
    parser.add_argument(
        "--cooldown-frames",
        type=int,
        default=60,
        help="Minimum frames between serve events.",
    )
    parser.add_argument(
        "--left-handed",
        action="store_true",
        help="Mirror x-coordinate for left-handed player.",
    )
    parser.add_argument(
        "--input-scale",
        choices=("auto", "0_255", "0_1"),
        default="auto",
        help="MoveNet input scaling mode.",
    )
    parser.add_argument(
        "--debug-video-out",
        default="",
        help="Optional output path for debug overlay video (.mp4).",
    )
    parser.add_argument(
        "--debug-crop-video-out",
        default="",
        help="Optional output path for zoomed pose-crop debug video (.mp4).",
    )
    parser.add_argument(
        "--serve-clips-dir",
        default="",
        help="Optional output directory for per-serve clips.",
    )
    parser.add_argument(
        "--crop-person",
        action="store_true",
        help="Enable person-centered 9:20 crop when exporting serve clips.",
    )
    parser.add_argument(
        "--crop-width",
        type=int,
        default=SERVE_CLIP_CROP_DEFAULT_WIDTH,
        help="Output width for cropped serve clips.",
    )
    parser.add_argument(
        "--crop-height",
        type=int,
        default=SERVE_CLIP_CROP_DEFAULT_HEIGHT,
        help="Output height for cropped serve clips.",
    )
    parser.add_argument(
        "--target-seed-frame-time-ms",
        type=float,
        default=None,
        help="Optional seed frame timestamp(ms) for selected-player tracking.",
    )
    parser.add_argument(
        "--target-seed-bbox-x",
        type=float,
        default=None,
        help="Optional seed bbox left-top x(pixel) for selected-player tracking.",
    )
    parser.add_argument(
        "--target-seed-bbox-y",
        type=float,
        default=None,
        help="Optional seed bbox left-top y(pixel) for selected-player tracking.",
    )
    parser.add_argument(
        "--target-seed-bbox-width",
        type=float,
        default=None,
        help="Optional seed bbox width(pixel) for selected-player tracking.",
    )
    parser.add_argument(
        "--target-seed-bbox-height",
        type=float,
        default=None,
        help="Optional seed bbox height(pixel) for selected-player tracking.",
    )
    parser.add_argument(
        "--target-seed-player-id",
        default="",
        help="Optional selected player identifier for logging/debug.",
    )
    parser.add_argument(
        "--analysis-id",
        default="",
        help="Optional analysis identifier used for detect_serve progress logs.",
    )
    return parser.parse_args()


def _resolve_paths_and_outputs(args: argparse.Namespace) -> DetectionPaths:
    debug_video_out = Path(args.debug_video_out).resolve() if args.debug_video_out else None
    debug_crop_video_out = (
        Path(args.debug_crop_video_out).resolve() if args.debug_crop_video_out else None
    )
    if debug_video_out is not None and debug_crop_video_out is None:
        suffix = debug_video_out.suffix if debug_video_out.suffix else ".mp4"
        debug_crop_video_out = debug_video_out.with_name(
            f"{debug_video_out.stem}_pose_crop{suffix}"
        )
    return DetectionPaths(
        video_path=Path(args.video).resolve(),
        yolo_path=Path(args.yolo).resolve(),
        movenet_path=Path(args.movenet).resolve(),
        rnn_path=Path(args.rnn).resolve(),
        json_out=Path(args.json_out).resolve(),
        serve_clips_dir=Path(args.serve_clips_dir).resolve() if args.serve_clips_dir else None,
        debug_video_out=debug_video_out,
        debug_crop_video_out=debug_crop_video_out,
    )


def _validate_required_files(paths: DetectionPaths) -> None:
    if not paths.video_path.exists():
        raise FileNotFoundError(f"Video file not found: {paths.video_path}")
    if not paths.yolo_path.exists():
        raise FileNotFoundError(f"YOLO model not found: {paths.yolo_path}")
    if not paths.movenet_path.exists():
        raise FileNotFoundError(f"MoveNet model not found: {paths.movenet_path}")
    if not paths.rnn_path.exists():
        raise FileNotFoundError(f"RNN model not found: {paths.rnn_path}")


def _init_runtime_components(
    *,
    paths: DetectionPaths,
    args: argparse.Namespace,
) -> DetectionRuntime:
    if tf is None or cv2 is None or ort is None:  # pragma: no cover - guarded by dependency check.
        raise RuntimeError("Required runtime dependencies are missing.")

    model = _load_rnn_model(paths.rnn_path)
    yolo_detector = YoloPersonDetector(paths.yolo_path)
    detector = ServeDetector(
        _build_predictor(model),
        window_size=args.window_size,
        threshold=args.threshold,
        cooldown_frames=args.cooldown_frames,
    )

    cap = cv2.VideoCapture(str(paths.video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {paths.video_path}")

    debug_writer = (
        _create_debug_writer(cap, paths.debug_video_out) if paths.debug_video_out else None
    )
    debug_crop_writer = (
        _create_debug_writer(cap, paths.debug_crop_video_out)
        if paths.debug_crop_video_out
        else None
    )
    return DetectionRuntime(
        detector=detector,
        yolo_detector=yolo_detector,
        cap=cap,
        debug_writer=debug_writer,
        debug_crop_writer=debug_crop_writer,
    )


def _process_single_frame(
    frame: np.ndarray,
    *,
    frame_id: int,
    yolo_detector: YoloPersonDetector,
    detector: ServeDetector,
    tracking_state: TrackingState,
    counters: DetectionCounters,
    movenet_path: Path,
    input_scale: str,
    left_handed: bool,
    forced_person_box: CropBox | None = None,
) -> FrameStepOutput:
    if tracking_state.extractor is None:
        tracking_state.extractor = MoveNetPoseExtractor(
            model_path=movenet_path,
            input_scale=input_scale,
        )
    extractor = tracking_state.extractor
    if extractor is None:  # pragma: no cover - guarded by initialization above.
        raise RuntimeError("MoveNet extractor initialization failed.")

    selected_person_box: CropBox | None
    yolo_mode: str
    if forced_person_box is not None:
        selected_person_box = _sanitize_crop_box(
            forced_person_box,
            frame_width=frame.shape[1],
            frame_height=frame.shape[0],
        )
        yolo_mode = "seed_forced"
    else:
        selected_person_box, yolo_mode = _select_person_box_with_fallback(
            frame,
            detect_person=yolo_detector.detect,
            last_person_box=tracking_state.last_person_box,
        )
    pose_crop_box: CropBox | None = None
    feature_vector: np.ndarray | None = None
    debug_keypoints: np.ndarray | None = None
    box_status = "miss"
    frame_height, frame_width = frame.shape[:2]

    if selected_person_box is not None and forced_person_box is None:
        counters.yolo_detected_frames += 1
        is_valid_box, reject_reason = _is_candidate_bbox_valid(
            selected_person_box,
            frame_width=frame_width,
            frame_height=frame_height,
            last_good_box=tracking_state.last_good_yolo_box,
            target_width=extractor.input_width,
            target_height=extractor.input_height,
        )
        if is_valid_box:
            pose_crop_box = selected_person_box
            tracking_state.last_person_box = selected_person_box
            box_status = "candidate"
        else:
            counters.bbox_rejected_frames += 1
            box_status = f"rejected:{reject_reason}"
    elif selected_person_box is None and forced_person_box is None:
        counters.yolo_missed_frames += 1
    elif selected_person_box is not None and forced_person_box is not None:
        is_valid_seed_box, reject_reason = _is_candidate_bbox_valid(
            selected_person_box,
            frame_width=frame_width,
            frame_height=frame_height,
            last_good_box=None,
            target_width=extractor.input_width,
            target_height=extractor.input_height,
        )
        if is_valid_seed_box:
            pose_crop_box = selected_person_box
            box_status = "seed_forced"
        else:
            counters.bbox_rejected_frames += 1
            box_status = f"seed_rejected:{reject_reason}"

    if (
        forced_person_box is None
        and pose_crop_box is None
        and tracking_state.last_good_yolo_box is not None
        and tracking_state.hold_remaining > 0
    ):
        pose_crop_box = tracking_state.last_good_yolo_box
        tracking_state.hold_remaining -= 1
        counters.hold_used_frames += 1
        box_status = f"hold:{tracking_state.hold_remaining}"

    if pose_crop_box is not None:
        is_valid_torso = False
        try:
            extractor.extract(frame, crop_box=pose_crop_box)
            extractor.discard(EXCLUDED_KEYPOINTS)
            debug_keypoints = extractor.keypoints_pixels_frame
            is_valid_torso = _is_torso_pose_valid(extractor.keypoints_with_scores)
        except ValueError as exc:
            if not _is_recoverable_pose_input_error(exc):
                raise
            reason = str(exc).strip()
            box_status = (
                f"seed_extract_skip:{reason}"
                if forced_person_box is not None
                else f"extract_skip:{reason}"
            )
            pose_crop_box = None
            debug_keypoints = None
            counters.pose_rejected_frames += 1
            logger.warning(
                "Recoverable pose-extract skip: frame_id=%s forced_seed=%s reason=%s "
                "box_status=%s",
                frame_id,
                forced_person_box is not None,
                reason,
                box_status,
            )

        if pose_crop_box is not None and (
            forced_person_box is None
            and box_status == "candidate"
            and not is_valid_torso
        ):
            box_status = "pose_reject"
            pose_crop_box = None
            debug_keypoints = None

            if tracking_state.last_good_yolo_box is not None and tracking_state.hold_remaining > 0:
                pose_crop_box = tracking_state.last_good_yolo_box
                tracking_state.hold_remaining -= 1
                counters.hold_used_frames += 1
                box_status = f"pose_reject->hold:{tracking_state.hold_remaining}"
                try:
                    extractor.extract(frame, crop_box=pose_crop_box)
                    extractor.discard(EXCLUDED_KEYPOINTS)
                    debug_keypoints = extractor.keypoints_pixels_frame
                    is_valid_torso = _is_torso_pose_valid(extractor.keypoints_with_scores)
                except ValueError as exc:
                    if not _is_recoverable_pose_input_error(exc):
                        raise
                    reason = str(exc).strip()
                    box_status = f"extract_skip:{reason}"
                    pose_crop_box = None
                    debug_keypoints = None
                    is_valid_torso = False
                    counters.pose_rejected_frames += 1
                    logger.warning(
                        "Recoverable pose-extract skip: frame_id=%s forced_seed=%s "
                        "reason=%s box_status=%s",
                        frame_id,
                        False,
                        reason,
                        box_status,
                    )

        if pose_crop_box is not None and is_valid_torso:
            if forced_person_box is None and box_status == "candidate":
                tracking_state.last_good_yolo_box = selected_person_box
                tracking_state.hold_remaining = BBOX_HOLD_FRAMES
            feature_vector = build_feature_vector(
                extractor.keypoints_with_scores,
                left_handed=left_handed,
                hold_state=tracking_state.feature_hold_state,
            )
        elif pose_crop_box is not None and not is_valid_torso:
            if forced_person_box is None:
                box_status = "hold_pose_invalid"
                pose_crop_box = None
                debug_keypoints = None
            else:
                box_status = "seed_pose_invalid"

    if box_status in {"pose_reject", "hold_pose_invalid"}:
        counters.pose_rejected_frames += 1

    clip_person_box = selected_person_box if forced_person_box is not None else pose_crop_box
    detector.update(frame_id=frame_id, feature_vector=feature_vector)
    return FrameStepOutput(
        feature_vector=feature_vector,
        selected_person_box=selected_person_box,
        pose_crop_box=pose_crop_box,
        clip_person_box=clip_person_box,
        debug_keypoints=debug_keypoints,
        yolo_mode=yolo_mode,
        box_status=box_status,
    )


def _write_debug_outputs(
    frame: np.ndarray,
    *,
    frame_id: int,
    detector: ServeDetector,
    output: FrameStepOutput,
    debug_writer: Any | None,
    debug_crop_writer: Any | None,
) -> None:
    if debug_writer is not None:
        debug_frame = frame.copy()
        if output.debug_keypoints is not None:
            _draw_edges(debug_frame, output.debug_keypoints)
            _draw_keypoints(debug_frame, output.debug_keypoints)
        _draw_debug_overlay(
            debug_frame,
            frame_id,
            detector,
            yolo_mode=output.yolo_mode,
            yolo_box=output.selected_person_box,
            pose_crop_box=output.pose_crop_box,
            box_status=output.box_status,
        )
        debug_writer.write(debug_frame)

    if debug_crop_writer is not None:
        crop_debug_frame = _render_pose_crop_debug_frame(
            frame,
            frame_id=frame_id,
            detector=detector,
            pose_crop_box=output.pose_crop_box,
            keypoints_pixels_frame=output.debug_keypoints,
            yolo_mode=output.yolo_mode,
            box_status=output.box_status,
        )
        debug_crop_writer.write(crop_debug_frame)


def _build_final_result(
    *,
    detector: ServeDetector,
    paths: DetectionPaths,
    counters: DetectionCounters,
    left_handed: bool,
    input_scale: str,
    crop_person: bool,
    crop_width: int,
    crop_height: int,
    frame_person_boxes: list[CropBox | None],
    tracking_mode: str,
    tracking_seed: dict[str, Any] | None,
    tracked_player_boxes: list[CropBox | None],
    analysis_id: str | None,
) -> dict[str, Any]:
    result = detector.to_result(
        video_path=paths.video_path,
        frame_count=counters.frame_count,
        left_handed=left_handed,
        input_scale=input_scale,
    )

    if counters.frame_count == 0:
        result["insufficient_reason"] = "No readable frames found in video."

    result["yolo_model_path"] = str(paths.yolo_path)
    result["yolo_detected_frames"] = counters.yolo_detected_frames
    result["yolo_missed_frames"] = counters.yolo_missed_frames
    result["bbox_rejected_frames"] = counters.bbox_rejected_frames
    result["hold_used_frames"] = counters.hold_used_frames
    result["pose_rejected_frames"] = counters.pose_rejected_frames
    result["debug_video_out"] = str(paths.debug_video_out) if paths.debug_video_out else ""
    result["debug_crop_video_out"] = (
        str(paths.debug_crop_video_out) if paths.debug_crop_video_out else ""
    )
    result["serve_clips"] = _collect_serve_clips(
        video_path=paths.video_path,
        serve_events=detector.serve_events,
        frame_count=counters.frame_count,
        serve_clips_dir=paths.serve_clips_dir,
        crop_person=crop_person,
        crop_width=crop_width,
        crop_height=crop_height,
        frame_person_boxes=frame_person_boxes,
        analysis_id=analysis_id,
    )
    result["tracking_mode"] = tracking_mode
    result["tracking_seed"] = tracking_seed
    result["tracked_player_boxes"] = _serialize_tracked_player_boxes(tracked_player_boxes)
    return result


def run_detection(args: argparse.Namespace) -> dict[str, Any]:
    analysis_id = _coerce_analysis_id(getattr(args, "analysis_id", None))
    e2e_progress = StageProgressLogger(
        stage="run_detection_e2e",
        analysis_id=analysis_id,
        total=1,
    )
    e2e_progress.start()
    logger.info(
        "Serve detection start: "
        "analysis_id=%s video=%s yolo=%s movenet=%s rnn=%s crop_person=%s "
        "crop_width=%s crop_height=%s",
        analysis_id or "-",
        args.video,
        args.yolo,
        args.movenet,
        args.rnn,
        bool(getattr(args, "crop_person", False)),
        int(getattr(args, "crop_width", SERVE_CLIP_CROP_DEFAULT_WIDTH)),
        int(getattr(args, "crop_height", SERVE_CLIP_CROP_DEFAULT_HEIGHT)),
    )
    try:
        _require_runtime_dependencies()
        paths = _resolve_paths_and_outputs(args)
        _validate_required_files(paths)
        runtime = _init_runtime_components(paths=paths, args=args)
        counters = DetectionCounters()
        tracking_state = TrackingState()
        frame_person_boxes: list[CropBox | None] = []
        tracked_player_boxes: list[CropBox | None] = []
        tracking_mode = "legacy_fallback"
        tracking_seed: dict[str, Any] | None = None
        crop_person = bool(getattr(args, "crop_person", False))
        crop_width = int(getattr(args, "crop_width", SERVE_CLIP_CROP_DEFAULT_WIDTH))
        crop_height = int(getattr(args, "crop_height", SERVE_CLIP_CROP_DEFAULT_HEIGHT))
        seed_request = _build_seed_tracking_request(args)
        debug_enabled = runtime.debug_writer is not None or runtime.debug_crop_writer is not None

        try:
            if seed_request is not None:
                fps = 0.0
                if cv2 is not None and hasattr(runtime.cap, "get"):
                    try:
                        fps = float(runtime.cap.get(cv2.CAP_PROP_FPS))
                    except Exception:
                        fps = 0.0

                pass1_progress = StageProgressLogger(
                    stage="pass1_collect",
                    analysis_id=analysis_id,
                    total=_estimate_video_frame_count(runtime.cap),
                )
                pass1_progress.start()
                frame_candidates, pass1_frame_count = _collect_pass1_candidates(
                    cap=runtime.cap,
                    detect_person=runtime.yolo_detector.detect,
                    progress_logger=pass1_progress,
                )
                pass1_progress.ok(
                    processed=pass1_frame_count,
                    detail=f"frame_count={pass1_frame_count}",
                )
                runtime.cap.release()
                runtime.cap = cv2.VideoCapture(str(paths.video_path))
                if not runtime.cap.isOpened():
                    raise RuntimeError(f"Failed to reopen video for pass2: {paths.video_path}")

                seed_link_progress = StageProgressLogger(
                    stage="seed_match_link",
                    analysis_id=analysis_id,
                    total=1,
                )
                seed_link_progress.start()
                resolved_seed_frame_id = _resolve_seed_frame_id(
                    frame_time_ms=seed_request.frame_time_ms,
                    fps=fps,
                    frame_count=pass1_frame_count,
                )
                seed_match = _select_seed_match(
                    frame_candidates=frame_candidates,
                    requested_seed_box=seed_request.bbox,
                    resolved_seed_frame_id=resolved_seed_frame_id,
                )
                if seed_match.frame_id is not None and seed_match.box is not None:
                    tracking_mode = "seed_two_pass"
                    tracked_player_boxes = _link_seed_track_boxes(
                        frame_candidates=frame_candidates,
                        seed_frame_id=seed_match.frame_id,
                        seed_box=seed_match.box,
                    )
                else:
                    tracking_mode = "legacy_fallback"
                    tracked_player_boxes = [None] * pass1_frame_count

                tracking_seed = {
                    "requested_frame_time_ms": float(seed_request.frame_time_ms),
                    "requested_player_id": seed_request.player_id,
                    "requested_bbox": _box_to_result_dict(seed_request.bbox),
                    "resolved_seed_frame_id": int(resolved_seed_frame_id),
                    "matched_seed_frame_id": seed_match.frame_id,
                    "matched_seed_bbox": _box_to_result_dict(seed_match.box),
                    "matched_iou": float(seed_match.matched_iou),
                    "match_strategy": seed_match.match_strategy,
                }
                logger.info(
                    "Seed tracking pass1 completed: mode=%s frame_count=%s resolved_seed_frame=%s "
                    "matched_seed_frame=%s strategy=%s iou=%.4f",
                    tracking_mode,
                    pass1_frame_count,
                    resolved_seed_frame_id,
                    seed_match.frame_id,
                    seed_match.match_strategy,
                    seed_match.matched_iou,
                )
                seed_link_progress.ok(
                    processed=1,
                    detail=(
                        f"tracking_mode={tracking_mode} "
                        f"resolved_seed_frame_id={resolved_seed_frame_id} "
                        f"matched_seed_frame_id={seed_match.frame_id} "
                        f"match_strategy={seed_match.match_strategy} "
                        f"matched_iou={seed_match.matched_iou:.4f}"
                    ),
                )
                frame_candidates.clear()

            pass2_total_frames = (
                len(tracked_player_boxes)
                if tracking_mode == "seed_two_pass"
                else _estimate_video_frame_count(runtime.cap)
            )
            pass2_progress = StageProgressLogger(
                stage="pass2_process",
                analysis_id=analysis_id,
                total=pass2_total_frames,
            )
            pass2_progress.start()
            while runtime.cap.isOpened():
                ret, frame = runtime.cap.read()
                if not ret:
                    break

                counters.frame_count += 1
                forced_person_box: CropBox | None = None
                if tracking_mode == "seed_two_pass":
                    if counters.frame_count <= len(tracked_player_boxes):
                        forced_person_box = tracked_player_boxes[counters.frame_count - 1]
                    if forced_person_box is None:
                        frame_person_boxes.append(None)
                        runtime.detector.update(frame_id=counters.frame_count, feature_vector=None)
                        if debug_enabled:
                            _write_debug_outputs(
                                frame,
                                frame_id=counters.frame_count,
                                detector=runtime.detector,
                                output=FrameStepOutput(
                                    feature_vector=None,
                                    selected_person_box=None,
                                    pose_crop_box=None,
                                    clip_person_box=None,
                                    debug_keypoints=None,
                                    yolo_mode="seed_null",
                                    box_status="seed_null",
                                ),
                                debug_writer=runtime.debug_writer,
                                debug_crop_writer=runtime.debug_crop_writer,
                            )
                        pass2_progress.progress(counters.frame_count)
                        continue

                frame_output = _process_single_frame(
                    frame,
                    frame_id=counters.frame_count,
                    yolo_detector=runtime.yolo_detector,
                    detector=runtime.detector,
                    tracking_state=tracking_state,
                    counters=counters,
                    movenet_path=paths.movenet_path,
                    input_scale=args.input_scale,
                    left_handed=args.left_handed,
                    forced_person_box=forced_person_box,
                )
                frame_person_boxes.append(frame_output.clip_person_box)
                if debug_enabled:
                    _write_debug_outputs(
                        frame,
                        frame_id=counters.frame_count,
                        detector=runtime.detector,
                        output=frame_output,
                        debug_writer=runtime.debug_writer,
                        debug_crop_writer=runtime.debug_crop_writer,
                    )
                pass2_progress.progress(counters.frame_count)
            pass2_progress.ok(processed=counters.frame_count)
        finally:
            runtime.cap.release()
            if runtime.debug_writer is not None:
                runtime.debug_writer.release()
            if runtime.debug_crop_writer is not None:
                runtime.debug_crop_writer.release()

        if tracking_mode != "seed_two_pass":
            tracked_player_boxes = frame_person_boxes
        else:
            if len(tracked_player_boxes) < counters.frame_count:
                tracked_player_boxes.extend(
                    [None] * (counters.frame_count - len(tracked_player_boxes))
                )
            elif len(tracked_player_boxes) > counters.frame_count:
                tracked_player_boxes = tracked_player_boxes[: counters.frame_count]
            counters.yolo_detected_frames = sum(
                1 for box in tracked_player_boxes if box is not None
            )
            counters.yolo_missed_frames = max(
                0,
                counters.frame_count - counters.yolo_detected_frames,
            )

        result = _build_final_result(
            detector=runtime.detector,
            paths=paths,
            counters=counters,
            left_handed=args.left_handed,
            input_scale=args.input_scale,
            crop_person=crop_person,
            crop_width=crop_width,
            crop_height=crop_height,
            frame_person_boxes=frame_person_boxes,
            tracking_mode=tracking_mode,
            tracking_seed=tracking_seed,
            tracked_player_boxes=tracked_player_boxes,
            analysis_id=analysis_id,
        )
        json_write_progress = StageProgressLogger(
            stage="json_write",
            analysis_id=analysis_id,
            total=1,
        )
        json_write_progress.start()
        paths.json_out.parent.mkdir(parents=True, exist_ok=True)
        paths.json_out.write_text(
            json.dumps(result, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        json_write_progress.ok(processed=1, detail=f"json_out={paths.json_out}")
        logger.info(
            "Serve detection completed: "
            "analysis_id=%s video_path=%s frame_count=%s valid_frame_count=%s serve_count=%s "
            "serve_detected=%s json_out=%s",
            analysis_id or "-",
            paths.video_path,
            result.get("frame_count", 0),
            result.get("valid_frame_count", 0),
            result.get("serve_count", 0),
            result.get("serve_detected", False),
            paths.json_out,
        )
        e2e_progress.ok(
            processed=1,
            detail=(
                f"frame_count={result.get('frame_count', 0)} "
                f"serve_count={result.get('serve_count', 0)} "
                f"tracking_mode={tracking_mode}"
            ),
        )
        return result
    except Exception as exc:
        _log_detect_stage(
            stage="run_detection_e2e",
            status="error",
            analysis_id=analysis_id,
            stage_started_at=e2e_progress.started_at,
            progress_pct="-",
            processed="-",
            total="-",
            detail=f"error_type={type(exc).__name__}",
        )
        raise


def _print_summary(result: dict[str, Any], json_out: Path) -> None:
    logger.info("serve_detected=%s", result["serve_detected"])
    logger.info(
        "serve_count=%s, max_serve_probability=%.6f",
        result["serve_count"],
        result["max_serve_probability"],
    )
    logger.info(
        (
            "frame_count=%s, valid_frame_count=%s, "
            "window_count=%s"
        ),
        result["frame_count"],
        result["valid_frame_count"],
        result["window_count"],
    )
    logger.info(
        "yolo_detected_frames=%s, yolo_missed_frames=%s",
        result.get("yolo_detected_frames", 0),
        result.get("yolo_missed_frames", 0),
    )
    logger.info(
        "bbox_rejected_frames=%s, hold_used_frames=%s, pose_rejected_frames=%s",
        result.get("bbox_rejected_frames", 0),
        result.get("hold_used_frames", 0),
        result.get("pose_rejected_frames", 0),
    )
    if result["insufficient_data"]:
        logger.info("insufficient_reason=%s", result["insufficient_reason"])
    logger.info("json_out=%s", json_out)


def main() -> int:
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    args = parse_args()
    json_out = Path(args.json_out).resolve()

    try:
        result = run_detection(args)
    except Exception:
        logger.exception("Serve detection failed")
        return 1

    _print_summary(result, json_out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
