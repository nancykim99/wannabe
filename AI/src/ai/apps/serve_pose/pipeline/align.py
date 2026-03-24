from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

from ai.apps.serve_pose.pipeline.phase import ms_to_ts
from ai.apps.serve_pose.pipeline.video import file_size_kb, run_media_command
from ai.core.logging import get_logger

logger = get_logger(__name__)

SEGMENTS = [
    ("toss", "toss_start", "toss_end"),
    ("backswing", "backswing_start", "backswing_end"),
    ("finish", "finish_start", "finish_end"),
]
SLOW_DEBUG_NAME_SUFFIX = "_slow_debug"


@dataclass(slots=True)
class AlignmentOutputPaths:
    """Output paths for a single alignment run."""

    user_aligned_path: Path
    reference_aligned_path: Path
    phase_info_path: Path


@dataclass(slots=True)
class AlignmentArtifacts:
    """Alignment outputs plus the aligned phase metadata."""

    user_aligned_path: Path
    reference_aligned_path: Path
    phase_info: dict[str, dict[str, float | str]]
    phase_info_path: Path


def build_alignment_output_paths(
    output_dir: Path,
    *,
    name_suffix: str = "",
) -> AlignmentOutputPaths:
    """Return the aligned output paths for the given suffix."""
    return AlignmentOutputPaths(
        user_aligned_path=output_dir / f"output_aligned{name_suffix}.mp4",
        reference_aligned_path=output_dir / f"output2_aligned{name_suffix}.mp4",
        phase_info_path=output_dir / f"aligned_timestamps{name_suffix}.json",
    )


