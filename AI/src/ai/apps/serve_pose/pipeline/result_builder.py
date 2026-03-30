from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ai.apps.serve_pose.pipeline.pose_normalizer import (
    ProportionNormalizationConfig,
    normalize_reference_to_user,
)
from ai.apps.serve_pose.pipeline.pose_stabilizer import (
    PoseStabilizationConfig,
    stabilize_dense_pose_frames,
)
from ai.apps.serve_pose.pipeline.video import read_video_metadata
from ai.apps.serve_pose.schemas import (
    JointErrorsByPhase,
    MetaSection,
    Pose2DSection,
    PoseCoordinateSystem,
    PoseFrame,
    PoseLandmark,
    ServePoseAnalysisResult,
    SimilaritySection,
    TimelinePhase,
    TimelineSection,
    VideoSection,
)
from ai.core.config import get_settings
from ai.core.logging import get_logger

PHASE_ORDER = ["toss", "backswing", "finish"]
PHASE_REPORT_KEYS = {
    "toss": "Phase 1 (Toss)",
    "backswing": "Phase 2 (Contact)",
    "finish": "Phase 3 (Follow)",
}
logger = get_logger(__name__)


@dataclass(frozen=True, slots=True)
class PhaseRangeMs:
    start_ms: float
    end_ms: float


def build_analysis_result(
    *,
    video_url: str,
    similarity_report: dict[str, Any],
    phase_info: dict[str, dict[str, float | str]],
    dense_pose_reference_frames: list[dict[str, Any]],
    dense_pose_user_frames: list[dict[str, Any]],
    aligned_timeline_video_path: Path,
) -> ServePoseAnalysisResult:
    """최종 callback JSON 모델을 조립한다."""
    timeline = build_timeline_section(aligned_timeline_video_path, phase_info)
    stabilization_config = _build_stabilization_config()
    stabilized_reference_frames, reference_stats = stabilize_dense_pose_frames(
        dense_pose_reference_frames,
        timeline,
        stabilization_config,
    )
    stabilized_user_frames, user_stats = stabilize_dense_pose_frames(
        dense_pose_user_frames,
        timeline,
        stabilization_config,
    )
    logger.info(
        "Pose stabilization completed: mode=%s reference=%s user=%s",
        stabilization_config.mode,
        reference_stats,
        user_stats,
    )
    normalization_config = _build_normalization_config()
    if normalization_config.enabled:
        stabilized_reference_frames = normalize_reference_to_user(
            stabilized_reference_frames,
            stabilized_user_frames,
            normalization_config,
        )
        logger.info("Proportion normalization applied to reference skeleton")
    return ServePoseAnalysisResult(
        # NOTE: 이 필드는 원본 S3 URI(s3://bucket/key)를 담아야 한다.
        # URI 형식 강제 검증은 의도적으로 후속 작업으로 미뤄둔다.
        video=VideoSection(user_serve_video_s3_uri=video_url),
        similarity=build_similarity_section(similarity_report),
        timeline=timeline,
        pose_2d_reference=build_pose_section(stabilized_reference_frames, timeline),
        pose_2d_user=build_pose_section(stabilized_user_frames, timeline),
        meta=MetaSection(
            schema_version="1.5.0",
            generated_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        ),
    )


def build_similarity_section(report: dict[str, Any]) -> SimilaritySection:
    """PDH 리포트를 외부 공개용 similarity 섹션으로 변환한다."""
    phase_errors = {
        phase_name: {
            joint: float(value)
            for joint, value in report.get(PHASE_REPORT_KEYS[phase_name], {}).get("mae", {}).items()
        }
        for phase_name in PHASE_ORDER
    }
    joint_errors = JointErrorsByPhase(**phase_errors)
    total_score = float(report.get("Overall", {}).get("similarity", {}).get("overall", 0.0))

    worst_phase = "toss"
    worst_phase_avg = -1.0
    worst_joint = "RightElbow"
    worst_joint_error = -1.0
    for phase_name in PHASE_ORDER:
        errors = phase_errors[phase_name]
        if errors:
            average_error = sum(errors.values()) / len(errors)
            if average_error > worst_phase_avg:
                worst_phase_avg = average_error
                worst_phase = phase_name
            joint_name, joint_error = max(errors.items(), key=lambda item: item[1])
            if joint_error > worst_joint_error:
                worst_joint = joint_name
                worst_joint_error = joint_error

    feedback = (
        f"Overall similarity {total_score:.1f}% - biggest issue in {worst_phase} / {worst_joint}"
    )
    return SimilaritySection(
        total_score=total_score,
        worst_phase=worst_phase,
        worst_joint=worst_joint,
        feedback_message=feedback,
        joint_errors_by_phase=joint_errors,
    )


