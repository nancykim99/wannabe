import json
import sys

import cv2
from ultralytics import YOLO


def detect_person_from_slow(
    video_path: str,
    output_json: str = "person_detection.json",
    model_name: str = "yolo11n.pt",   # yolo11n / yolo11s / yolo11m / yolo11l / yolo11x
    conf_threshold: float = 0.3,
    save_annotated: bool = False,      # True면 바운딩박스 그린 프레임을 images/ 에 저장
) -> None:
    """
    슬로우 영상을 1fps로 샘플링하며 YOLO로 사람을 인식한다.

    Args:
        video_path      : 슬로우 영상 경로 (video_slow.py 출력물)
        output_json     : 인식 결과를 저장할 JSON 파일 경로
        model_name      : 사용할 YOLO 모델 (없으면 자동 다운로드)
        conf_threshold  : 바운딩박스 최소 신뢰도
        save_annotated  : True면 어노테이션된 프레임 이미지를 함께 저장
    """

    PERSON_CLASS_ID = 0  # COCO 기준 person 클래스

    # ── 영상 파일 열기 ────────────────────────────────────────────────────────
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"[ERROR] 영상을 열 수 없습니다: {video_path}")
        sys.exit(1)

    fps          = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w            = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h            = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    # 1fps 추출을 위한 프레임 간격
    step     = max(1, round(fps))
    expected = total_frames // step + 1

    print(f"[INFO] 영상: {video_path} | FPS: {fps:.1f} | 총 프레임: {total_frames} | 해상도: {w}x{h}")
    print(f"[INFO] 추출 간격: 매 {step}프레임마다 1장 | 예상 추출 프레임: {expected}장")

    # ── YOLO 모델 로드 ───────────────────────────────────────────────────────
    print(f"[INFO] YOLO 모델 로드: {model_name}")
    model = YOLO(model_name)

    # ── 어노테이션 이미지 저장 폴더 ──────────────────────────────────────────
    if save_annotated:
        import os
        save_dir = output_json.replace(".json", "_images")
        os.makedirs(save_dir, exist_ok=True)
        print(f"[INFO] 어노테이션 이미지 저장 폴더: {save_dir}")

    results_all = []
    target_frame = 0

    while target_frame < total_frames:
        # 목표 프레임으로 직접 이동 (중간 프레임 디코딩 생략)
        cap.set(cv2.CAP_PROP_POS_FRAMES, target_frame)
        ret, frame = cap.read()
        if not ret:
            break

        timestamp_ms = int(cap.get(cv2.CAP_PROP_POS_MSEC))

        # ── YOLO 추론 (person 클래스만) ───────────────────────────────────
        yolo_result = model(frame, classes=[PERSON_CLASS_ID], conf=conf_threshold, verbose=False)[0]

        persons = []
        for box in yolo_result.boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            persons.append({
                "x1":   round(x1, 1),
                "y1":   round(y1, 1),
                "x2":   round(x2, 1),
                "y2":   round(y2, 1),
                "conf": round(float(box.conf[0]), 4),
            })

        results_all.append({
            "frame":        target_frame,
            "timestamp_ms": timestamp_ms,
            "detected":     len(persons) > 0,
            "person_count": len(persons),
            "persons":      persons,
        })

        # ── 어노테이션 이미지 저장 ────────────────────────────────────────
        if save_annotated:
            annotated = yolo_result.plot()
            img_path = f"{save_dir}/frame_{target_frame:06d}.jpg"
            cv2.imwrite(img_path, annotated)

        print(f"  [{len(results_all):3d}] frame={target_frame}  {timestamp_ms}ms  persons={len(persons)}")

        target_frame += step

    cap.release()

    # ── JSON 저장 ─────────────────────────────────────────────────────────────
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(results_all, f, ensure_ascii=False, indent=2)

    detected = sum(1 for r in results_all if r["detected"])
    total    = len(results_all)
    pct      = detected / total * 100 if total else 0
    print(f"\n[DONE] 총 {total}장 처리 | 사람 감지 성공: {detected} ({pct:.1f}%)")
    print(f"[DONE] 결과 저장: {output_json}")


if __name__ == "__main__":
    detect_person_from_slow(
        video_path="output_slow.mp4",
        output_json="person_detection.json",
        save_annotated=True,
    )
