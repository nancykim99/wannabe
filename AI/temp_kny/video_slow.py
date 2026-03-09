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
