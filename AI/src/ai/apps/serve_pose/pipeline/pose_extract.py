from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ai.core.config import get_settings
from ai.core.logging import get_logger

logger = get_logger(__name__)

PoseFrameRecord = dict[str, Any]
PoseLandmarks = list[dict[str, Any]]
PoseCandidates = list[PoseLandmarks]
PoseDetector = Callable[[Any], PoseCandidates]
PersonDetector = Callable[[Any], list["PersonDetection"]]
Point2D = tuple[float, float]
CropBox = tuple[int, int, int, int]

TASKS_MODEL_CANDIDATES = (
    "pose_landmarker_full.task",
    "pose_landmarker_lite.task",
)
YOLO_MODEL_CANDIDATES = (
    "yolov8n.onnx",
    "yolo11n.onnx",
)
TASKS_NUM_POSES = 4
DEFAULT_SLOW_UPSCALE = 4
DEFAULT_DENSE_UPSCALE = 2
YOLO_INPUT_SIZE = 640
YOLO_PERSON_CLASS_ID = 0
YOLO_CONFIDENCE_THRESHOLD = 0.25
YOLO_NMS_THRESHOLD = 0.45
ROI_PADDING_RATIO = 0.30
ROI_MIN_COVERAGE_RATIO = 0.40
TORSO_LANDMARK_IDS = (11, 12, 23, 24)
POSE_CENTER_Y_TIE_EPS = 1e-6
POSE_EXTRACT_PROGRESS_STEP_PCT = 5
POSE_CONNECTIONS = (
    (0, 1),
    (0, 4),
    (1, 2),
    (2, 3),
    (3, 7),
    (4, 5),
    (5, 6),
    (6, 8),
    (9, 10),
    (11, 12),
    (11, 13),
    (12, 14),
    (13, 15),
    (14, 16),
    (15, 17),
    (15, 19),
    (15, 21),
    (16, 18),
    (16, 20),
    (16, 22),
    (17, 19),
    (18, 20),
    (11, 23),
    (12, 24),
    (23, 24),
    (23, 25),
    (24, 26),
    (25, 27),
    (26, 28),
    (27, 29),
    (27, 31),
    (28, 30),
    (28, 32),
    (29, 31),
    (30, 32),
)
JOINT_COLOR = (0, 140, 255)
SKELETON_COLOR = (80, 255, 120)
CENTER_COLOR = (40, 40, 255)
TEXT_COLOR = (245, 245, 245)
TEXT_BACKGROUND = (20, 20, 20)


@dataclass(slots=True)
class CandidateMetrics:
    """포즈 후보에서 선택 지표를 보관한다."""

    landmarks: PoseLandmarks
    center: Point2D
    visibility_mean: float
    torso_area: float


@dataclass(slots=True)
class PersonDetection:
    """전체 프레임 좌표계 기준 사람 검출 박스다."""

    box: CropBox
    confidence: float


@dataclass(slots=True)
class FrameFallbackDebug:
    """프레임별 폴백 경로 집계를 기록한다."""

    tracked_yolo_attempted: bool = False
    tracked_yolo_hit: bool = False
    full_yolo_attempted: bool = False
    full_yolo_hit: bool = False
    mediapipe_fullframe_attempted: bool = False
    mediapipe_fullframe_hit: bool = False
    yolo_person_candidates: int = 0
    pose_candidates: int = 0


@dataclass(slots=True)
class PoseDebugOutputPaths:
    """포즈 디버그 렌더링 출력 경로를 묶어서 관리한다."""

    user_pose_debug_path: Path
    reference_pose_debug_path: Path


def extract_pose_from_slow_video(
    video_path: Path,
    *,
    upscale: int = DEFAULT_SLOW_UPSCALE,
) -> list[PoseFrameRecord]:
    """슬로우 영상에서 1FPS 샘플링으로 포즈 프레임을 추출한다."""
    return _extract_pose_frames(video_path, sample_every_frame=False, upscale=upscale)


def extract_dense_pose(
    video_path: Path,
    *,
    upscale: int = DEFAULT_DENSE_UPSCALE,
) -> list[PoseFrameRecord]:
    """입력 영상의 모든 프레임에서 포즈를 추출한다."""
    return _extract_pose_frames(
        video_path,
        sample_every_frame=True,
        upscale=upscale,
    )


def build_pose_debug_output_paths(output_dir: Path) -> PoseDebugOutputPaths:
    """포즈 디버그 렌더링용 기본 출력 경로를 생성한다."""
    return PoseDebugOutputPaths(
        user_pose_debug_path=output_dir / "user_pose_slow_debug.mp4",
        reference_pose_debug_path=output_dir / "reference_pose_slow_debug.mp4",
    )


