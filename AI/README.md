# Wannabe AI

> 🎾 테니스 서브 자세 분석 AI 파이프라인
>
> 프로 선수의 서브 동작과 사용자 영상을 비교하여 정량적 피드백을 제공하는 FastAPI 기반 AI 비디오 분석 서비스입니다.

## ✨ 서비스 소개

이 서비스는 Spring Boot 백엔드와 연동되어 테니스 서브 분석 파이프라인의 AI 영역을 담당합니다. 현재 코드 기준 공개 FastAPI 엔트리포인트는 `ai.apps.serve_pose.main:app`입니다.

대용량 영상 처리와 무거운 AI 추론 작업을 안정적으로 수행하기 위해 비동기 구조를 채택했고, 영상 정규화와 multipart 업로드 오케스트레이션을 조합해 실제 운영 흐름에 가까운 분석 파이프라인을 구성했습니다.

- ⚡ `BackgroundTasks` 기반 비동기 실행으로 API 응답성과 분석 처리를 분리했습니다.
- 🎾 sub 분석에서는 사용자 클립과 기준 선수 영상을 비교해 pose 기반 피드백을 생성합니다.
- 🎯 total 분석에서는 FE가 선택한 선수를 추적하며 서브 구간을 검출합니다.
- 📦 검출된 clip은 multipart 업로드와 callback으로 BE 파이프라인에 다시 연결됩니다.

```text
Spring Boot BE
   │
   ├─ POST /analyses/sub/start
   └─ POST /analyses/total/start
   ▼
FastAPI Router
   ├─ 요청 즉시 202 Accepted 반환
   └─ 실제 처리는 BackgroundTasks로 분리
   ▼
┌────────────────────── AI 파이프라인 ──────────────────────┐
│ sub 분석                                                 │
│   S3 클립 다운로드                                        │
│   -> 기준 영상 조회                                       │
│   -> 필요 시 FPS 정규화                                   │
│   -> pose 추출 / 정렬 / 점수 계산                          │
│   -> sub 완료 callback                                   │
│                                                         │
│ total 분석                                               │
│   전체 영상 다운로드                                       │
│   -> detect_serve 실행                                   │
│   -> clip multipart 업로드(BE)                           │
│   -> total 완료 callback                                 │
└──────────────────────────────────────────────────────────┘
   ▼
BE callback / upload APIs
```

- ⚡ 요청 수신과 실제 분석 실행을 분리한 비동기 구조입니다.
- 🧍 sub 분석은 사용자 클립과 기준 선수 영상을 비교해 pose 기반 결과 JSON을 생성합니다.
- 🎬 total 분석은 전체 영상에서 서브 구간을 검출하고, clip을 다시 BE 업로드 API로 전달합니다.
- 🔔 분석 완료 후에는 BE complete callback으로 상태와 결과를 통보합니다.

## 🧩 핵심 기술

### ⚡ 비동기 기반 논블로킹 API 설계

무거운 AI 추론을 웹 요청 경로에서 분리해, 분석 중에도 API 응답성을 유지하는 구조입니다.

- 무거운 AI 분석 작업으로 인한 병목을 줄이기 위해 FastAPI의 `BackgroundTasks`를 사용했습니다.
- 라우터는 요청 직후 `202 Accepted`를 반환하고, 실제 분석은 백그라운드로 분리해 API 응답성을 유지합니다.
- 이 구조는 영상 다운로드, pose 추출, 점수 계산, callback 전송 같은 긴 작업을 웹 요청 수명주기에서 분리하는 데 초점을 둡니다.

### 🎞️ 유연하고 안정적인 영상 전처리 파이프라인

입력 영상 조건이 달라도 비교 가능한 형태로 정규화해 분석 품질의 일관성을 확보하는 파이프라인입니다.

- 사용자 영상과 기준 영상의 FPS가 다를 경우, 기준 FPS에 맞춰 동적으로 정규화하는 로직을 구현했습니다.
- 정규화 이후 slow-motion 변환, pose 추출, phase 정렬, DTW 기반 점수 계산을 수행해 비교 품질의 일관성을 확보합니다.
- total 분석과 sub 분석을 분리해, 전체 영상 처리와 단일 서브 클립 분석의 책임을 각각 독립적으로 관리합니다.

### 🧭 서브 3구간 판별 로직

서브를 세 구간으로 나눠, 전체 점수뿐 아니라 동작 단계별 차이까지 해석할 수 있게 만든 로직입니다.

