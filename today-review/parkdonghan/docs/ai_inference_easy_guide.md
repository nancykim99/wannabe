# 코드 압축 파일

<aside>

[mediapipe_pose_project.zip](attachment:b22d7e68-210a-4b97-931a-bee595f938b1:mediapipe_pose_project.zip)

</aside>

# input 파일 (다운로드 후 예제로 사용해주세요)

<aside>

[mediapipe_tutorial_input_video.mp4](attachment:ee1ac0f3-fd98-43c0-a9fc-e4de5bb636a5:mediapipe_tutorial_input_video.mp4)

</aside>

## 0) 프로젝트 구조(추천)

아래처럼 파일을 나누면 *AI 개발 흐름*이 훨씬 잘 보임.

```
mediapipe_pose_project/
  README.md
  requirements.txt
  src/
    main.py              # 영상 I/O + 전체 파이프라인
    pose_estimator.py    # "모델 호출/추론" 담당 (MediaPipe Pose 래퍼)
    video_io.py          # VideoCapture/Writer 유틸
```

---

## 1) 가상환경 잡는 방법

### A안) Python venv (가장 무난)

```bash
# 1) 프로젝트 폴더로 이동
cd mediapipe_pose_project

# 2) 가상환경 생성
python -m venv .venv

# 3) 활성화
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# Windows (cmd)
.venv\Scripts\activate.bat
# macOS/Linux
source .venv/bin/activate

# 4) pip 업그레이드 + 설치
python -m pip install --upgrade pip
pip install -r requirements.txt
```

가상환경 종료:

```bash
deactivate
```

### B안) Conda

```bash
conda create -n mp-pose python=3.10 -y
conda activate mp-pose
pip install -r requirements.txt
```

---

## 2) requirements.txt

`requirements.txt`

```
opencv-python>=4.7
mediapipe>=0.10
```

---

## 3) “모델 호출 / 추론”을 분리한 코드

### 3-1) pose_estimator.py (모델 호출 + 추론 담당)

`src/pose_estimator.py`

```python
import cv2
import mediapipe as mp

class PoseEstimator:
    """
    MediaPipe Pose를 '모델'처럼 다루기 위한 래퍼.

    AI 개발 관점에서 보면:
    - __init__(): 모델 초기화/로드(호출)
    - infer(): 입력(frame) -> 추론 -> 결과 반환
    - draw(): 결과를 시각화(스켈레톤 오버레이)
    """

    def __init__(
        self,
        model_complexity: int = 1,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ):
        # ====== (1) 모델 "호출/로드" 파트 ======
        # MediaPipe는 파일을 직접 불러오는 형태가 아니라,
        # Pose(...) 생성 시 내부에서 필요한 모델/그래프를 초기화하고 준비한다.
        self.mp_pose = mp.solutions.pose
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles

        self.pose = self.mp_pose.Pose(
            static_image_mode=False,          # 영상(연속 프레임)용
            model_complexity=model_complexity,# 0/1/2 (가벼움/기본/무거움)
            smooth_landmarks=True,            # 랜드마크 스무딩
            enable_segmentation=False,        # 필요시 True 가능
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )

    def infer(self, frame_bgr):
        """
        ====== (2) 추론(inference) 파트 ======
        입력: OpenCV BGR 프레임
        출력: MediaPipe results (랜드마크 포함)

        AI 관점:
        - 전처리: BGR -> RGB
        - 모델 실행: pose.process(...)
        - 후처리: results.pose_landmarks 사용
        """
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        frame_rgb.flags.writeable = False  # 내부 최적화 힌트
        results = self.pose.process(frame_rgb)
        frame_rgb.flags.writeable = True
        return results

    def draw(self, frame_bgr, results):
        """
        ====== (3) 시각화/후처리 파트 ======
        results에서 랜드마크를 꺼내서 프레임에 스켈레톤을 그린다.
        """
        out = frame_bgr.copy()
        if results.pose_landmarks:
            self.mp_drawing.draw_landmarks(
                out,
                results.pose_landmarks,
                self.mp_pose.POSE_CONNECTIONS,
                landmark_drawing_spec=self.mp_drawing_styles.get_default_pose_landmarks_style(),
            )
        return out

    def close(self):
        """리소스 해제"""
        self.pose.close()
```

---

### 3-2) video_io.py (영상 입출력 유틸)

`src/video_io.py`

```python
import cv2

def open_video(input_path: str):
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open input video: {input_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    return cap, fps, width, height

def open_writer(output_path: str, fps: float, width: int, height: int):
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    if not writer.isOpened():
        raise RuntimeError(f"Failed to open video writer: {output_path}")
    return writer
```

---

### 3-3) main.py (파이프라인 오케스트레이션)

`src/main.py`

```python
import argparse
from pose_estimator import PoseEstimator
from video_io import open_video, open_writer

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-i", "--input", required=True, help="input video path (e.g., input.mp4)")
    parser.add_argument("-o", "--output", required=True, help="output video path (e.g., output.mp4)")
    parser.add_argument("--model_complexity", type=int, default=1, choices=[0, 1, 2])
    parser.add_argument("--min_det_conf", type=float, default=0.5)
    parser.add_argument("--min_track_conf", type=float, default=0.5)
    args = parser.parse_args()

    # ====== 1) Video I/O 준비 ======
    cap, fps, width, height = open_video(args.input)
    writer = open_writer(args.output, fps, width, height)

    # ====== 2) 모델 호출(초기화) ======
    # 여기서 PoseEstimator() 생성이 "모델을 불러온다"에 해당
    estimator = PoseEstimator(
        model_complexity=args.model_complexity,
        min_detection_confidence=args.min_det_conf,
        min_tracking_confidence=args.min_track_conf,
    )

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            # ====== 3) 추론(inference) ======
            results = estimator.infer(frame)

            # ====== 4) 후처리/시각화 ======
            out_frame = estimator.draw(frame, results)

            # ====== 5) 저장 ======
            writer.write(out_frame)

    finally:
        # ====== 6) 자원 해제 ======
        cap.release()
        writer.release()
        estimator.close()

    print(f"Saved to: {args.output}")

if __name__ == "__main__":
    main()
```

---

## 4) 실행 방법

프로젝트 루트에서:

```bash
python -m pip install -r requirements.txt
python src/main.py -i input.mp4 -o output.mp4
```

---

## 5) “AI 개발 흐름” 관점에서 이 코드가 보여주는 것

1. **입력 정의**: 영상/프레임이 모델 입력 단위
2. **전처리**: BGR → RGB (모델이 기대하는 포맷 맞추기)
3. **모델 호출(로드)**: `PoseEstimator.__init__()`에서 그래프/모델 초기화
4. **추론(inference)**: `infer()`에서 `pose.process()`가 실제 모델 실행
5. **후처리**: `results.pose_landmarks`에서 좌표 얻기
6. **시각화/출력**: draw로 오버레이하고 writer로 저장
7. **리소스 관리**: close/release로 누수 방지

---