def render_pose_debug_video(
    video_path: Path,
    pose_frames: list[PoseFrameRecord],
    output_path: Path,
    *,
    label: str,
) -> None:
    """추출된 포즈 정보를 오버레이한 디버그 영상을 생성한다."""
    import cv2

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"디버그 영상 열기 실패: {video_path}")

    fps = float(cap.get(cv2.CAP_PROP_FPS))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if fps <= 0 or width <= 0 or height <= 0:
        cap.release()
        raise RuntimeError(f"디버그 메타데이터 오류: {video_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(
        str(output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height),
    )
    if not writer.isOpened():
        cap.release()
        raise RuntimeError(f"디버그 출력 파일 열기 실패: {output_path}")

    try:
        pose_index = 0
        active_pose_frame: PoseFrameRecord | None = None
        total_pose_frames = len(pose_frames)
        frame_index = 0

        while True:
            success, frame = cap.read()
            if not success:
                break

            while pose_index < total_pose_frames:
                candidate_pose_frame = pose_frames[pose_index]
                candidate_frame_index = int(candidate_pose_frame.get("frame", -1))
                if candidate_frame_index > frame_index:
                    break
                active_pose_frame = candidate_pose_frame
                pose_index += 1

            rendered_frame = _draw_pose_debug_overlay(
                frame,
                active_pose_frame=active_pose_frame,
                label=label,
                frame_index=frame_index,
            )
            writer.write(rendered_frame)
            frame_index += 1
    finally:
        writer.release()
        cap.release()

    logger.info(
        "디버그 렌더링 완료: input=%s output=%s frames=%d",
        video_path,
        output_path,
        frame_index,
    )


