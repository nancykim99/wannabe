# 테니스 서브 검출기 CLI

이 도구는 단일 입력 영상에서 테니스 서브 이벤트를 검출하고, 결과를 JSON으로 저장합니다.
필요하면 디버그 영상(오버레이/크롭)과 서브 클립도 함께 생성합니다.

## 1) 필요한 파일

필수 파일
- 입력 영상: `--video`로 전달하는 비디오 파일
- YOLO 인물 검출 모델(ONNX): 기본값 `AI/weights/yolo11n.onnx`
- MoveNet 모델(TFLite): 기본값 `AI/temp_pdh/tennis-serve-extractor/movenet.tflite`
- 서브 분류 RNN 모델(H5): 기본값 `AI/temp_pdh/tennis-serve-extractor/tennis_rnn.h5`

선택 파일/경로
- 결과 JSON 경로: `--json-out` (기본값 `serve_result.json`)
- 디버그 오버레이 영상 경로: `--debug-video-out`
- 디버그 크롭 영상 경로: `--debug-crop-video-out`
- 서브 클립 출력 디렉터리: `--serve-clips-dir`

## 2) 실행 환경

권장 사항
- TensorFlow 2.15 계열 사용 권장: `tensorflow-cpu>=2.15,<2.16`
- 필요 패키지 설치: `AI/requirements-serve-pose.txt`

예시
```bash
python -m pip install -r AI/requirements-serve-pose.txt
```

## 3) 실행 방법

기본 실행
```bash
python AI/temp_pdh/tennis-serve-extractor/detect_serve.py \
  --video AI/temp_pdh/tennis-serve-extractor/reference.mp4 \
  --yolo AI/weights/yolo11n.onnx \
  --movenet AI/temp_pdh/tennis-serve-extractor/movenet.tflite \
  --rnn AI/temp_pdh/tennis-serve-extractor/tennis_rnn.h5 \
  --json-out AI/temp_pdh/tennis-serve-extractor/serve_result.json
```

디버그 영상 + 서브 클립 생성
```bash
python AI/temp_pdh/tennis-serve-extractor/detect_serve.py \
  --video AI/temp_pdh/tennis-serve-extractor/reference.mp4 \
  --debug-video-out AI/temp_pdh/tennis-serve-extractor/debug_overlay.mp4 \
  --debug-crop-video-out AI/temp_pdh/tennis-serve-extractor/debug_overlay_pose_crop.mp4 \
  --serve-clips-dir AI/temp_pdh/tennis-serve-extractor/clips
```

## 4) 내부 처리 과정

1. 런타임 의존성(OpenCV/TensorFlow/ONNX Runtime)과 입력 파일 존재 여부를 확인합니다.
2. YOLO, MoveNet, RNN 모델을 로드합니다.
3. 프레임 루프에서 YOLO로 인물을 찾고, 추적 박스 우선 + 전체 프레임 fallback으로 후보를 선택합니다.
4. BBox gate/hold 로직으로 박스 품질을 안정화합니다.
5. MoveNet으로 포즈를 추출하고 torso 유효성 검사를 통과한 프레임만 특징 벡터를 만듭니다.
6. `window_size` 단위로 RNN 추론을 수행해 서브 확률을 계산합니다.
7. `threshold`와 `cooldown-frames` 조건을 만족하면 서브 이벤트(`serve_events`)를 기록합니다.
8. 옵션이 있으면 디버그 오버레이 영상과 크롭 디버그 영상을 저장합니다.
9. `--serve-clips-dir`가 있으면 이벤트 프레임 기준 구간으로 서브 클립을 생성합니다.
   - 구간 규칙: `clip_start = frame_id - 70`, `clip_end = frame_id + 20`
   - 영상 범위를 벗어나면 경계 보정(clamp)하고, 유효하지 않으면 `skipped_reason`을 기록합니다.
10. 결과를 JSON으로 저장하고 콘솔 요약을 출력합니다.

## 5) 주요 옵션

- `--video` (필수): 입력 영상 경로
- `--yolo`: YOLO ONNX 경로
- `--movenet`: MoveNet TFLite 경로
- `--rnn`: RNN(.h5) 경로
- `--json-out`: 결과 JSON 출력 경로
- `--window-size`: RNN 윈도우 길이(유효 프레임 수)
- `--threshold`: 서브 이벤트 확률 임계값
- `--cooldown-frames`: 이벤트 최소 간격 프레임
- `--left-handed`: 좌타 반전 처리
- `--input-scale {auto,0_255,0_1}`: MoveNet 입력 스케일
- `--debug-video-out`: 오버레이 디버그 영상 출력 경로
- `--debug-crop-video-out`: 크롭 디버그 영상 출력 경로
- `--serve-clips-dir`: 서브 클립 출력 디렉터리

## 6) 결과물

기본 결과물
- JSON 파일 1개 (`--json-out`)

선택 결과물
- 오버레이 디버그 영상 (`--debug-video-out`)
- 크롭 디버그 영상 (`--debug-crop-video-out`)
- 서브 클립 다중 파일 (`--serve-clips-dir`)

JSON 주요 필드
- `serve_detected`
- `serve_count`
- `serve_events`
- `max_serve_probability`
- `frame_count`
- `valid_frame_count`
- `window_count`
- `window_size`
- `threshold`
- `cooldown_frames`
- `left_handed`
- `input_scale`
- `insufficient_data`
- `insufficient_reason`
- `yolo_model_path`
- `yolo_detected_frames`
- `yolo_missed_frames`
- `bbox_rejected_frames`
- `hold_used_frames`
- `pose_rejected_frames`
- `debug_video_out`
- `debug_crop_video_out`
- `serve_clips`

`serve_clips` 원소 필드
- `event_frame_id`
- `clip_start_frame`
- `clip_end_frame`
- `clip_path`
- `skipped_reason`

참고
- `valid_frame_count < window_size`이면 `insufficient_data=true`로 표시됩니다.
- 이 경우 `serve_detected`는 `false`로 강제됩니다.
- `--serve-clips-dir` 미지정 시 `serve_clips`는 빈 배열입니다.
