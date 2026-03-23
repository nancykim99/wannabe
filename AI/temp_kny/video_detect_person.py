import json
import sys

import cv2
import numpy as np
from ultralytics import YOLO


def _intersects(a: dict, b: dict) -> bool:
    """두 바운딩박스가 한 픽셀이라도 겹치면 True를 반환한다."""
    return a["x1"] < b["x2"] and a["x2"] > b["x1"] and a["y1"] < b["y2"] and a["y2"] > b["y1"]


def _iou(a: dict, b: dict) -> float:
    """두 바운딩박스의 IoU(Intersection over Union)를 반환한다."""
    ix1 = max(a["x1"], b["x1"])
    iy1 = max(a["y1"], b["y1"])
    ix2 = min(a["x2"], b["x2"])
    iy2 = min(a["y2"], b["y2"])
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    if inter == 0:
        return 0.0
    area_a = (a["x2"] - a["x1"]) * (a["y2"] - a["y1"])
    area_b = (b["x2"] - b["x1"]) * (b["y2"] - b["y1"])
    return inter / (area_a + area_b - inter)


def _write_crop_frame(
    writer: cv2.VideoWriter, frame: np.ndarray, user: dict, crop_size: tuple
) -> None:
    """user bbox 기준으로 크롭하여 VideoWriter에 한 프레임 저장한다."""
    px1 = int(user["x1"])
    py1 = int(user["y1"])
    px2 = int(user["x2"])
    py2 = int(user["y2"])
    person_w = px2 - px1
    person_h = py2 - py1
    left_margin = person_w // 4
    crop_h_src = person_h * 2
    crop_w_src = int(crop_h_src * 9 / 20)
    crop_x = px1 - left_margin
    crop_y = py1 - person_h // 2
    crop_w, crop_h = crop_size
    crop = _extract_crop(frame, crop_x, crop_y, crop_w_src, crop_h_src)
    writer.write(cv2.resize(crop, (crop_w, crop_h)))


def _extract_crop(frame: np.ndarray, x: int, y: int, cw: int, ch: int) -> np.ndarray:
    """
    프레임에서 (x, y) 기준 cw×ch 크기로 잘라낸다.
    영상 경계 밖 영역은 검정으로 채운다.
    """
    fh, fw = frame.shape[:2]
    canvas = np.zeros((ch, cw, 3), dtype=np.uint8)

    src_x1 = max(0, x)
    src_y1 = max(0, y)
    src_x2 = min(fw, x + cw)
    src_y2 = min(fh, y + ch)

    dst_x1 = src_x1 - x
    dst_y1 = src_y1 - y
    dst_x2 = dst_x1 + (src_x2 - src_x1)
    dst_y2 = dst_y1 + (src_y2 - src_y1)

    canvas[dst_y1:dst_y2, dst_x1:dst_x2] = frame[src_y1:src_y2, src_x1:src_x2]
    return canvas