def _extract_pose_frames(
    video_path: Path,
    *,
    sample_every_frame: bool,
    upscale: int,
) -> list[PoseFrameRecord]:
    """샘플링 규칙에 따라 영상에서 포즈 프레임 목록을 생성한다."""
    import cv2

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"포즈 추출 영상 열기 실패: {video_path}")

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        step = 1 if sample_every_frame else max(1, round(fps))
        mode = "dense" if sample_every_frame else "sampled"
        target_frames = ((total_frames - 1) // step) + 1 if total_frames > 0 else 0
        logger.info(
            "포즈 추출 시작: path=%s mode=%s fps=%.3f frames=%d step=%d target=%d",
            video_path,
            mode,
            fps,
            total_frames,
            step,
            target_frames,
        )

        results: list[PoseFrameRecord] = []
        last_selected_center: Point2D | None = None
        last_box: CropBox | None = None
        miss_streak = 0
        detected_count = 0
        last_progress_boundary = 0
        frames_with_candidates = 0
        frames_with_multiple_candidates = 0
        max_candidates_per_frame = 0
        tracked_yolo_attempts = 0
        tracked_yolo_hits = 0
        full_yolo_attempts = 0
        full_yolo_hits = 0
        mediapipe_fullframe_attempts = 0
        mediapipe_fullframe_hits = 0
        with _open_pose_detector() as detect_pose, _open_person_detector() as detect_person:
            target_frame = 0
            while target_frame < total_frames:
                cap.set(cv2.CAP_PROP_POS_FRAMES, target_frame)
                success, frame = cap.read()
                if not success:
                    logger.warning(
                        "포즈 추출 조기 종료: path=%s frame=%d",
                        video_path,
                        target_frame,
                    )
                    break

                timestamp_ms = float(cap.get(cv2.CAP_PROP_POS_MSEC))
                (
                    landmarks,
                    last_box,
                    last_selected_center,
                    miss_streak,
                    frame_debug,
                ) = _extract_single_frame_with_fallback(
                    frame,
                    detect_person=detect_person,
                    detect_pose=detect_pose,
                    last_box=last_box,
                    last_selected_center=last_selected_center,
                    miss_streak=miss_streak,
                    upscale=upscale,
                )
                candidate_count = frame_debug.pose_candidates
                if candidate_count > 0:
                    frames_with_candidates += 1
                if candidate_count > 1:
                    frames_with_multiple_candidates += 1
                max_candidates_per_frame = max(max_candidates_per_frame, candidate_count)
                tracked_yolo_attempts += int(frame_debug.tracked_yolo_attempted)
                tracked_yolo_hits += int(frame_debug.tracked_yolo_hit)
                full_yolo_attempts += int(frame_debug.full_yolo_attempted)
                full_yolo_hits += int(frame_debug.full_yolo_hit)
                mediapipe_fullframe_attempts += int(frame_debug.mediapipe_fullframe_attempted)
                mediapipe_fullframe_hits += int(frame_debug.mediapipe_fullframe_hit)

                results.append(
                    {
                        "frame": target_frame,
                        "timestamp_ms": timestamp_ms,
                        "detected": bool(landmarks),
                        "landmarks": landmarks,
                        "miss_streak": miss_streak,
                    }
                )
                if landmarks:
                    detected_count += 1

                if target_frames > 0:
                    processed_frames = len(results)
                    progress_pct = int((processed_frames * 100) / target_frames)
                    progress_boundary = (
                        progress_pct // POSE_EXTRACT_PROGRESS_STEP_PCT
                    ) * POSE_EXTRACT_PROGRESS_STEP_PCT
                    if (
                        progress_boundary >= POSE_EXTRACT_PROGRESS_STEP_PCT
                        and progress_boundary > last_progress_boundary
                    ):
                        last_progress_boundary = progress_boundary
                        logger.info(
                            "포즈 추출 진행: path=%s mode=%s progress_pct=%d "
                            "processed=%d total=%d detected=%d",
                            video_path,
                            mode,
                            progress_boundary,
                            processed_frames,
                            target_frames,
                            detected_count,
                        )
                target_frame += step
    finally:
        cap.release()

    logger.info(
        "포즈 추출 완료: path=%s mode=%s emitted=%d detected=%d",
        video_path,
        mode,
        len(results),
        detected_count,
    )
    logger.info(
        "포즈 후보 요약: path=%s mode=%s frames_with_candidates=%d "
        "frames_with_multiple_candidates=%d max_candidates_per_frame=%d",
        video_path,
        mode,
        frames_with_candidates,
        frames_with_multiple_candidates,
        max_candidates_per_frame,
    )
    logger.info(
        "포즈 폴백 요약: path=%s mode=%s tracked_yolo=%d/%d full_yolo=%d/%d "
        "mediapipe_fullframe=%d/%d",
        video_path,
        mode,
        tracked_yolo_hits,
        tracked_yolo_attempts,
        full_yolo_hits,
        full_yolo_attempts,
        mediapipe_fullframe_hits,
        mediapipe_fullframe_attempts,
    )
    return results


def _extract_single_frame_with_fallback(
    frame: Any,
    *,
    detect_person: PersonDetector,
    detect_pose: PoseDetector,
    last_box: CropBox | None,
    last_selected_center: Point2D | None,
    miss_streak: int,
    upscale: int,
) -> tuple[PoseLandmarks, CropBox | None, Point2D | None, int, FrameFallbackDebug]:
    """추적 YOLO, 전체 YOLO, 전체 포즈 순서로 단일 프레임을 추출한다."""
    frame_height, frame_width = frame.shape[:2]
    full_frame = (0, 0, frame_width, frame_height)
    debug = FrameFallbackDebug()
    person_box: CropBox | None = None

    if last_box is not None:
        debug.tracked_yolo_attempted = True
        tracked_detections = _detect_person_boxes_in_region(
            frame,
            detect_person=detect_person,
            region=_sanitize_crop_box(last_box, frame_width=frame_width, frame_height=frame_height),
        )
        debug.yolo_person_candidates += len(tracked_detections)
        if tracked_detections:
            debug.tracked_yolo_hit = True
            person_box = _select_lowest_person_box(tracked_detections)

    if person_box is None:
        debug.full_yolo_attempted = True
        full_detections = _detect_person_boxes_in_region(
            frame,
            detect_person=detect_person,
            region=full_frame,
        )
        debug.yolo_person_candidates += len(full_detections)
        if full_detections:
            debug.full_yolo_hit = True
            person_box = _select_lowest_person_box(full_detections)

    if person_box is not None:
        pose_crop = _pose_crop_from_person_box(
            person_box,
            frame_width=frame_width,
            frame_height=frame_height,
        )
        candidates = _detect_pose_candidates_in_crop(
            frame,
            detect_pose=detect_pose,
            crop_box=pose_crop,
            upscale=upscale,
        )
        debug.pose_candidates = len(candidates)
        landmarks, selected_center = _select_pose_candidate(
            candidates,
            last_selected_center=last_selected_center,
        )
        if landmarks:
            return landmarks, pose_crop, selected_center, 0, debug

    debug.mediapipe_fullframe_attempted = True
    full_candidates = _detect_pose_candidates_in_crop(
        frame,
        detect_pose=detect_pose,
        crop_box=full_frame,
        upscale=upscale,
    )
    debug.pose_candidates = max(debug.pose_candidates, len(full_candidates))
    landmarks, selected_center = _select_pose_candidate(
        full_candidates,
        last_selected_center=last_selected_center,
    )
    if landmarks:
        debug.mediapipe_fullframe_hit = True
        recovered_crop = _pose_crop_from_landmarks(
            landmarks,
            frame_width=frame_width,
            frame_height=frame_height,
        )
        return landmarks, recovered_crop, selected_center, 0, debug

    return [], None, selected_center, miss_streak + 1, debug


def _detect_pose_candidates_in_crop(
    frame: Any,
    *,
    detect_pose: PoseDetector,
    crop_box: CropBox,
    upscale: int,
) -> PoseCandidates:
    """크롭 영역에서 포즈 후보를 검출하고 원본 좌표계로 복원한다."""
    import cv2

    frame_height, frame_width = frame.shape[:2]
    crop_box = _sanitize_crop_box(crop_box, frame_width=frame_width, frame_height=frame_height)
    roi = frame[crop_box[1] : crop_box[3], crop_box[0] : crop_box[2]]
    if upscale > 1:
        roi = cv2.resize(
            roi,
            (roi.shape[1] * upscale, roi.shape[0] * upscale),
            interpolation=cv2.INTER_LINEAR,
        )
    rgb = cv2.cvtColor(roi, cv2.COLOR_BGR2RGB)
    candidates = detect_pose(rgb)
    return _restore_pose_candidates_to_frame_coordinates(
        candidates,
        crop_box=crop_box,
        frame_width=frame_width,
        frame_height=frame_height,
    )


def _detect_person_boxes_in_region(
    frame: Any,
    *,
    detect_person: PersonDetector,
    region: CropBox,
) -> list[PersonDetection]:
    """지정 영역에서 사람 박스를 검출하고 전체 프레임 좌표로 매핑한다."""
    frame_height, frame_width = frame.shape[:2]
    region = _sanitize_crop_box(region, frame_width=frame_width, frame_height=frame_height)
    left, top, right, bottom = region
    roi = frame[top:bottom, left:right]
    if roi.size == 0:
        return []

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


def _select_lowest_person_box(detections: list[PersonDetection]) -> CropBox:
    """검출된 사람 박스 중 화면 하단에 가까운 박스를 선택한다."""
    selected = max(
        detections,
        key=lambda item: (
            (item.box[1] + item.box[3]) / 2.0,
            item.confidence,
            item.box[3] - item.box[1],
        ),
    )
    return selected.box


def _pose_crop_from_person_box(
    person_box: CropBox,
    *,
    frame_width: int,
    frame_height: int,
) -> CropBox:
    """사람 박스를 기준으로 포즈 ROI 크롭을 계산한다."""
    return _expand_crop_box(
        person_box,
        frame_width=frame_width,
        frame_height=frame_height,
        padding_ratio=ROI_PADDING_RATIO,
        min_coverage_ratio=ROI_MIN_COVERAGE_RATIO,
    )


def _pose_crop_from_landmarks(
    landmarks: PoseLandmarks,
    *,
    frame_width: int,
    frame_height: int,
) -> CropBox:
    """랜드마크 분포를 기준으로 포즈 ROI 크롭을 계산한다."""
    valid_points = [
        (float(landmark["x"]), float(landmark["y"]))
        for landmark in landmarks
        if 0.0 <= float(landmark["x"]) <= 1.0 and 0.0 <= float(landmark["y"]) <= 1.0
    ]
    if not valid_points:
        return (0, 0, frame_width, frame_height)

    x_values = [point[0] for point in valid_points]
    y_values = [point[1] for point in valid_points]
    base_box = (
        int(round(min(x_values) * frame_width)),
        int(round(min(y_values) * frame_height)),
        int(round(max(x_values) * frame_width)),
        int(round(max(y_values) * frame_height)),
    )
    return _expand_crop_box(
        base_box,
        frame_width=frame_width,
        frame_height=frame_height,
        padding_ratio=ROI_PADDING_RATIO,
        min_coverage_ratio=ROI_MIN_COVERAGE_RATIO,
    )


def _expand_crop_box(
    box: CropBox,
    *,
    frame_width: int,
    frame_height: int,
    padding_ratio: float,
    min_coverage_ratio: float,
) -> CropBox:
    """크롭 박스를 확장하고 프레임 경계 안으로 보정한다."""
    left, top, right, bottom = _sanitize_crop_box(
        box,
        frame_width=frame_width,
        frame_height=frame_height,
    )
    width = max(right - left, 1)
    height = max(bottom - top, 1)
    center_x = (left + right) / 2.0
    center_y = (top + bottom) / 2.0
    target_width = max(width * (1.0 + 2.0 * padding_ratio), frame_width * min_coverage_ratio)
    target_height = max(height * (1.0 + 2.0 * padding_ratio), frame_height * min_coverage_ratio)
    expanded_box = (
        int(round(center_x - target_width / 2.0)),
        int(round(center_y - target_height / 2.0)),
        int(round(center_x + target_width / 2.0)),
        int(round(center_y + target_height / 2.0)),
    )
    return _sanitize_crop_box(
        expanded_box,
        frame_width=frame_width,
        frame_height=frame_height,
    )


def _sanitize_crop_box(
    box: CropBox,
    *,
    frame_width: int,
    frame_height: int,
) -> CropBox:
    """크롭 박스를 유효한 정수 범위로 정규화한다."""
    left, top, right, bottom = box
    left = max(0, min(int(left), max(frame_width - 1, 0)))
    top = max(0, min(int(top), max(frame_height - 1, 0)))
    right = max(left + 1, min(int(right), frame_width))
    bottom = max(top + 1, min(int(bottom), frame_height))
    return (left, top, right, bottom)


def _restore_pose_candidates_to_frame_coordinates(
    candidates: PoseCandidates,
    *,
    crop_box: CropBox,
    frame_width: int,
    frame_height: int,
) -> PoseCandidates:
    """크롭 기준 포즈 후보를 전체 프레임 정규화 좌표로 복원한다."""
    return [
        _restore_pose_landmarks_to_frame_coordinates(
            candidate,
            crop_box=crop_box,
            frame_width=frame_width,
            frame_height=frame_height,
        )
        for candidate in candidates
    ]


def _restore_pose_landmarks_to_frame_coordinates(
    landmarks: PoseLandmarks,
    *,
    crop_box: CropBox,
    frame_width: int,
    frame_height: int,
) -> PoseLandmarks:
    """크롭 기준 랜드마크를 전체 프레임 정규화 좌표로 복원한다."""
    left, top, right, bottom = crop_box
    crop_width = max(right - left, 1)
    crop_height = max(bottom - top, 1)

    restored: PoseLandmarks = []
    for landmark in landmarks:
        restored.append(
            {
                **landmark,
                "x": (left + float(landmark["x"]) * crop_width) / frame_width,
                "y": (top + float(landmark["y"]) * crop_height) / frame_height,
            }
        )
    return restored


def _draw_pose_debug_overlay(
    frame: Any,
    *,
    active_pose_frame: PoseFrameRecord | None,
    label: str,
    frame_index: int,
) -> Any:
    """디버그 렌더링용 스켈레톤, 관절, 메타정보를 프레임에 그린다."""
    import cv2

    rendered = frame.copy()
    frame_height, frame_width = rendered.shape[:2]

    if active_pose_frame and active_pose_frame.get("detected"):
        landmarks = active_pose_frame.get("landmarks", [])
        pixel_points = _landmark_pixels(
            landmarks,
            frame_width=frame_width,
            frame_height=frame_height,
        )
        for start_id, end_id in POSE_CONNECTIONS:
            start_point = pixel_points.get(start_id)
            end_point = pixel_points.get(end_id)
            if start_point is None or end_point is None:
                continue
            cv2.line(
                rendered,
                start_point,
                end_point,
                SKELETON_COLOR,
                3,
                cv2.LINE_AA,
            )

        for point in pixel_points.values():
            cv2.circle(rendered, point, 5, JOINT_COLOR, -1, cv2.LINE_AA)

        center = _estimate_pose_center(landmarks)
        if center is not None:
            center_x = int(round(center[0] * frame_width))
            center_y = int(round(center[1] * frame_height))
            if 0 <= center_x < frame_width and 0 <= center_y < frame_height:
                cv2.circle(rendered, (center_x, center_y), 7, CENTER_COLOR, -1, cv2.LINE_AA)

    _draw_debug_text(
        rendered,
        [
            label,
            f"frame={frame_index}",
            (
                f"miss_streak={int(active_pose_frame['miss_streak'])}"
                if active_pose_frame is not None and "miss_streak" in active_pose_frame
                else "miss_streak=n/a"
            ),
            (
                f"sample_frame={int(active_pose_frame['frame'])} "
                f"t={float(active_pose_frame['timestamp_ms']):.0f}ms "
                f"state={'검출' if active_pose_frame.get('detected') else '미검출'}"
                if active_pose_frame is not None
                else "state=미검출"
            ),
        ],
    )
    return rendered


def _landmark_pixels(
    landmarks: PoseLandmarks,
    *,
    frame_width: int,
    frame_height: int,
) -> dict[int, tuple[int, int]]:
    """정규화 랜드마크를 픽셀 좌표로 변환한다."""
    points: dict[int, tuple[int, int]] = {}
    for landmark in landmarks:
        x_value = float(landmark["x"])
        y_value = float(landmark["y"])
        if not (0.0 <= x_value <= 1.0 and 0.0 <= y_value <= 1.0):
            continue
        points[int(landmark["id"])] = (
            int(round(x_value * frame_width)),
            int(round(y_value * frame_height)),
        )
    return points


def _draw_debug_text(frame: Any, lines: list[str]) -> None:
    """반투명 배경 위에 디버그 텍스트를 렌더링한다."""
    import cv2

    if not lines:
        return

    line_height = 26
    top = 16
    left = 16
    max_width = max(len(line) for line in lines) * 11
    bottom = top + line_height * len(lines) + 8
    cv2.rectangle(
        frame,
        (left - 8, top - 18),
        (left + max_width, bottom),
        TEXT_BACKGROUND,
        thickness=-1,
    )
    for index, line in enumerate(lines):
        cv2.putText(
            frame,
            line,
            (left, top + index * line_height),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            TEXT_COLOR,
            2,
            cv2.LINE_AA,
        )


@contextmanager
def _open_pose_detector_legacy() -> Iterator[PoseDetector]:
    """Legacy MediaPipe 포즈 백엔드를 열고 필요 시 tasks로 대체한다."""
    try:
        import mediapipe as mp
    except ImportError as exc:
        raise RuntimeError("serve-pose 포즈 추출에는 mediapipe 패키지가 필요합니다") from exc

    if hasattr(mp, "solutions"):
        mp_pose = mp.solutions.pose
        logger.info("포즈 추출 백엔드: MediaPipe legacy solutions")
        with mp_pose.Pose(
            static_image_mode=True,
            model_complexity=2,
            smooth_landmarks=False,
            min_detection_confidence=0.1,
            min_tracking_confidence=0.1,
        ) as pose:
            yield lambda rgb: _detect_pose_with_legacy_backend(
                pose=pose,
                rgb=rgb,
                pose_landmark_enum=mp_pose.PoseLandmark,
            )
        return

    model_path = _resolve_tasks_model_path_legacy()
    from mediapipe.tasks.python.core.base_options import BaseOptions
    from mediapipe.tasks.python.vision import (
        PoseLandmark,
        PoseLandmarker,
        PoseLandmarkerOptions,
    )

    options = _build_tasks_pose_landmarker_options(
        model_path=model_path,
        BaseOptions=BaseOptions,
        PoseLandmarkerOptions=PoseLandmarkerOptions,
    )

    logger.info(
        "포즈 추출 백엔드: MediaPipe tasks(legacy 경로) model=%s",
        model_path,
    )
    with PoseLandmarker.create_from_options(options) as pose_landmarker:
        yield lambda rgb: _detect_pose_with_tasks_backend(
            mp_module=mp,
            pose_landmarker=pose_landmarker,
            rgb=rgb,
            pose_landmark_enum=PoseLandmark,
        )


def _build_tasks_pose_landmarker_options(
    *,
    model_path: Path,
    BaseOptions: Any,
    PoseLandmarkerOptions: Any,
) -> Any:
    """MediaPipe Tasks PoseLandmarker 옵션 객체를 생성한다."""
    return PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model_path)),
        num_poses=TASKS_NUM_POSES,
        min_pose_detection_confidence=0.1,
        min_pose_presence_confidence=0.1,
        min_tracking_confidence=0.1,
    )