- 분석 파이프라인은 서브 동작을 `toss`, `backswing`, `finish` 세 구간으로 나눠 비교합니다.
- 이 구간 분할은 slow-motion pose frame에서 추출한 손목 궤적을 기준으로 수행합니다.
- `toss`는 토스 손목의 `y` 좌표 시계열을 Gaussian smoothing한 뒤 최고점 후보를 찾고, 최고점 직전의 방향 전환 지점부터 최고점까지를 구간으로 사용합니다.
- `backswing`은 토스 이후 타격 손목의 `y` 좌표가 가장 낮아지는 지점을 임팩트 근처로 보고, 그 시점까지를 구간 끝으로 잡습니다.
- `finish`는 임팩트 이후 타격 손목이 충분히 내려오고 속도 변화가 작아지는 시점을 종료 조건으로 사용합니다.

### 👀 YOLO + MediaPipe 조합 기반 포즈 추출

사람 검출과 포즈 추출을 분리해, MediaPipe 단독 처리보다 인식 안정성을 높인 조합입니다.

- 사용자 영상을 곧바로 MediaPipe에 넣지 않고, 먼저 YOLO ONNX 모델로 사람 영역을 찾은 뒤 해당 ROI를 기준으로 pose를 추출합니다.
- sub 분석의 `pose_extract.py`에서는 이전 프레임 box를 활용한 추적 YOLO -> 전체 프레임 YOLO -> full-frame MediaPipe 순서의 fallback 구조를 사용합니다.
- 여기서 MediaPipe가 추출한 pose landmark는 이후 phase 정렬과 DTW 점수 계산의 입력으로 사용됩니다.
- 이 구조는 불필요한 배경 입력을 줄이고 사람 영역 중심으로 pose 후보를 뽑아 인식 안정성을 높이기 위한 설계입니다.
- total 분석의 `detect_serve` 경로도 YOLO person box와 crop-person 옵션을 사용해 clip 검출 정확도를 보강합니다.

### 🧠 사용된 모델

모델은 분석 기능에 따라 사람 탐지와 추적, 자세 추출, 서브 이벤트 판별 단계로 나누어 사용했습니다.

#### 🎯 사람 탐지와 추적

- `YOLO ONNX`: `pose_extract.py`에서는 사람 ROI를 찾고 추적 YOLO -> 전체 프레임 YOLO -> full-frame fallback 흐름의 출발점으로 사용합니다. `detect_serve.py`에서는 사람 box를 검출하고, FE가 선택한 선수 추적과 serve clip crop 기준 box를 만드는 데 사용합니다.

#### 🦴 자세 추출

- `MediaPipe`: `pose_extract.py`에서 pose landmark를 추출하는 핵심 백엔드이며, 추출된 landmark는 이후 phase 정렬과 DTW 점수 계산에 직접 사용됩니다.
- `MoveNet TFLite`: `detect_serve.py`에서 YOLO가 잡은 사람 crop 내부의 17개 키포인트를 추출해 serve 판별용 포즈 입력을 생성합니다.

#### 🎬 서브 이벤트 판별

- `GRU 기반 RNN 모델`(`tennis_rnn.h5`): `detect_serve.py`에서 MoveNet 키포인트를 26차원 feature로 변환한 뒤, 일정 길이 window 시퀀스로 입력받아 serve event를 판별합니다.

### 🧷 FE 선택 좌표 기반 플레이어 추적

FE가 선택한 사람을 seed로 삼아, 여러 사람이 보이는 장면에서도 원하는 선수 기준으로 서브 구간을 추출하는 방식입니다.

- FE는 total 분석 시작 요청의 `player_info`에 `playerId`, `bbox`, `frameTimeMs`를 담아 사용자가 선택한 사람과 시점을 전달합니다.
- AI는 이 값을 `target_seed_*` 형태의 seed tracking 입력으로 정규화한 뒤, `detect_serve` 1차 pass에서 전체 프레임의 YOLO person 후보를 수집합니다.
- 선택 시점 근처 프레임에서 IoU와 중심 거리 기준으로 FE가 고른 사람과 가장 가까운 box를 찾고, 그 box를 기준으로 앞뒤 프레임을 연결해 `tracked_player_boxes`를 만듭니다.
- 2차 pass에서는 이 추적 결과를 강제 person box로 사용해 FE에서 선택한 사람만 따라가며 서브 구간을 추출합니다.
- seed 매칭에 실패하면 `legacy_fallback` 경로로 돌아가 기존 탐지 흐름으로 처리합니다.

