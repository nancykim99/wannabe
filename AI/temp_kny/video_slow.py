import json
import os
import subprocess
import sys

import cv2


def get_fps(video_path: str) -> float:
    """
    영상 파일을 열고 fps를 반환한다.

    Args:
        video_path : 입력 영상 경로 (.mp4 등)

    Returns:
        fps (float) — 테니스 영상의 슬로우 배속 계산에 사용
    """

    # ── 영상 파일 열기 ────────────────────────────────────────────────────────
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"[ERROR] 영상을 열 수 없습니다: {video_path}")
        sys.exit(1)

    # ── fps 추출 ──────────────────────────────────────────────────────────────
    fps = cap.get(cv2.CAP_PROP_FPS)

    cap.release()  # 파일 핸들 반환

    print(f"[INFO] 영상: {video_path} | FPS: {fps:.1f}")
    print(f"[INFO] 권장 슬로우 배속: {int(fps)}배 (factor={int(fps)})")

    return fps


def _atempo_chain(factor: float) -> str:
    """
    atempo 필터는 0.5~2.0 범위만 지원하므로,
    큰 슬로우 배속은 0.5씩 체이닝해 처리한다.
    예: 30배 슬로우 → 1/30 ≈ 0.033 → atempo=0.5,atempo=0.5,...,atempo=0.5,atempo=X
    """
    # 슬로우 배속을 atempo 비율로 변환
    # atempo는 재생 속도 비율 → 슬로우는 1/factor
    # 예: 30배 슬로우 → rate = 1/30 ≈ 0.0333
    rate = 1.0 / factor

    filters = []

    # atempo는 0.5 미만을 지원하지 않으므로
    # rate가 0.5보다 작은 동안 atempo=0.5를 반복 체이닝하고
    # rate를 0.5로 나눠 범위 안으로 올라올 때까지 반복
    # 예: rate=0.0333 → 0.5 체이닝 후 0.0666 → 또 체이닝 후 0.1333 → ... → 0.5 이상이 될 때까지
    while rate < 0.5:
        filters.append("atempo=0.5")
        rate /= 0.5  # 0.5로 나눔 = 2를 곱함 → rate를 2배씩 키워 0.5 이상으로 끌어올림

    # 최종 나머지 rate를 마지막 atempo 필터로 추가
    filters.append(f"atempo={rate:.6f}")

    # 쉼표로 연결해 ffmpeg -af 인수로 전달 가능한 문자열 반환
    # 예: "atempo=0.5,atempo=0.5,atempo=0.266667"
    return ",".join(filters)


def slow_video(input_path: str, output_path: str) -> None:
    """
    영상을 fps배 슬로우로 변환한다.
    배속은 get_fps()로 자동 계산 (30fps → 30배 슬로우).

    Args:
        input_path  : 원본 영상 경로
        output_path : 슬로우 영상 저장 경로
    """

    # ── fps 추출 → 슬로우 배속 결정 ──────────────────────────────────────────
    fps = get_fps(input_path)
    factor = fps

    cap = cv2.VideoCapture(input_path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()

    original_duration_sec = total_frames / fps  # 원본 영상 길이 (초)
    slowed_duration_sec = original_duration_sec * factor  # 슬로우 영상 길이 (초)
    frames_at_1fps = int(slowed_duration_sec)  # 슬로우 영상에서 1fps 추출 시 프레임 수

    # ── 음성 트랙 존재 여부 확인 ─────────────────────────────────────────────
    probe = subprocess.run(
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
            input_path,
        ],
        capture_output=True,
        text=True,
    )
    has_audio = "codec_type=audio" in probe.stdout
    print(f"[INFO] 음성 트랙: {'있음' if has_audio else '없음'}")

    # ── ffmpeg 슬로우 변환 ────────────────────────────────────────────────────
    # setpts=N*PTS  : 영상을 N배 슬로우
    # atempo        : 음성을 N배 슬로우 (0.5~2.0 범위만 지원)
    #                 5배 슬로우(1/5=0.2)는 범위 초과 → atempo=0.5,atempo=0.4 체이닝
    #                 (0.5 × 0.4 = 0.2 = 1/5배속)
    # -crf 18       : 거의 무손실 품질
    cmd = [
        "ffmpeg",
        "-y",  # 파일 덮어쓰기
        "-i",
        input_path,  # 입력 파일 경로
        "-vf",
        f"setpts={factor:.1f}*PTS",  # 각 프레임 표시된 시각
        *(
            ["-af", _atempo_chain(factor)] if has_audio else ["-an"]
        ),  # 음성 있으면, 음성도 같이 슬로우 처린
        "-c:v",
        "libx264",  # 출력 코덱 : H.264
        "-crf",
        "18",  # 화질 설정 : 18 (거의 무손실)
        output_path,
    ]

    print(f"\n[INFO] {factor:.0f}배 슬로우 변환 중...")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"[ERROR] ffmpeg 실패:\n{result.stderr[-500:]}")
        sys.exit(1)

    size_mb = os.path.getsize(output_path) / (1024 * 1024)
    print(f"[DONE] 저장 완료: {output_path}  ({size_mb:.1f} MB)")

    # ── 메타데이터 JSON 저장 ──────────────────────────────────────────────────
    meta = {
        "input_path": input_path,  # 입력된 영상
        "output_path": output_path,  # 출력된 영상 : 슬로우 처리 된
        "original_fps": fps,  # 기존 fps
        "slow_factor": factor,  # 슬로우 배속
        "total_frames": total_frames,  # 영상 기존 프레임 수
        "original_duration_sec": original_duration_sec,  # 기존 영상 길이
        "slowed_duration_sec": slowed_duration_sec,  # 배속 처리된 영상 길이
        "frames_at_1fps": frames_at_1fps,  # 슬로우 영상을 1fps로 추출 시 나오는 프레임 수
    }

    meta_path = os.path.splitext(output_path)[0] + "_meta.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(f"[DONE] 메타데이터 저장: {meta_path}")
    print(f"[INFO] 슬로우 영상 1fps 추출 시 프레임 수: {frames_at_1fps}장")