def align_videos(
    ref_phases: dict[str, dict[str, float | str]],
    ref_video: Path,
    target_phases: dict[str, dict[str, float | str]],
    target_video: Path,
    output_dir: Path,
    *,
    fps: float,
    name_suffix: str = "",
) -> AlignmentArtifacts:
    """Align videos whose phase timestamps already match the input video time base."""
    output_dir.mkdir(parents=True, exist_ok=True)

    ref_clips: list[Path] = []
    target_clips: list[Path] = []
    phase_durations: dict[str, float] = {phase_name: 0.0 for phase_name, _, _ in SEGMENTS}

    for phase_name, start_key, end_key in SEGMENTS:
        ref_duration_ms = _duration_ms(ref_phases, start_key, end_key)
        target_duration_ms = _duration_ms(target_phases, start_key, end_key)
        if ref_duration_ms <= 0:
            logger.warning(
                "기준 구간 길이가 0 이하라 정렬을 건너뜀: phase=%s",
                phase_name,
            )
            continue

        speed_ratio = target_duration_ms / ref_duration_ms if target_duration_ms > 0 else 1.0
        logger.info(
            "구간 정렬 수행: phase=%s ref_ms=%.3f target_ms=%.3f speed=%.3f",
            phase_name,
            ref_duration_ms,
            target_duration_ms,
            speed_ratio,
        )

        ref_clip_path = _build_phase_clip_path(
            output_dir,
            phase_name,
            "ref",
            name_suffix=name_suffix,
        )
        target_clip_path = _build_phase_clip_path(
            output_dir,
            phase_name,
            "target",
            name_suffix=name_suffix,
        )

        _clip_segment(
            ref_video,
            float(ref_phases[start_key]["timestamp_ms"]),
            ref_duration_ms,
            ref_clip_path,
            fps=fps,
            speed=1.0,
        )
        ref_clips.append(ref_clip_path)
        phase_durations[phase_name] = ref_duration_ms

        if target_duration_ms > 0:
            _clip_segment(
                target_video,
                float(target_phases[start_key]["timestamp_ms"]),
                target_duration_ms,
                target_clip_path,
                fps=fps,
                speed=speed_ratio,
            )
            target_clips.append(target_clip_path)

    if not ref_clips or not target_clips:
        raise RuntimeError("Unable to align videos because one or more clip sets are empty")

    output_paths = build_alignment_output_paths(output_dir, name_suffix=name_suffix)
    _concat_clips(ref_clips, output_paths.reference_aligned_path)
    _concat_clips(target_clips, output_paths.user_aligned_path)

    elapsed_ms = 0.0
    phase_info: dict[str, dict[str, float | str]] = {}
    for phase_name, _, _ in SEGMENTS:
        duration_ms = max(float(phase_durations.get(phase_name, 0.0)), 0.0)
        phase_info[phase_name] = {
            "start_ms": elapsed_ms,
            "end_ms": elapsed_ms + duration_ms,
            "start": ms_to_ts(elapsed_ms, fps),
            "end": ms_to_ts(elapsed_ms + duration_ms, fps),
        }
        elapsed_ms += duration_ms

    output_paths.phase_info_path.write_text(
        json.dumps(phase_info, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info(
        "정렬 산출물 생성 완료: user=%s ref=%s timestamps=%s",
        output_paths.user_aligned_path,
        output_paths.reference_aligned_path,
        output_paths.phase_info_path,
    )
    return AlignmentArtifacts(
        user_aligned_path=output_paths.user_aligned_path,
        reference_aligned_path=output_paths.reference_aligned_path,
        phase_info=phase_info,
        phase_info_path=output_paths.phase_info_path,
    )


def _duration_ms(
    phases: dict[str, dict[str, float | str]],
    start_key: str,
    end_key: str,
) -> float:
    return float(phases[end_key]["timestamp_ms"]) - float(phases[start_key]["timestamp_ms"])


def _clip_segment(
    video_path: Path,
    start_ms: float,
    duration_ms: float,
    output_path: Path,
    *,
    fps: float,
    speed: float,
) -> None:
    if duration_ms <= 0:
        raise RuntimeError(f"Invalid segment duration for {output_path.name}")

    pts_scale = 1.0 / speed if speed > 0 else 1.0
    normalized_fps = max(fps, 1.0)
    run_media_command(
        [
            "ffmpeg",
            "-y",
            "-ss",
            f"{start_ms / 1000.0:.3f}",
            "-t",
            f"{duration_ms / 1000.0:.3f}",
            "-i",
            str(video_path),
            "-filter:v",
            f"setpts={pts_scale:.6f}*PTS,fps={normalized_fps:.6f}",
            "-an",
            "-c:v",
            "libx264",
            "-avoid_negative_ts",
            "make_zero",
            str(output_path),
        ],
        description=f"clip {output_path.name}",
    )
    _ensure_has_video_stream(output_path, description=f"clip {output_path.name}")
    logger.info(
        "정렬 클립 생성 완료: path=%s size_kb=%d speed=%.3f",
        output_path,
        file_size_kb(output_path),
        speed,
    )


def _concat_clips(clip_paths: list[Path], output_path: Path) -> None:
    if not clip_paths:
        raise RuntimeError(f"Cannot concat empty clip list for {output_path.name}")

    invalid_clips = [clip_path for clip_path in clip_paths if _count_video_streams(clip_path) <= 0]
    if invalid_clips:
        invalid_names = ", ".join(clip_path.name for clip_path in invalid_clips)
        raise RuntimeError(
            f"Cannot concat streamless clips for {output_path.name}: {invalid_names}"
        )

    concat_list_path = output_path.with_suffix(output_path.suffix + ".list.txt")
    concat_list_path.write_text(
        "".join(f"file '{clip_path.resolve()}'\n" for clip_path in clip_paths),
        encoding="utf-8",
    )
    try:
        run_media_command(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_list_path),
                "-c",
                "copy",
                str(output_path),
            ],
            description=f"concat {output_path.name}",
        )
    finally:
        concat_list_path.unlink(missing_ok=True)
    _ensure_has_video_stream(output_path, description=f"concat {output_path.name}")
    logger.info(
        "병합 정렬 영상 생성 완료: path=%s size_kb=%d",
        output_path,
        file_size_kb(output_path),
    )


def _build_phase_clip_path(
    output_dir: Path,
    phase_name: str,
    role: str,
    *,
    name_suffix: str = "",
) -> Path:
    return output_dir / f"{phase_name}_{role}{name_suffix}.mp4"


def _count_video_streams(video_path: Path) -> int:
    try:
        completed = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v",
                "-show_entries",
                "stream=index",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(video_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(f"Missing ffprobe dependency while probing {video_path.name}") from exc

    if completed.returncode != 0:
        stderr = completed.stderr.strip()[-500:]
        raise RuntimeError(f"ffprobe failed for {video_path.name}: {stderr}")

    return sum(1 for line in completed.stdout.splitlines() if line.strip())


def _ensure_has_video_stream(video_path: Path, *, description: str) -> None:
    if _count_video_streams(video_path) <= 0:
        raise RuntimeError(f"{description} produced no video stream: {video_path}")