### 🪄 지터 억제를 위한 안정화 로직

포즈 좌표와 crop box의 순간적인 흔들림을 후처리로 억제해, 분석 결과를 더 안정적으로 만드는 보정 로직입니다.

- pose 추출 이후에는 좌표 범위를 벗어난 점을 제거하고, 프레임 간 bbox 비율 급변과 관절별 좌표 급변을 이상치로 판단해 무효화합니다.
- 짧은 결측 구간은 선형 보간으로 메우고, 긴 결측은 직전 값을 유지하는 hold 전략으로 처리합니다.
- hybrid/aggressive 모드에서는 EMA smoothing을 적용해 프레임 간 흔들림을 줄이고, aggressive 모드에서는 median filter도 추가로 적용합니다.
- finish 구간과 backswing tail에는 relaxed mask를 적용해 실제 동작 변화와 이상치를 과도하게 혼동하지 않도록 했습니다.
- total 분석의 clip crop 단계에서는 crop window에 EMA(`SERVE_CLIP_CROP_EMA_ALPHA=0.35`)를 적용하고, 마지막 정상 box를 최대 `BBOX_HOLD_FRAMES=8` 프레임까지 재사용해 crop 흔들림을 줄입니다.

### 📦 안정적인 외부 통신 및 대용량 파일 처리

대용량 업로드와 완료 통보를 AI 서버가 직접 제어하면서, 실패 복구 경로까지 포함해 연동 안정성을 높인 구조입니다.

- Spring Boot 백엔드와의 서버 간 통신에는 `X-AI-Key` 기반 인증 헤더를 사용합니다.
- total 분석에서 추출된 clip은 AI 서버가 직접 S3 multipart upload 흐름을 오케스트레이션합니다.
- 구체적으로 `multipart/start -> part upload -> multipart/complete` 순서로 처리하고, 실패 시 `multipart/abort`로 롤백합니다.
- callback 전송에는 timeout과 retry 로직을 두어 네트워크 불안정 상황에서도 완료 통보의 내구성을 높였습니다.

### 🛠️ 개발자 경험과 운영 편의성

운영 로그, 중간 산출물, 로컬 디버그 진입점을 분리해 모델 튜닝과 장애 추적을 쉽게 만든 운영 구조입니다.

- `APP_ENV` 값에 따라 로그 포맷을 분리해, 운영 환경에서는 JSON 로깅을 사용합니다.
- 분석별 workspace와 intermediate JSON, aligned video를 남겨 디버깅과 원인 추적이 쉽도록 구성했습니다.
- `serve_pose_local_debug.py`를 통해 API 서버 없이 로컬 영상만으로 pose 추출, 정렬, 채점 로직을 직접 검증할 수 있습니다.

## 🗺️ 아키텍처 한눈에 보기

```text
BE
 ├─ POST /analyses/total/start ───────────────► AI total 파이프라인
 │                                               ├─ 전체 영상 다운로드
 │                                               ├─ detect_serve 실행
 │                                               ├─ BE로 multipart 업로드
 │                                               └─ total 완료 callback
 │
 └─ POST /analyses/sub/start ─────────────────► AI sub 파이프라인
                                                 ├─ 입력 클립 다운로드
                                                 ├─ 기준 영상 조회
                                                 ├─ 필요 시 FPS 정규화
                                                 ├─ slow video 변환 + pose 추출
                                                 ├─ phase 정렬 + DTW 점수 계산
                                                 └─ sub 완료 callback
```

## 🔄 분석 흐름

### 1. 🎾 sub 분석

1. `POST /analyses/sub/start` 또는 `POST /analyses/sub/{sub_analysis_id}/start` 요청을 받습니다.
2. `DATA_DIR / SERVE_POSE_ANALYSIS_DIR / {sub_analysis_id}` 아래에 workspace를 생성합니다.
3. `s3_bucket`, `s3_key`로 입력 영상을 내려받아 `input.mp4`로 저장합니다.
4. `wannabe_id`를 기준으로 `data/serve_pose/references/<wannabe_id>/reference.mp4`를 조회합니다.
5. 기준 영상과 사용자 영상의 FPS가 다르면 `input_user_normalized.mp4`를 만들어 기준 FPS로 맞춥니다.
6. 두 영상을 slow-motion으로 변환하고 pose를 추출합니다.
7. phase marker 검출, 영상 정렬, DTW 기반 score 계산, callback JSON 생성까지 수행합니다.
8. `{SERVE_POSE_CALLBACK_BASE_URL}/api/v1/analyses/sub/{sub_analysis_id}/complete`로 완료 결과를 전송합니다.
9. 입력 임시 파일과 정규화 결과 파일을 정리합니다.