def _resolve_tasks_model_path_legacy() -> Path:
    """Legacy 검색 규칙으로 Tasks 모델 경로를 결정한다."""
    settings = get_settings()
    configured_weights_dir = Path(settings.weights_dir)
    candidate_dirs = [configured_weights_dir]

    if not configured_weights_dir.is_absolute():
        project_root = Path(__file__).resolve().parents[5]
        project_weights_dir = project_root / configured_weights_dir
        if project_weights_dir not in candidate_dirs:
            candidate_dirs.append(project_weights_dir)

    for weights_dir in candidate_dirs:
        for model_name in TASKS_MODEL_CANDIDATES:
            model_path = weights_dir / model_name
            if model_path.exists():
                return model_path.resolve()

    searched = ", ".join(str(path.resolve()) for path in candidate_dirs)
    raise RuntimeError(
        f"MediaPipe tasks pose landmarker 모델 파일을 찾을 수 없습니다. 탐색한 디렉터리: {searched}"
    )


def _detect_pose_with_legacy_backend(
    *,
    pose: Any,
    rgb: Any,
    pose_landmark_enum: Any,
) -> PoseCandidates:
    """Legacy MediaPipe Solutions API로 포즈 검출을 수행한다."""
    prediction = pose.process(rgb)
    if not prediction.pose_landmarks:
        return []
    return [
        _serialize_landmarks(
            prediction.pose_landmarks.landmark,
            pose_landmark_enum=pose_landmark_enum,
        )
    ]


