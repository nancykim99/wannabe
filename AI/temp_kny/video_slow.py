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

def slow_video(input_path: str, output_path: str) -> None:
    """
    영상을 fps배 슬로우로 변환한다.
    배속은 get_fps()로 자동 계산 (30fps → 30배 슬로우).

    Args:
        input_path  : 원본 영상 경로
        output_path : 슬로우 영상 저장 경로
    """

    # ── fps 추출 → 슬로우 배속 결정 ──────────────────────────────────────────
    get_fps(input_path)  # fps 확인 로그 출력
    factor = 5
    
    # ── 음성 트랙 존재 여부 확인 ─────────────────────────────────────────────
    probe = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-select_streams", "a:0",
            "-show_entries", "stream=codec_type",
            "-of", "default=noprint_wrappers=1",
            input_path,
        ],
        capture_output=True, text=True,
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
        "ffmpeg", "-y", # 파일 덮어쓰기
        "-i", input_path, # 입력 파일 경로
        "-vf", f"setpts={factor:.1f}*PTS", # 각 프레임 표시된 시각
         *(["-af", "atempo=0.5,atempo=0.4"] if has_audio else ["-an"]), # 음성 있으면, 음성도 같이 슬로우 처린
        "-c:v", "libx264", # 출력 코덱 : H.264
        "-crf", "18", # 화질 설정 : 18 (거의 무손실)
        output_path,
    ]

    print(f"\n[INFO] {factor:.0f}배 슬로우 변환 중...")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"[ERROR] ffmpeg 실패:\n{result.stderr[-500:]}")
        sys.exit(1)

    size_mb = os.path.getsize(output_path) / (1024 * 1024)
    print(f"[DONE] 저장 완료: {output_path}  ({size_mb:.1f} MB)")