### 2. 🎬 total 분석

1. `POST /analyses/total/start` 요청을 받습니다.
2. `SERVE_POSE_FORM_ONLY_MODE=true`면 실제 detect/upload 단계를 생략하고 종료합니다.
3. 실제 실행 경로에서는 total 영상을 내려받아 `input_total.mp4`로 저장합니다.
4. `player_info`가 `playerId`, `playerLabel`, `bbox`, `frameTimeMs` 구조를 가지면 FE가 선택한 사람과 시점을 seed tracking 입력으로 정규화합니다.
5. `temp_pdh/tennis-serve-extractor/detect_serve.py`를 동적으로 로드하고, 1차 pass에서 YOLO 후보를 수집한 뒤 seed와 가장 잘 맞는 사람을 매칭합니다.
6. 매칭된 box를 앞뒤 프레임으로 이어 `tracked_player_boxes`를 만들고, 2차 pass에서는 이 box를 따라가며 `detect_serve_result.json`과 `serve_clips/`를 생성합니다.
7. 검출된 clip을 multipart 업로드 폼으로 변환하고 파일 크기 기준으로 `part_count`를 계산합니다.
8. 각 clip마다 `multipart/start` -> presigned URL `PUT` -> `multipart/complete` -> `upload-complete` 순서로 BE에 통보합니다.
9. 모든 clip 처리 후 `POST /api/v1/analyses/total/{total_analysis_id}/complete`로 total 상태를 전송합니다.
10. `clip_upload_manifest.json`을 저장하고 total 입력 영상과 임시 clip 디렉터리를 정리합니다.

## 🧱 핵심 런타임 요구사항

- Python 3.11
- `ffmpeg`, `ffprobe`
- `weights/`
- 기준 영상 디렉터리: `data/serve_pose/references/<wannabe_id>/reference.mp4`

total 분석까지 실제로 수행하려면 아래 파일도 필요합니다.

- `temp_pdh/tennis-serve-extractor/detect_serve.py`
- `temp_pdh/tennis-serve-extractor/movenet.tflite`
- `temp_pdh/tennis-serve-extractor/tennis_rnn.h5`
- `weights/yolo11n.onnx`

## 🚀 실행 방법

### 💻 로컬 API 실행

```powershell
cd AI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-serve-pose.txt
$env:PYTHONPATH = "src"
uvicorn ai.apps.serve_pose.main:app --host 0.0.0.0 --port 8000 --reload
```

### 🐳 Docker 실행

```powershell
cd AI
docker compose up serve-pose-api --build
```

`docker-compose.yml` 기준으로 `serve-pose-api`는 호스트 `8001` 포트를 컨테이너 `8000`에 매핑하고, `.env`, `./data`, `./weights`를 사용합니다.

### 🧪 로컬 디버그 실행

콜백 없이 두 개의 로컬 파일을 직접 비교하려면 `serve_pose_local_debug`를 사용합니다.

```powershell
cd AI
$env:PYTHONPATH = "src"
python -m ai.workers.serve_pose_local_debug `
  --user-video C:/path/to/user.mp4 `
  --reference-video C:/path/to/reference.mp4
```

실행이 끝나면 `analysis_id`, workspace 경로, `analysis_report.json`, aligned video, pose debug video 경로를 stdout으로 출력합니다.

## 🗂️ 디렉터리 구조

```text
AI/
├── src/ai/apps/serve_pose/                  # FastAPI 엔트리포인트, 요청 스키마, sub/total orchestration, BE upload client
├── src/ai/apps/serve_pose/pipeline/         # video normalize/slow, phase 검출, 정렬, pose 추출, 결과 JSON 조립
├── src/ai/core/                             # Settings, 로깅, callback helper
├── src/ai/workers/                          # CLI 엔트리포인트와 로컬 디버그 진입점
├── data/serve_pose/references/              # wannabe 기준 영상 저장 위치
├── data/serve_pose/analyses/                # analysis별 workspace와 결과 산출물 저장 위치
├── weights/                                 # 모델 파일 위치
├── temp_pdh/tennis-serve-extractor/         # total 분석에서 동적으로 로드하는 detect_serve 런타임
├── tests/                                   # router, service, pipeline, upload client 테스트
├── Dockerfile
└── docker-compose.yml
```