def _detect_pose_with_tasks_backend(
    *,
    mp_module: Any,
    pose_landmarker: Any,
    rgb: Any,
    pose_landmark_enum: Any,
) -> PoseCandidates:
    """MediaPipe Tasks API로 포즈 검출을 수행한다."""
    image = mp_module.Image(
        image_format=mp_module.ImageFormat.SRGB,
        data=rgb,
    )
    prediction = pose_landmarker.detect(image)
    if not prediction.pose_landmarks:
        return []
    return [
        _serialize_landmarks(candidate, pose_landmark_enum=pose_landmark_enum)
        for candidate in prediction.pose_landmarks
    ]


def _weights_search_dirs() -> list[Path]:
    """모델 가중치 탐색 디렉터리 후보를 구성한다."""
    settings = get_settings()
    configured_weights_dir = Path(settings.weights_dir)
    candidate_dirs = [configured_weights_dir]

    if not configured_weights_dir.is_absolute():
        project_root = Path(__file__).resolve().parents[5]
        project_weights_dir = project_root / configured_weights_dir
        if project_weights_dir not in candidate_dirs:
            candidate_dirs.append(project_weights_dir)

    return candidate_dirs


def _format_search_dirs(search_dirs: list[Path]) -> str:
    """탐색 디렉터리 목록을 로그/예외용 문자열로 포맷팅한다."""
    return ", ".join(str(path.resolve()) for path in search_dirs)


