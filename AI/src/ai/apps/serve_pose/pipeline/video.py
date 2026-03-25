from __future__ import annotations

import os
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from ai.core.config import get_settings
from ai.core.logging import get_logger

logger = get_logger(__name__)


@dataclass(slots=True)
class VideoMetadata:
    """로컬 영상 파일에서 읽어온 기본 메타데이터."""

    fps: float
    total_frames: int
    width: int
    height: int

    @property
    def duration_ms(self) -> float:
        if self.fps <= 0:
            return 0.0
        return float(self.total_frames) * 1000.0 / self.fps


@dataclass(slots=True)
class SlowVideoMetadata:
    """슬로우 영상 변환 시 실제 적용된 파라미터."""

    original_fps: float
    slow_factor: float
    has_audio: bool


def read_video_metadata(video_path: Path) -> VideoMetadata:
    """로컬 영상에서 FPS, 프레임 수, 해상도를 읽는다."""
    import cv2

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Unable to open video: {video_path}")

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    finally:
        cap.release()

    if fps <= 0:
        raise RuntimeError(f"Invalid FPS for video: {video_path}")

    metadata = VideoMetadata(
        fps=fps,
        total_frames=total_frames,
        width=width,
        height=height,
    )
    logger.info(
        "영상 메타데이터 읽기 완료: path=%s fps=%.3f frames=%d size=%dx%d",
        video_path,
        metadata.fps,
        metadata.total_frames,
        metadata.width,
        metadata.height,
    )
    return metadata


def run_media_command(command: Sequence[str], *, description: str) -> None:
    """ffmpeg/ffprobe 명령을 실행하고 실패 시 예외를 발생시킨다."""
    rendered = " ".join(str(part) for part in command)
    logger.info("미디어 명령 실행: description=%s command=%s", description, rendered)
    try:
        completed = subprocess.run(
            [str(part) for part in command],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(f"Missing media dependency while running {description}") from exc

    if completed.returncode != 0:
        stderr = completed.stderr.strip()[-500:]
        raise RuntimeError(f"{description} failed: {stderr}")


def _probe_has_audio(video_path: Path) -> bool:
    try:
        completed = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=codec_type",
                "-of",
                "default=noprint_wrappers=1",
                str(video_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("Missing ffprobe dependency") from exc
    return completed.returncode == 0 and "codec_type=audio" in completed.stdout


def _atempo_chain(factor: float) -> str:
    rate = 1.0 / factor
    filters: list[str] = []
    while rate < 0.5:
        filters.append("atempo=0.5")
        rate /= 0.5
    filters.append(f"atempo={rate:.6f}")
    return ",".join(filters)


def _resolve_slow_factor(original_fps: float, *, slow_factor: float | None) -> float:
    configured_slow_factor = get_settings().serve_pose_slow_factor
    resolved_slow_factor = (
        slow_factor
        if slow_factor is not None
        else configured_slow_factor
        if configured_slow_factor is not None
        else original_fps
    )
    if resolved_slow_factor <= 0:
        raise RuntimeError(
            f"Invalid slow factor: {resolved_slow_factor}. Expected a positive number."
        )
    return resolved_slow_factor


def slow_video(
    input_path: Path,
    output_path: Path,
    *,
    slow_factor: float | None = None,
) -> SlowVideoMetadata:
    """원본 영상을 슬로우 모션 영상으로 변환한다."""
    metadata = read_video_metadata(input_path)
    factor = _resolve_slow_factor(metadata.fps, slow_factor=slow_factor)
    has_audio = _probe_has_audio(input_path)

    command: list[str] = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
        "-vf",
        f"setpts={factor:.6f}*PTS",
    ]
    if has_audio:
        command.extend(["-af", _atempo_chain(factor)])
    else:
        command.append("-an")
    command.extend(["-c:v", "libx264", "-crf", "18", str(output_path)])

    run_media_command(command, description=f"slow-video transform for {input_path.name}")
    output_size_kb = output_path.stat().st_size // 1024 if output_path.exists() else -1
    logger.info(
        "슬로우 영상 생성 완료: input=%s output=%s original_fps=%.3f slow_factor=%.3f size_kb=%d",
        input_path,
        output_path,
        metadata.fps,
        factor,
        output_size_kb,
    )
    return SlowVideoMetadata(
        original_fps=metadata.fps,
        slow_factor=factor,
        has_audio=has_audio,
    )


def normalize_video_fps(
    input_path: Path,
    output_path: Path,
    *,
    target_fps: float,
) -> VideoMetadata:
    """영상 FPS를 지정한 값으로 정규화한 결과를 반환한다."""
    if target_fps <= 0:
        raise RuntimeError(f"Invalid normalize target fps: {target_fps}")

    run_media_command(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(input_path),
            "-vf",
            f"fps={target_fps:.6f}",
            "-an",
            "-c:v",
            "libx264",
            "-crf",
            "18",
            str(output_path),
        ],
        description=f"fps normalize for {input_path.name}",
    )
    metadata = read_video_metadata(output_path)
    output_size_kb = output_path.stat().st_size // 1024 if output_path.exists() else -1
    logger.info(
        "FPS normalize completed: input_path=%s output_path=%s "
        "target_fps=%.3f actual_fps=%.3f size_kb=%d",
        input_path,
        output_path,
        target_fps,
        metadata.fps,
        output_size_kb,
    )
    return metadata


def file_size_kb(path: Path) -> int:
    """logging에 사용할 파일 크기를 KB 단위로 반환한다."""
    return os.path.getsize(path) // 1024