### 🧱 주요 컴포넌트

- `src/ai/apps/serve_pose/main.py`
  FastAPI 앱 팩토리, CORS, 공통 예외 처리, `/health` 등록을 담당합니다.
- `src/ai/apps/serve_pose/router.py`
  inbound API 요청을 받고 `BackgroundTasks`에 `run_analysis()` 또는 `run_total_analysis()`를 enqueue합니다.
- `src/ai/apps/serve_pose/service.py`
  sub 분석 본체입니다. S3 다운로드, 기준 영상 조회, FPS 정규화, slow video, pose 추출, scoring, callback 전송을 담당합니다.
- `src/ai/apps/serve_pose/total_service.py`
  total 분석 본체입니다. `detect_serve` 실행, clip manifest 생성, multipart 업로드 orchestration, total complete 통보를 담당합니다.
- `src/ai/apps/serve_pose/upload_client.py`
  BE `/api/v1/videos/*`, `/api/v1/analyses/total/*/complete` 호출용 클라이언트입니다.
- `src/ai/core/config.py`
  환경변수 로딩과 기본값 정의를 담당합니다.
- `src/ai/core/callback.py`
  callback 재시도와 헤더 병합 로직을 담당합니다.
- `src/ai/workers/serve_pose_local_debug.py`
  콜백 없이 로컬 파일만으로 분석 결과와 debug artifact를 확인하는 CLI입니다.

## ✅ 검증

```powershell
cd AI
$env:PYTHONPATH = "src"
ruff check src tests
pytest tests -v
```

## 📎 부록

### A. 📥 AI가 받는 엔드포인트

모든 엔드포인트는 FastAPI 앱에서 열리며, 처리 중 예외가 밖으로 나오면 공통적으로 `500 {"detail": "Internal server error"}`를 반환합니다.

| Method | Path | 요청 본문 | 즉시 응답 |
| --- | --- | --- | --- |
| `GET` | `/health` | 없음 | `200 {"status":"ok"}` |
| `POST` | `/analyses/sub/start` | `sub_analysis_id`, `total_analysis_id`, `s3_bucket`, `s3_key`, `wannabe_id`, `wannabe_name`, `wannabe_handedness` | `202 {"sub_analysis_id":"...","status":"accepted"}` |
| `POST` | `/analyses/sub/{sub_analysis_id}/start` | 위와 동일 | `202 {"sub_analysis_id":"...","status":"accepted"}` |
| `POST` | `/analyses/total/start` | `total_analysis_id`, `s3_bucket`, `s3_key`, `player_info`, `wannabe_id`, `wannabe_name`, `wannabe_handedness` | `202 {"total_analysis_id":"...","status":"accepted"}` |

`POST /analyses/sub/{sub_analysis_id}/start`는 path의 `sub_analysis_id`와 body의 `sub_analysis_id`가 다르면 `422 Unprocessable Content`를 반환합니다.

#### sub 시작 요청 예시

```json
{
  "sub_analysis_id": "aabb1234-e29b-41d4-a716-446655440000",
  "total_analysis_id": "8f2a1b3c-e29b-41d4-a716-446655440000",
  "s3_bucket": "sub",
  "s3_key": "sub/{totalAnalysisId}/{subAnalysisId}/clip_best1.mp4",
  "wannabe_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "wannabe_name": "Carlos Alcaraz",
  "wannabe_handedness": "RIGHT"
}
```

#### total 시작 요청 예시

`player_info`는 코드상 `dict[str, Any]`로 받지만, seed tracking이 활성화되는 권장 형태는 아래와 같습니다.

```json
{
  "total_analysis_id": "8f2a1b3c-e29b-41d4-a716-446655440000",
  "s3_bucket": "total",
  "s3_key": "total/user-1/8f2a1b3c/serve.mp4",
  "player_info": {
    "playerId": "1",
    "playerLabel": "Player 1",
    "bbox": {
      "x": 640,
      "y": 160,
      "width": 280,
      "height": 700
    },
    "frameTimeMs": 3200
  },
  "wannabe_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "wannabe_name": "Carlos Alcaraz",
  "wannabe_handedness": "RIGHT"
}
```