def build_timeline_section(
    aligned_timeline_video_path: Path,
    phase_info: dict[str, dict[str, float | str]],
) -> TimelineSection:
    """Build timeline metadata from aligned phase ranges and timeline-base video."""
    metadata = read_video_metadata(aligned_timeline_video_path)
    frame_times_ms = [
        round(index * 1000.0 / metadata.fps, 3) for index in range(metadata.total_frames)
    ]
    total_duration_ms = round(metadata.total_frames * 1000.0 / metadata.fps, 3)

    phase_ranges: dict[str, PhaseRangeMs] = {}
    phase_starts: dict[str, int] = {}
    for phase_name in PHASE_ORDER:
        start_ms, end_ms = _phase_range_ms(phase_info, phase_name)
        phase_ranges[phase_name] = PhaseRangeMs(start_ms=start_ms, end_ms=end_ms)
        phase_starts[phase_name] = _first_frame_at_or_after(frame_times_ms, start_ms)

    phases: list[TimelinePhase] = []
    for index, phase_name in enumerate(PHASE_ORDER):
        phase_range = phase_ranges[phase_name]
        start_frame = phase_starts[phase_name]
        if index < len(PHASE_ORDER) - 1:
            next_phase = PHASE_ORDER[index + 1]
            end_frame = max(start_frame, phase_starts[next_phase] - 1)
        else:
            end_frame = max(start_frame, metadata.total_frames - 1)

        phases.append(
            TimelinePhase(
                name=phase_name,
                start_frame=start_frame,
                end_frame=end_frame,
                start_ms=phase_range.start_ms,
                end_ms=phase_range.end_ms,
            )
        )

    return TimelineSection(
        fps=metadata.fps,
        total_frames=metadata.total_frames,
        total_duration_ms=total_duration_ms,
        start_frame=0,
        end_frame=max(metadata.total_frames - 1, 0),
        phases=phases,
        frame_times_ms=frame_times_ms,
    )


def build_pose_section(
    dense_pose_frames: list[dict[str, Any]],
    timeline: TimelineSection,
) -> Pose2DSection:
    """정렬된 사용자 영상 프레임 축을 기준으로 pose 섹션을 만든다."""
    frame_map = {int(frame["frame"]): frame for frame in dense_pose_frames}
    pose_frames: list[PoseFrame] = []
    for frame_index, time_ms in enumerate(timeline.frame_times_ms):
        source = frame_map.get(frame_index)
        landmarks_payload = source.get("landmarks", []) if source else []
        landmarks = [
            PoseLandmark(
                x=float(point["x"]),
                y=float(point["y"]),
                z=float(point["z"]),
            )
            for point in landmarks_payload
        ]
        pose_frames.append(
            PoseFrame(
                frame_index=frame_index,
                time_sec=round(time_ms / 1000.0, 6),
                time_ms=time_ms,
                phase=_phase_for_frame(frame_index, timeline.phases),
                landmarks=landmarks,
            )
        )

    return Pose2DSection(
        type="mediapipe_pose_landmarks",
        landmark_count=33,
        coordinate_system=PoseCoordinateSystem(
            x="normalized_by_image_width_0_left_1_right",
            y="normalized_by_image_height_0_top_1_bottom",
            z="relative_depth_from_camera",
        ),
        frames=pose_frames,
    )


def _first_frame_at_or_after(frame_times_ms: list[float], start_ms: float) -> int:
    for index, value in enumerate(frame_times_ms):
        if value >= start_ms:
            return index
    return max(len(frame_times_ms) - 1, 0)


def _phase_ms_value(
    phase_info: dict[str, dict[str, float | str]],
    phase_name: str,
    key: str,
    *,
    default: float = 0.0,
) -> float:
    phase_payload = phase_info.get(phase_name)
    if not isinstance(phase_payload, dict):
        return default

    raw_value = phase_payload.get(key, default)
    try:
        return float(raw_value)
    except (TypeError, ValueError):
        return default


def _phase_range_ms(
    phase_info: dict[str, dict[str, float | str]],
    phase_name: str,
) -> tuple[float, float]:
    start_ms = _phase_ms_value(phase_info, phase_name, "start_ms")
    end_ms = _phase_ms_value(phase_info, phase_name, "end_ms")
    if end_ms < start_ms:
        end_ms = start_ms
    return start_ms, end_ms


def _phase_for_frame(frame_index: int, phases: list[TimelinePhase]) -> str:
    for phase in phases:
        if phase.start_frame <= frame_index <= phase.end_frame:
            return phase.name
    return phases[-1].name if phases else ""


def _build_normalization_config() -> ProportionNormalizationConfig:
    settings = get_settings()
    return ProportionNormalizationConfig(
        enabled=bool(settings.serve_pose_proportion_normalization_enabled),
        ratio_min=float(settings.serve_pose_proportion_ratio_min),
        ratio_max=float(settings.serve_pose_proportion_ratio_max),
    )


def _build_stabilization_config() -> PoseStabilizationConfig:
    settings = get_settings()
    return PoseStabilizationConfig(
        mode=settings.serve_pose_pose_stabilization_mode,
        ratio_min=float(settings.serve_pose_pose_ratio_min),
        ratio_max=float(settings.serve_pose_pose_ratio_max),
        joint_delta_max=float(settings.serve_pose_pose_joint_delta_max),
        interp_max_gap=int(settings.serve_pose_pose_interp_max_gap),
        ema_alpha=float(settings.serve_pose_pose_ema_alpha),
        relax_enabled=bool(settings.serve_pose_pose_relax_enabled),
        relax_backswing_tail_ratio=float(settings.serve_pose_pose_relax_backswing_tail_ratio),
        relax_joint_delta_multiplier=float(settings.serve_pose_pose_relax_joint_delta_multiplier),
        relax_disable_ratio_check=bool(settings.serve_pose_pose_relax_disable_ratio_check),
        relax_ema_alpha=float(settings.serve_pose_pose_relax_ema_alpha),
    )
