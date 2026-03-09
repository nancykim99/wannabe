import json
import sys

import cv2


def load_video(
    video_path: str,
    output_json: str = "video_meta.json",
) -> dict:
    """
    영상 파일을 열고 메타데이터를 추출해 JSON으로 저장한다.

    Args:
        video_path  : 입력 영상 경로 (.mp4 등)
        output_json : 메타데이터를 저장할 JSON 파일 경로

    Returns:
        메타데이터 딕셔너리
    """

    # ── 영상 파일 열기 ────────────────────────────────────────────────────────
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"[ERROR] 영상을 열 수 없습니다: {video_path}")
        sys.exit(1)

    # ── 메타데이터 추출 ───────────────────────────────────────────────────────
    fps          = cap.get(cv2.CAP_PROP_FPS)                # 초당 프레임 수
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))   # 전체 프레임 수
    width        = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))   # 가로 해상도 (px)
    height       = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))  # 세로 해상도 (px)
    duration_ms  = int(total_frames / fps * 1000) if fps > 0 else 0  # 영상 전체 길이 (ms)

    cap.release()  # 메타데이터 읽기 완료, 파일 핸들 반환

    # ── 결과 구성 ─────────────────────────────────────────────────────────────
    meta = {
        "video_path":   video_path,
        "fps":          fps,
        "total_frames": total_frames,
        "width":        width,
        "height":       height,
        "duration_ms":  duration_ms,
    }

    print(f"[INFO] 영상 경로: {video_path}")
    print(f"[INFO] FPS: {fps:.1f} | 총 프레임: {total_frames} | 해상도: {width}x{height} | 길이: {duration_ms}ms")

    # ── JSON 저장 ─────────────────────────────────────────────────────────────
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(f"[DONE] 메타데이터 저장: {output_json}")

    return meta


# ── CLI 진입점 ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용법: python video_input.py <영상경로> [출력json]")
        sys.exit(1)

    video  = sys.argv[1]
    output = sys.argv[2] if len(sys.argv) > 2 else "video_meta.json"

    load_video(video, output)