def _resolve_tasks_model_path(
    *,
    search_dirs: list[Path] | None = None,
) -> Path:
    """MediaPipe Tasks 모델 경로를 결정하고 없으면 즉시 예외를 발생시킨다."""
    candidate_dirs = search_dirs or _weights_search_dirs()
    for weights_dir in candidate_dirs:
        for model_name in TASKS_MODEL_CANDIDATES:
            model_path = weights_dir / model_name
            if model_path.exists():
                return model_path.resolve()

    searched = _format_search_dirs(candidate_dirs)
    raise RuntimeError(
        "MediaPipe tasks 멀티 포즈 모델이 필요합니다. "
        f"탐색한 가중치 디렉터리: {searched}. "
        "Legacy fallback is disabled."
    )


def _resolve_yolo_model_path(
    *,
    search_dirs: list[Path] | None = None,
) -> Path:
    """YOLO 모델 경로를 결정하고 없으면 즉시 예외를 발생시킨다."""
    candidate_dirs = search_dirs or _weights_search_dirs()
    for weights_dir in candidate_dirs:
        for model_name in YOLO_MODEL_CANDIDATES:
            model_path = weights_dir / model_name
            if model_path.exists():
                return model_path.resolve()

    searched = _format_search_dirs(candidate_dirs)
    raise RuntimeError(
        "YOLO 사람 검출 모델 파일을 찾을 수 없습니다. "
        f"탐색한 가중치 디렉터리: {searched}. "
        f"필요 모델 후보: {', '.join(YOLO_MODEL_CANDIDATES)}"
    )


def _resolve_yolo_input_size(input_shape: list[Any]) -> int:
    # 공간 축(H/W)을 우선 사용한다. 동적 shape는
    # ['batch', 3, 'height', 'width'] 형태인 경우가 많아 채널 축(3)을 쓰면 추론이 깨진다.
    """ONNX 입력 메타데이터를 바탕으로 YOLO 입력 크기를 결정한다."""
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
    image_bgr: Any,
    *,
    input_size: int,
) -> tuple[Any, float, int, int]:
    """이미지를 YOLO 입력 텐서로 전처리하고 letterbox 정보를 반환한다."""
    import cv2
    import numpy as np

    image_height, image_width = image_bgr.shape[:2]
    if image_height <= 0 or image_width <= 0:
        raise RuntimeError("YOLO 입력 이미지를 생성할 수 없습니다")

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
    """OpenCV NMS 출력 인덱스를 1차원 정수 목록으로 정규화한다."""
    if indices is None:
        return []
    if isinstance(indices, tuple):
        if not indices:
            return []
        indices = indices[0]
    if hasattr(indices, "flatten"):
        return [int(index) for index in indices.flatten().tolist()]
    return [int(index) for index in indices]