### B. 📤 AI가 호출하는 연동 엔드포인트

아래 outbound 요청은 모두 코드에서 고정 경로로 조합됩니다. `AI_API_KEY`가 설정되어 있으면 요청 헤더에 `X-AI-Key`가 붙습니다.

- `POST {SERVE_POSE_CALLBACK_BASE_URL}/api/v1/analyses/sub/{sub_analysis_id}/complete`
  sub 분석 완료 callback입니다. body는 `status`, `result_json`, `error_message`, `total_clip_count`를 담는 `SubAnalysisCompletePayload`입니다. 응답은 JSON object여야 하며 `status="OK"`, `code=200`, `message`는 문자열, `data=null`이어야 성공으로 인정합니다. 이 callback은 `CALLBACK_TIMEOUT`과 `CALLBACK_MAX_RETRIES`를 따르고, 4xx 응답은 재시도하지 않습니다.
- `POST {SERVE_POSE_BE_BASE_URL}/api/v1/videos/multipart/start`
  total 분석에서 검출한 clip 업로드를 시작할 때 호출합니다. body는 `file_name`, `total_analysis_id`, `part_count`입니다. 응답은 `status="OK"`, `code=200`, `data.analysis_id`, `data.bucket`, `data.s3_key`, `data.upload_id`, `data.parts[]`를 포함해야 합니다.
- `POST {SERVE_POSE_BE_BASE_URL}/api/v1/videos/multipart/complete`
  모든 part 업로드가 끝난 뒤 호출합니다. body는 `upload_id`, `object_key`, `bucket`, `parts[{part_number,e_tag}]`입니다. 응답은 `status="OK"`, `code=200`, `data.object_key`, `data.completed`를 포함해야 합니다.
- `POST {SERVE_POSE_BE_BASE_URL}/api/v1/videos/multipart/abort`
  clip 업로드 실패 시 rollback 용도로 호출합니다. body는 `upload_id`, `object_key`, `bucket`입니다. 응답은 `status="OK"`, `code=200`이면 성공으로 봅니다.
- `POST {SERVE_POSE_BE_BASE_URL}/api/v1/videos/upload-complete`
  multipart complete 이후 후속 분석 파이프라인을 트리거하기 위해 호출합니다. body는 `s3_key`, `upload_type="SUB"`입니다. 응답은 `status="OK"`, `code=200`이면 성공으로 봅니다.
- `POST {SERVE_POSE_BE_BASE_URL}/api/v1/analyses/total/{total_analysis_id}/complete`
  total 분석의 최종 성공 또는 실패 상태를 통보합니다. body는 `status`, `progress_pct`, `error_message`를 담는 `TotalAnalysisCompletePayload`입니다. 응답은 `status="OK"`, `code=200`이면 성공으로 봅니다.

### C. ⚙️ `.env.example` 설명

설명 기준은 `ai.core.config.Settings`입니다. `.env.example`의 주석보다 현재 코드가 우선이며, `.env.example`은 샘플 override 파일로 보는 것이 맞습니다.

#### `.env.example`에 들어 있는 변수

##### 공통 런타임

| 변수 | 코드 기본값 | 설명 |
| --- | --- | --- |
| `APP_ENV` | `dev` | `prod`면 JSON 로그, 그 외에는 일반 텍스트 로그를 사용합니다. |
| `LOG_LEVEL` | `INFO` | 루트 로거 레벨입니다. |
| `CALLBACK_TIMEOUT` | `30` | `send_callback()` / `send_callback_async()`의 기본 타임아웃입니다. |
| `AI_API_KEY` | 없음 | outbound 요청 헤더 `X-AI-Key`에 포함됩니다. `ServePoseUploadClient`는 이 값이 없으면 초기화에 실패합니다. |

##### 경로와 외부 연동