def detect_person_from_slow(
    video_path: str,
    fe_bbox: dict,  # FE에서 전달된 사용자 바운딩박스 {"x1":..,"y1":..,"x2":..,"y2":..}
    fe_timestamp_ms: int,  # FE 썸네일 타임스탬프 (ms)
    output_json: str = "person_detection.json",
    output_crop_video: str = "person_crop.mp4",  # 크롭 영상 저장 경로
    crop_size: tuple = (360, 800),  # 크롭 영상 출력 해상도 (width, height) — Galaxy 9:20 비율
    model_name: str = "yolo11n.pt",  # yolo11n / yolo11s / yolo11m / yolo11l / yolo11x
    conf_threshold: float = 0.3,
    save_annotated: bool = False,  # True면 바운딩박스 그린 프레임을 images/ 에 저장
) -> None:
    """
    슬로우 영상의 매 프레임에서 YOLO 트래킹으로 사용자를 인식하고 추적한다.

    흐름:
        1. 프레임 0부터 model.track(persist=True)으로 트래킹을 시작한다.
           타임스탬프 이전 프레임은 버퍼에 임시 저장한다.
        2. 타임스탬프 프레임 도달 시 FE bbox와 겹치는 트랙을 찾아 user_track_id를 확정한다.
           확정 즉시 버퍼의 이전 프레임을 소급 처리해 크롭 영상에 저장한다.
        3. 이후 모든 프레임에서 user_track_id로 사용자를 추적한다.

    Args:
        video_path      : 슬로우 영상 경로 (video_slow.py 출력물)
        fe_bbox         : FE AI가 인식한 사용자 바운딩박스 좌표
                          {"x1": int, "y1": int, "x2": int, "y2": int}
        fe_timestamp_ms : FE 썸네일 타임스탬프 (ms)
        output_json     : 인식 결과를 저장할 JSON 파일 경로
        output_crop_video : 사용자 크롭 영상 저장 경로
        crop_size         : 크롭 영상 해상도 (width, height), 기본 (256, 512)
        model_name        : 사용할 YOLO 모델 (없으면 자동 다운로드)
        conf_threshold    : 바운딩박스 최소 신뢰도
        save_annotated    : True면 어노테이션된 프레임 이미지를 함께 저장
    """

    PERSON_CLASS_ID = 0  # COCO 기준 person 클래스

    # ── FE 바운딩박스 파싱 ────────────────────────────────────────────────────
    bx1 = int(fe_bbox["x1"])
    by1 = int(fe_bbox["y1"])
    bx2 = int(fe_bbox["x2"])
    by2 = int(fe_bbox["y2"])
    fe = {"x1": bx1, "y1": by1, "x2": bx2, "y2": by2}
    print(f"[INFO] FE 바운딩박스: x1={bx1}, y1={by1}, x2={bx2}, y2={by2}")

    # ── 영상 파일 열기 ────────────────────────────────────────────────────────
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"[ERROR] 영상을 열 수 없습니다: {video_path}")
        sys.exit(1)

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(
        f"[INFO] 영상: {video_path} | 총 프레임: {total_frames} | 해상도: {w}x{h} | FPS: {fps:.1f}"
    )

    # ── YOLO 모델 로드 ───────────────────────────────────────────────────────
    print(f"[INFO] YOLO 모델 로드: {model_name}")
    model = YOLO(model_name)

    # ── 어노테이션 이미지 저장 폴더 ──────────────────────────────────────────
    if save_annotated:
        import os

        save_dir = output_json.replace(".json", "_images")
        os.makedirs(save_dir, exist_ok=True)
        print(f"[INFO] 어노테이션 이미지 저장 폴더: {save_dir}")

    # 타임스탬프에 해당하는 프레임 번호 계산
    ts_frame_idx = int(fe_timestamp_ms / 1000 * fps)
    track_start_message = (
        "[INFO] 트래킹 시작 (frame 0 →) | "
        f"사용자 확정 예정 프레임: {ts_frame_idx} ({fe_timestamp_ms}ms)"
    )
    print(track_start_message)

    # ── 크롭 영상 VideoWriter 초기화 ─────────────────────────────────────────
    crop_w, crop_h = crop_size
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    crop_writer = cv2.VideoWriter(output_crop_video, fourcc, fps, (crop_w, crop_h))
    print(f"[INFO] 크롭 영상 저장 경로: {output_crop_video} ({crop_w}x{crop_h})")

    results_all = []
    frame_idx = 0
    user_track_id = None  # 사용자로 확정된 트랙 ID
    last_user_bbox = None  # 직전 프레임의 사용자 bbox (재매칭용)
    REMATCH_IOU_THRESHOLD = 0.3  # 재매칭 허용 최소 IoU
    # user_track_id 확정 전 프레임 임시 저장:
    # (frame, all_persons, timestamp_ms, frame_idx)
    frame_buffer = []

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
            persist=True,  # 프레임 간 트랙 상태 유지
            verbose=False,
        )[0]

        # 탐지된 모든 사람 파싱 (트랙 ID 포함)
        all_persons = []
        if track_result.boxes.id is not None:
            for box, track_id in zip(track_result.boxes, track_result.boxes.id, strict=False):
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                all_persons.append(
                    {
                        "track_id": int(track_id),
                        "x1": round(x1, 1),
                        "y1": round(y1, 1),
                        "x2": round(x2, 1),
                        "y2": round(y2, 1),
                        "conf": round(float(box.conf[0]), 4),
                    }
                )

        # ── user_track_id 미확정 + ts_frame_idx 이전 → 버퍼에 저장 후 스킵 ──
        if user_track_id is None and frame_idx < ts_frame_idx:
            frame_buffer.append((frame.copy(), all_persons, timestamp_ms, frame_idx))
            frame_idx += 1
            continue

        # ── Step 3. 타임스탬프 프레임 도달 시 user_track_id 확정 ─────────────
        if user_track_id is None and frame_idx == ts_frame_idx:
            matched = [p for p in all_persons if _intersects(p, fe)]
            if matched:
                user_track_id = matched[0]["track_id"]
                print(f"[INFO] 사용자 track_id 확정 → {user_track_id} (frame={frame_idx})")

                # ★ 버퍼 flush: ts_frame_idx 이전 프레임 소급 처리
                for buf_frame, buf_persons, buf_ts, buf_idx in frame_buffer:
                    buf_user = next(
                        (p for p in buf_persons if p["track_id"] == user_track_id), None
                    )
                    if buf_user is not None:
                        last_user_bbox = buf_user
                        _write_crop_frame(crop_writer, buf_frame, buf_user, crop_size)
                    results_all.append(
                        {
                            "frame": buf_idx,
                            "timestamp_ms": buf_ts,
                            "user_detected": buf_user is not None,
                            "user_track_id": user_track_id,
                            "user": buf_user,
                            "all_person_count": len(buf_persons),
                            "all_persons": buf_persons,
                        }
                    )
                    print(
                        f"  [BUF] frame={buf_idx}  {buf_ts}ms  "
                        f"user_detected={buf_user is not None}  track_id={user_track_id}"
                    )
                frame_buffer.clear()
            else:
                print(f"[WARN] 타임스탬프 프레임({frame_idx})에서 사용자 트랙을 찾지 못했습니다.")
                frame_buffer.clear()

        # ── Step 4. 이후 모든 프레임: track_id로 사용자 추적 + 재매칭 ─────────
        user = None
        if user_track_id is not None:
            # 1차: 기존 track_id로 탐색
            for p in all_persons:
                if p["track_id"] == user_track_id:
                    user = p
                    break

            # 2차: track_id를 잃었을 때 → 직전 bbox와 IoU 가장 높은 사람으로 재매칭
            if user is None and last_user_bbox is not None and all_persons:
                best_iou, best_p = 0.0, None
                for p in all_persons:
                    score = _iou(p, last_user_bbox)
                    if score > best_iou:
                        best_iou, best_p = score, p

                if best_iou >= REMATCH_IOU_THRESHOLD:
                    old_id = user_track_id
                    user_track_id = best_p["track_id"]
                    user = best_p
                    print(
                        f"  [REMATCH] frame={frame_idx} track_id {old_id} "
                        f"→ {user_track_id} (IoU={best_iou:.2f})"
                    )

        # 사용자 bbox 갱신 (다음 프레임 재매칭을 위해)
        if user is not None:
            last_user_bbox = user

        results_all.append(
            {
                "frame": frame_idx,
                "timestamp_ms": timestamp_ms,
                "user_detected": user is not None,
                "user_track_id": user_track_id,
                "user": user,
                "all_person_count": len(all_persons),
                "all_persons": all_persons,
            }
        )

        # ── 크롭 영상 저장 ───────────────────────────────────────────────
        if user is not None:
            _write_crop_frame(crop_writer, frame, user, crop_size)

        # ── 어노테이션 이미지 저장 ────────────────────────────────────────
        if save_annotated:
            annotated = track_result.plot()
            img_path = f"{save_dir}/frame_{frame_idx:06d}.jpg"
            cv2.imwrite(img_path, annotated)

        print(
            f"  [{len(results_all):3d}] frame={frame_idx}  {timestamp_ms}ms  "
            f"user_detected={user is not None}  track_id={user_track_id}"
        )

        frame_idx += 1

    cap.release()
    crop_writer.release()

    # ── JSON 저장 ─────────────────────────────────────────────────────────────
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(results_all, f, ensure_ascii=False, indent=2)

    detected = sum(1 for r in results_all if r["user_detected"])
    total = len(results_all)
    pct = detected / total * 100 if total else 0
    print(f"\n[DONE] 총 {total}장 처리 | 사용자 추적 성공: {detected} ({pct:.1f}%)")
    print(f"[DONE] 결과 저장: {output_json}")
    print(f"[DONE] 크롭 영상 저장: {output_crop_video}")


if __name__ == "__main__":
    detect_person_from_slow(
        video_path="output_slow.mp4",
        fe_bbox={"x1": 100, "y1": 50, "x2": 300, "y2": 500},
        fe_timestamp_ms=3000,
        output_json="person_detection.json",
        output_crop_video="person_crop.mp4",
        save_annotated=False,
    )
