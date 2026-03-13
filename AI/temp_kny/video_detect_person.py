import json
import sys

import cv2
from ultralytics import YOLO


def _intersects(a: dict, b: dict) -> bool:
    """두 바운딩박스가 한 픽셀이라도 겹치면 True를 반환한다."""
    return a["x1"] < b["x2"] and a["x2"] > b["x1"] and \
           a["y1"] < b["y2"] and a["y2"] > b["y1"]


def detect_person_from_slow(
    video_path: str,
    fe_bbox: dict,                     # FE에서 전달된 사용자 바운딩박스 {"x1":..,"y1":..,"x2":..,"y2":..}
    output_json: str = "person_detection.json",
    model_name: str = "yolo11n.pt",   # yolo11n / yolo11s / yolo11m / yolo11l / yolo11x
    conf_threshold: float = 0.3,
    save_annotated: bool = False,      # True면 바운딩박스 그린 프레임을 images/ 에 저장
) -> None:
    """
    슬로우 영상의 매 프레임에서 YOLO 트래킹으로 사용자를 인식하고 추적한다.

    흐름:
        1. 매 프레임 전체에 model.track()으로 트랙 ID를 부여하며 사람을 탐지한다.
        2. user_track_id가 아직 없으면 FE bbox와 겹치는 박스를 사용자로 확정하고 ID를 저장한다.
        3. user_track_id가 확정된 이후엔 해당 ID를 가진 박스를 사용자로 추적한다.

    Args:
        video_path      : 슬로우 영상 경로 (video_slow.py 출력물)
        fe_bbox         : FE AI가 인식한 사용자 바운딩박스 좌표
                          {"x1": int, "y1": int, "x2": int, "y2": int}
        output_json     : 인식 결과를 저장할 JSON 파일 경로
        model_name      : 사용할 YOLO 모델 (없으면 자동 다운로드)
        conf_threshold  : 바운딩박스 최소 신뢰도
        save_annotated  : True면 어노테이션된 프레임 이미지를 함께 저장
    """

    PERSON_CLASS_ID = 0  # COCO 기준 person 클래스

    # ── FE 바운딩박스 파싱 ────────────────────────────────────────────────────
    bx1 = int(fe_bbox["x1"])
    by1 = int(fe_bbox["y1"])
    bx2 = int(fe_bbox["x2"])
    by2 = int(fe_bbox["y2"])
    fe  = {"x1": bx1, "y1": by1, "x2": bx2, "y2": by2}
    print(f"[INFO] FE 바운딩박스: x1={bx1}, y1={by1}, x2={bx2}, y2={by2}")

    # ── 영상 파일 열기 ────────────────────────────────────────────────────────
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"[ERROR] 영상을 열 수 없습니다: {video_path}")
        sys.exit(1)

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w            = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h            = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    print(f"[INFO] 영상: {video_path} | 총 프레임: {total_frames} | 해상도: {w}x{h}")

    # ── YOLO 모델 로드 ───────────────────────────────────────────────────────
    print(f"[INFO] YOLO 모델 로드: {model_name}")
    model = YOLO(model_name)

    # ── 어노테이션 이미지 저장 폴더 ──────────────────────────────────────────
    if save_annotated:
        import os
        save_dir = output_json.replace(".json", "_images")
        os.makedirs(save_dir, exist_ok=True)
        print(f"[INFO] 어노테이션 이미지 저장 폴더: {save_dir}")

    results_all  = []
    frame_idx    = 0
    user_track_id = None  # 사용자로 확정된 트랙 ID (None이면 아직 미확정)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        timestamp_ms = int(cap.get(cv2.CAP_PROP_POS_MSEC))

        # ── YOLO 트래킹 (전체 프레임, persist=True로 트랙 ID 유지) ──────────
        track_result = model.track(
            frame,
            classes=[PERSON_CLASS_ID],
            conf=conf_threshold,
            persist=True,   # 프레임 간 트랙 상태 유지
            verbose=False,
        )[0]

        # 탐지된 모든 사람 파싱 (트랙 ID 포함)
        all_persons = []
        if track_result.boxes.id is not None:
            for box, track_id in zip(track_result.boxes, track_result.boxes.id):
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                all_persons.append({
                    "track_id": int(track_id),
                    "x1":       round(x1, 1),
                    "y1":       round(y1, 1),
                    "x2":       round(x2, 1),
                    "y2":       round(y2, 1),
                    "conf":     round(float(box.conf[0]), 4),
                })

        # ── 사용자 트래킹 ────────────────────────────────────────────────────
        user = None

        if user_track_id is None:
            # Step 1. 아직 사용자 미확정 → FE bbox와 겹치는 박스를 사용자로 확정
            crop        = frame[by1:by2, bx1:bx2]
            crop_result = model(crop, classes=[PERSON_CLASS_ID], conf=conf_threshold, verbose=False)[0]
            person_in_fe_bbox = len(crop_result.boxes) > 0

            if person_in_fe_bbox:
                matched = [p for p in all_persons if _intersects(p, fe)]
                if matched:
                    user          = matched[0]
                    user_track_id = user["track_id"]
                    print(f"[INFO] 사용자 확정 → track_id={user_track_id} (frame={frame_idx})")
        else:
            # Step 2. 사용자 확정 이후 → track_id로 추적
            for p in all_persons:
                if p["track_id"] == user_track_id:
                    user = p
                    break

        results_all.append({
            "frame":          frame_idx,
            "timestamp_ms":   timestamp_ms,
            "user_detected":  user is not None,
            "user_track_id":  user_track_id,
            "user":           user,
            "all_person_count": len(all_persons),
            "all_persons":    all_persons,
        })

        # ── 어노테이션 이미지 저장 ────────────────────────────────────────
        if save_annotated:
            annotated = track_result.plot()
            img_path  = f"{save_dir}/frame_{frame_idx:06d}.jpg"
            cv2.imwrite(img_path, annotated)

        print(f"  [{len(results_all):3d}] frame={frame_idx}  {timestamp_ms}ms  user_detected={user is not None}  track_id={user_track_id}")

        frame_idx += 1

    cap.release()

    # ── JSON 저장 ─────────────────────────────────────────────────────────────
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(results_all, f, ensure_ascii=False, indent=2)

    detected = sum(1 for r in results_all if r["user_detected"])
    total    = len(results_all)
    pct      = detected / total * 100 if total else 0
    print(f"\n[DONE] 총 {total}장 처리 | 사용자 추적 성공: {detected} ({pct:.1f}%)")
    print(f"[DONE] 결과 저장: {output_json}")


if __name__ == "__main__":
    detect_person_from_slow(
        video_path="output_slow.mp4",
        fe_bbox={"x1": 100, "y1": 50, "x2": 300, "y2": 500},
        output_json="person_detection.json",
        save_annotated=True,
    )