| 변수 | 코드 기본값 | 설명 |
| --- | --- | --- |
| `DATA_DIR` | `data` | reference 영상과 analysis workspace의 루트 디렉터리입니다. Docker에서는 `/app/data`로 override됩니다. |
| `WEIGHTS_DIR` | `weights` | 모델 파일 루트 경로입니다. |
| `SERVE_POSE_CALLBACK_BASE_URL` | 없음 | sub 분석 완료 callback base URL입니다. 비어 있으면 sub 분석 완료 통보 단계에서 예외가 납니다. |
| `SERVE_POSE_BE_BASE_URL` | 없음 | total 분석의 multipart/upload-complete/total-complete 호출에 쓰는 base URL입니다. 비어 있으면 total 분석 업로드 단계에서 예외가 납니다. |
| `S3_ENDPOINT_URL` | 없음 | boto3 S3 client endpoint입니다. |
| `S3_ACCESS_KEY_ID` | 없음 | S3 access key입니다. |
| `S3_SECRET_ACCESS_KEY` | 없음 | S3 secret key입니다. |
| `S3_REGION_NAME` | `us-east-1` | S3 region입니다. |
| `S3_ADDRESSING_STYLE` | `path` | boto3 client의 addressing style입니다. |

##### serve-pose 동작 설정

| 변수 | 코드 기본값 | 설명 |
| --- | --- | --- |
| `SERVE_POSE_FORM_ONLY_MODE` | `true` | total 분석에서 실제 다운로드, detect, upload 단계를 생략할지 결정합니다. `.env.example`의 예시 값은 `false`입니다. |
| `SERVE_POSE_UPLOAD_TIMEOUT` | `30` | `ServePoseUploadClient`가 BE API를 호출할 때 쓰는 timeout입니다. `.env.example`에는 `3600` 예시값이 들어 있습니다. |
| `SERVE_POSE_POSE_STABILIZATION_MODE` | `hybrid` | pose stabilization 모드입니다. 코드상 허용값은 `conservative`, `hybrid`, `aggressive`입니다. |
| `SERVE_POSE_POSE_RATIO_MIN` | `0.5` | stabilization ratio 하한입니다. |
| `SERVE_POSE_POSE_RATIO_MAX` | `1.5` | stabilization ratio 상한입니다. |
| `SERVE_POSE_POSE_JOINT_DELTA_MAX` | `0.25` | joint delta 상한입니다. |
| `SERVE_POSE_POSE_INTERP_MAX_GAP` | `6` | interpolation 최대 gap입니다. |
| `SERVE_POSE_POSE_EMA_ALPHA` | `0.35` | EMA alpha입니다. |
| `SERVE_POSE_POSE_RELAX_ENABLED` | `true` | relax 모드 사용 여부입니다. |
| `SERVE_POSE_POSE_RELAX_BACKSWING_TAIL_RATIO` | `0.30` | relax backswing tail 비율입니다. |
| `SERVE_POSE_POSE_RELAX_JOINT_DELTA_MULTIPLIER` | `3.0` | relax 시 joint delta multiplier입니다. |
| `SERVE_POSE_POSE_RELAX_DISABLE_RATIO_CHECK` | `true` | relax 시 ratio check 비활성화 여부입니다. |
| `SERVE_POSE_POSE_RELAX_EMA_ALPHA` | `0.85` | relax 시 EMA alpha입니다. |

#### `.env.example`에는 없지만 코드 기본값으로 존재하는 설정

| 변수 | 코드 기본값 | 설명 |
| --- | --- | --- |
| `SERVE_POSE_REFERENCE_DIR` | `serve_pose/references` | 기준 영상 하위 디렉터리입니다. 최종 경로는 `DATA_DIR / SERVE_POSE_REFERENCE_DIR / <wannabe_id> / reference.mp4`입니다. |
| `SERVE_POSE_ANALYSIS_DIR` | `serve_pose/analyses` | analysis workspace 하위 디렉터리입니다. |
| `CALLBACK_MAX_RETRIES` | `3` | callback 재시도 횟수입니다. |
| `SERVE_POSE_SLOW_FACTOR` | 없음 | slow-motion 변환 배율입니다. 없으면 입력 영상 FPS 값을 느린 배율로 사용합니다. |
| `SERVE_POSE_PROPORTION_NORMALIZATION_ENABLED` | `true` | 결과 JSON 생성 전에 기준 skeleton을 사용자 skeleton 비율에 맞춰 정규화할지 결정합니다. |
| `SERVE_POSE_PROPORTION_RATIO_MIN` | `0.5` | proportion normalization ratio 하한입니다. |
| `SERVE_POSE_PROPORTION_RATIO_MAX` | `2.0` | proportion normalization ratio 상한입니다. |
| `DOWNLOAD_TIMEOUT` | `120` | `Settings`에는 정의돼 있지만 현재 serve-pose 런타임 경로에서는 직접 참조되지 않습니다. |