def _decode_yolo_predictions(
    prediction: Any,
    *,
    scale: float,
    pad_x: int,
    pad_y: int,
    image_width: int,
    image_height: int,
) -> list[PersonDetection]:
    """YOLO 원시 출력을 사람 검출 결과로 디코딩하고 NMS를 적용한다."""
    import cv2
    import numpy as np

    raw = np.array(prediction)
    squeezed = np.squeeze(raw)
    if squeezed.ndim == 1:
        return []

    if squeezed.ndim == 2:
        rows = squeezed
    elif squeezed.ndim == 3:
        rows = squeezed[0]
    else:
        return []

    if rows.ndim != 2:
        return []
    if rows.shape[0] < rows.shape[1] and rows.shape[0] in (6, 7, 84, 85):
        rows = rows.T
    if rows.shape[1] < 6:
        return []

    candidate_boxes_xyxy: list[CropBox] = []
    candidate_boxes_xywh: list[list[int]] = []
    candidate_confidences: list[float] = []
    for row in rows:
        class_id = -1
        confidence = 0.0
        if rows.shape[1] == 6:
            x1, y1, x2, y2, confidence, class_id_raw = row[:6]
            class_id = int(class_id_raw)
            box_x1 = float(x1)
            box_y1 = float(y1)
            box_x2 = float(x2)
            box_y2 = float(y2)
        elif rows.shape[1] >= 85:
            center_x, center_y, box_width, box_height, objectness = row[:5]
            class_scores = row[5:]
            class_id = int(np.argmax(class_scores))
            confidence = float(objectness) * float(class_scores[class_id])
            box_x1 = float(center_x - box_width / 2.0)
            box_y1 = float(center_y - box_height / 2.0)
            box_x2 = float(center_x + box_width / 2.0)
            box_y2 = float(center_y + box_height / 2.0)
        else:
            center_x, center_y, box_width, box_height = row[:4]
            class_scores = row[4:]
            class_id = int(np.argmax(class_scores))
            confidence = float(class_scores[class_id])
            box_x1 = float(center_x - box_width / 2.0)
            box_y1 = float(center_y - box_height / 2.0)
            box_x2 = float(center_x + box_width / 2.0)
            box_y2 = float(center_y + box_height / 2.0)

        if class_id != YOLO_PERSON_CLASS_ID or confidence < YOLO_CONFIDENCE_THRESHOLD:
            continue

        mapped_x1 = int(round((box_x1 - pad_x) / scale))
        mapped_y1 = int(round((box_y1 - pad_y) / scale))
        mapped_x2 = int(round((box_x2 - pad_x) / scale))
        mapped_y2 = int(round((box_y2 - pad_y) / scale))
        mapped_box = _sanitize_crop_box(
            (mapped_x1, mapped_y1, mapped_x2, mapped_y2),
            frame_width=image_width,
            frame_height=image_height,
        )
        box_left, box_top, box_right, box_bottom = mapped_box
        box_width = max(box_right - box_left, 1)
        box_height = max(box_bottom - box_top, 1)
        candidate_boxes_xyxy.append(mapped_box)
        candidate_boxes_xywh.append([box_left, box_top, box_width, box_height])
        candidate_confidences.append(float(confidence))

    if not candidate_boxes_xyxy:
        return []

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


def _detect_people_with_yolo(
    *,
    session: Any,
    input_name: str,
    input_size: int,
    image_bgr: Any,
) -> list[PersonDetection]:
    """YOLO 추론을 실행하고 사람 검출 결과를 반환한다."""
    tensor, scale, pad_x, pad_y = _prepare_yolo_input(image_bgr, input_size=input_size)
    outputs = session.run(None, {input_name: tensor})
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


@contextmanager
def _open_person_detector() -> Iterator[PersonDetector]:
    """ONNXRuntime 기반 YOLO 사람 검출기를 연다."""
    search_dirs = _weights_search_dirs()
    searched_dirs = _format_search_dirs(search_dirs)
    try:
        import onnxruntime as ort
    except ImportError as exc:
        raise RuntimeError("serve-pose YOLO 사람 검출에는 onnxruntime 패키지가 필요합니다") from exc

    model_path = _resolve_yolo_model_path(search_dirs=search_dirs)
    try:
        session = ort.InferenceSession(
            str(model_path),
            providers=["CPUExecutionProvider"],
        )
    except Exception as exc:
        raise RuntimeError(
            "serve-pose용 YOLO 백엔드 초기화에 실패했습니다. "
            f"model={model_path}. 탐색한 디렉터리: {searched_dirs}."
        ) from exc

    input_meta = session.get_inputs()[0]
    input_name = str(input_meta.name)
    input_size = _resolve_yolo_input_size(list(input_meta.shape))
    logger.info("사람 검출 백엔드: backend=yolo_onnx model=%s input=%d", model_path, input_size)
    yield lambda bgr: _detect_people_with_yolo(
        session=session,
        input_name=input_name,
        input_size=input_size,
        image_bgr=bgr,
    )


