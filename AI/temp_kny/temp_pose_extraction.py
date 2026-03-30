# 추후 제거 예정 코드
#
import json
import sys

import cv2
import mediapipe as mp

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils


def extract_pose_from_slow(
    video_path: str,
    output_json: str = "pose_output.json",
    crop: tuple | None = None,  # (x1, y1, x2, y2) — None이면 전체 프레임 사용
    upscale: int = 4,  # ROI 업스케일 배율 (원거리 선수 감지율 향상)
) -> None:
    """
    슬로우 영상을 1fps로 샘플링하며 관절 좌표를 추출한다.

    Args:
        video_path  : 슬로우 영상 경로
        output_json : 관절 좌표를 저장할 JSON 파일 경로
        crop        : 관심 영역(ROI) 좌표 (x1, y1, x2, y2).
                      TV 중계처럼 선수가 프레임 일부에만 등장할 때 사용.
        upscale     : ROI를 Mediapipe에 넘기기 전 확대 배율.
                      원거리/소형 인물일수록 높일수록 감지율 향상 (기본 4x).
                      TV 중계 원거리 선수 기준: 4x → 92%, 2x → 90%, 없음 → 88.7%.
    """

    # ── 영상 파일 열기 ────────────────────────────────────────────────────────
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"[ERROR] 영상을 열 수 없습니다: {video_path}")
        sys.exit(1)

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    # 1fps 추출을 위한 프레임 간격
    # 슬로우 영상의 fps만큼 건너뛰어야 초당 1프레임 추출
    step = max(1, round(fps))
    expected = total_frames // step + 1

    print(
        f"[INFO] 영상: {video_path} | FPS: {fps:.1f} | 총 프레임: {total_frames} | 해상도: {w}x{h}"
    )
    print(f"[INFO] 추출 간격: 매 {step}프레임마다 1장 | 예상 추출 프레임: {expected}장")
    if crop:
        print(f"[INFO] 크롭 영역: x={crop[0]}~{crop[2]}, y={crop[1]}~{crop[3]}")
    if upscale > 1:
        print(f"[INFO] ROI 업스케일: {upscale}x")

    results_all = []

    # ── Mediapipe Pose 모델 초기화 ───────────────────────────────────────────
    # min_detection_confidence=0.1: TV 중계 원거리 선수처럼 소형 인물의 감지율 향상을
    #   위해 임계값을 낮춤. 0.3에서 0.1로 변경 시 실패 프레임 17개 중 6개 복구 확인.
    with mp_pose.Pose(
        static_image_mode=True,  # 1fps 샘플링이므로 프레임별 독립 감지
        model_complexity=2,  # 원거리 인물 정확도 우선
        smooth_landmarks=False,  # static 모드에서는 의미 없음
        min_detection_confidence=0.1,
        min_tracking_confidence=0.1,
    ) as pose:
        target_frame = 0  # 다음에 처리할 프레임 번호

        while target_frame < total_frames:
            # 목표 프레임으로 직접 이동 (중간 프레임 디코딩 생략)
            cap.set(cv2.CAP_PROP_POS_FRAMES, target_frame)
            ret, frame = cap.read()
            if not ret:
                break

            timestamp_ms = int(cap.get(cv2.CAP_PROP_POS_MSEC))

            # ── ROI 크롭 적용 ─────────────────────────────────────────────
            roi = frame[crop[1] : crop[3], crop[0] : crop[2]] if crop else frame

            # ── 업스케일 (원거리 선수 감지율 향상) ───────────────────────
            if upscale > 1:
                roi = cv2.resize(
                    roi,
                    (roi.shape[1] * upscale, roi.shape[0] * upscale),
                    interpolation=cv2.INTER_LINEAR,
                )

            # ── BGR → RGB 변환 후 Mediapipe 추론 ─────────────────────────
            rgb = cv2.cvtColor(roi, cv2.COLOR_BGR2RGB)
            result = pose.process(rgb)

            if result.pose_landmarks:
                results_all.append(
                    {
                        "frame": target_frame,
                        "timestamp_ms": timestamp_ms,
                        "detected": True,
                        "landmarks": [
                            {
                                "id": i,
                                "name": mp_pose.PoseLandmark(i).name,
                                "x": lm.x,
                                "y": lm.y,
                                "z": lm.z,
                                "visibility": lm.visibility,
                            }
                            for i, lm in enumerate(result.pose_landmarks.landmark)
                        ],
                    }
                )
            else:
                results_all.append(
                    {
                        "frame": target_frame,
                        "timestamp_ms": timestamp_ms,
                        "detected": False,
                        "landmarks": [],
                    }
                )

            detected = results_all[-1]["detected"]
            print(
                f"  [{len(results_all):3d}] frame={target_frame}  {timestamp_ms}ms  "
                f"detected={detected}"
            )

            # 다음 추출 프레임으로 이동 (1fps 간격)
            target_frame += step

    cap.release()

    # ── JSON 저장 ─────────────────────────────────────────────────────────────
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(results_all, f, ensure_ascii=False, indent=2)

    detected = sum(1 for r in results_all if r["detected"])
    total = len(results_all)
    pct = detected / total * 100 if total else 0
    print(f"\n[DONE] 총 {total}장 처리 | 감지 성공: {detected} ({pct:.1f}%)")
    print(f"[DONE] 결과 저장: {output_json}")