@contextmanager
def _open_pose_detector() -> Iterator[PoseDetector]:
    """MediaPipe Tasks 포즈 검출 백엔드를 연다."""
    search_dirs = _weights_search_dirs()
    searched_dirs = _format_search_dirs(search_dirs)
    try:
        import mediapipe as mp
    except ImportError as exc:
        raise RuntimeError("serve-pose 포즈 추출에는 mediapipe 패키지가 필요합니다") from exc

    try:
        from mediapipe.tasks.python.core.base_options import BaseOptions
        from mediapipe.tasks.python.vision import (
            PoseLandmark,
            PoseLandmarker,
            PoseLandmarkerOptions,
        )
    except ImportError as exc:
        raise RuntimeError(
            "serve-pose용 MediaPipe tasks 백엔드를 사용할 수 없습니다. "
            f"탐색한 가중치 디렉터리: {searched_dirs}. "
            "Legacy fallback is disabled."
        ) from exc

    model_path = _resolve_tasks_model_path(search_dirs=search_dirs)
    options = _build_tasks_pose_landmarker_options(
        model_path=model_path,
        BaseOptions=BaseOptions,
        PoseLandmarkerOptions=PoseLandmarkerOptions,
    )

    logger.info(
        "포즈 추출 백엔드: backend=tasks model=%s num_poses=%d",
        model_path,
        TASKS_NUM_POSES,
    )

    entered = False
    try:
        pose_landmarker_context = PoseLandmarker.create_from_options(options)
        with pose_landmarker_context as pose_landmarker:
            entered = True
            yield lambda rgb: _detect_pose_with_tasks_backend(
                mp_module=mp,
                pose_landmarker=pose_landmarker,
                rgb=rgb,
                pose_landmark_enum=PoseLandmark,
            )
    except Exception as exc:
        if entered:
            raise
        raise RuntimeError(
            "serve-pose용 MediaPipe tasks 멀티 포즈 백엔드 초기화에 실패했습니다. "
            f"model={model_path}. 탐색한 디렉터리: {searched_dirs}. "
            "Legacy fallback is disabled."
        ) from exc


def _select_pose_candidate(
    candidates: PoseCandidates,
    *,
    last_selected_center: Point2D | None,
) -> tuple[PoseLandmarks, Point2D | None]:
    """프레임 후보 목록에서 최적 포즈 후보를 선택한다."""
    metrics = [
        candidate_metrics
        for candidate in candidates
        if (candidate_metrics := _build_candidate_metrics(candidate)) is not None
    ]
    if not metrics:
        return [], last_selected_center

    max_center_y = max(item.center[1] for item in metrics)
    comparable = [
        item for item in metrics if abs(item.center[1] - max_center_y) <= POSE_CENTER_Y_TIE_EPS
    ]
    selected = max(
        comparable,
        key=lambda item: (
            item.visibility_mean,
            item.torso_area,
        ),
    )

    return selected.landmarks, selected.center


def _build_candidate_metrics(
    candidate: PoseLandmarks,
) -> CandidateMetrics | None:
    """포즈 후보 선택에 사용할 평가 지표를 계산한다."""
    center = _estimate_pose_center(candidate)
    if center is None:
        return None

    return CandidateMetrics(
        landmarks=candidate,
        center=center,
        visibility_mean=_mean_visibility(candidate),
        torso_area=_torso_area(candidate),
    )


def _estimate_pose_center(landmarks: PoseLandmarks) -> Point2D | None:
    """토르소 기준으로 포즈 중심점을 추정하고 실패 시 전신 평균을 사용한다."""
    torso_points = _collect_landmark_points(landmarks, TORSO_LANDMARK_IDS)
    if torso_points:
        return _mean_point(torso_points)

    all_points = [(float(landmark["x"]), float(landmark["y"])) for landmark in landmarks]
    if all_points:
        return _mean_point(all_points)
    return None


def _collect_landmark_points(
    landmarks: PoseLandmarks,
    landmark_ids: tuple[int, ...],
) -> list[Point2D]:
    """주어진 id 목록의 랜드마크 좌표를 수집한다."""
    by_id = {int(landmark["id"]): landmark for landmark in landmarks}
    points: list[Point2D] = []
    for landmark_id in landmark_ids:
        if landmark_id not in by_id:
            continue
        landmark = by_id[landmark_id]
        points.append((float(landmark["x"]), float(landmark["y"])))
    return points


def _mean_point(points: list[Point2D]) -> Point2D:
    """2차원 점 목록의 산술 평균점을 계산한다."""
    return (
        sum(point[0] for point in points) / len(points),
        sum(point[1] for point in points) / len(points),
    )


def _mean_visibility(landmarks: PoseLandmarks) -> float:
    """랜드마크 가시성 평균값을 계산한다."""
    if not landmarks:
        return 0.0
    return sum(float(landmark.get("visibility", 0.0)) for landmark in landmarks) / len(landmarks)


def _torso_area(landmarks: PoseLandmarks) -> float:
    """토르소 랜드마크 분포의 축 정렬 바운딩 면적을 계산한다."""
    torso_points = _collect_landmark_points(landmarks, TORSO_LANDMARK_IDS)
    if len(torso_points) < 2:
        return 0.0

    xs = [point[0] for point in torso_points]
    ys = [point[1] for point in torso_points]
    return (max(xs) - min(xs)) * (max(ys) - min(ys))


def _serialize_landmarks(
    landmarks: list[Any],
    *,
    pose_landmark_enum: Any,
) -> PoseLandmarks:
    """백엔드 랜드마크를 공통 포맷으로 직렬화한다."""
    return [
        {
            "id": index,
            "name": pose_landmark_enum(index).name,
            "x": landmark.x,
            "y": landmark.y,
            "z": landmark.z,
            "visibility": getattr(landmark, "visibility", 0.0),
        }
        for index, landmark in enumerate(landmarks)
    ]
