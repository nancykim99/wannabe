# 개발 가이드

> **대상**: `src/ai/core`, `src/ai/apps/serve_pose`, `src/ai/workers`

---

## 1. `src/ai/core` 공통 인프라

### `core/config.py` 설정 로드

`.env` 파일 또는 환경변수를 자동으로 읽어오는 `Settings` 싱글턴을 제공합니다.

```python
from ai.core.config import get_settings

settings = get_settings()
print(settings.app_env)          # "dev" or "prod"
print(settings.log_level)        # "INFO"
print(settings.callback_timeout) # 30 (초)
```

`get_settings()`는 `@lru_cache`로 캐시되므로 여러 번 호출해도 동일 인스턴스를 반환합니다.

**환경변수 목록**

| 변수 | 기본값 | 설명 |
|---|---|---|
| `APP_ENV` | `dev` | `dev`는 콘솔 로그, `prod`는 JSON 로그 |
| `LOG_LEVEL` | `INFO` | Python logging level |
| `DATA_DIR` | `data` | 입출력 데이터 루트 경로 |
| `WEIGHTS_DIR` | `weights` | 모델 가중치 루트 경로 |
| `CALLBACK_TIMEOUT` | `30` | Spring Boot 콜백 HTTP 타임아웃(초) |
| `CALLBACK_MAX_RETRIES` | `3` | 콜백 실패 시 재시도 횟수 |

---

### `core/logging.py` 로거 생성

```python
from ai.core.logging import get_logger

logger = get_logger(__name__)

logger.info("작업 시작: task_id=%s", task_id)
logger.warning("주의: %s", msg)
logger.exception("예외 발생")  # traceback 자동 포함
```

- `APP_ENV=dev`: `2026-03-09 13:00:00 | INFO | ai.apps.serve_pose.service | 작업 시작 ...`
- `APP_ENV=prod`: `{"ts": "...", "level": "INFO", "logger": "...", "msg": "..."}`

---

### `core/callback.py` 콜백 전송

작업 완료 후 Spring Boot에 결과를 POST합니다. 실패 시 지수 백오프로 재시도합니다.

**FastAPI BackgroundTask 안에서 (비동기)**

```python
from ai.core.callback import send_callback_async

async def run_analysis(callback_url: str, payload: dict[str, object]) -> None:
    await send_callback_async(callback_url, payload)
```

**Docker Worker 안에서 (동기)**

```python
from ai.core.callback import send_callback

success = send_callback(callback_url, payload)
if not success:
    sys.exit(1)
```

---

## 2. `src/ai/apps/serve_pose` FastAPI

### 파일 구조

```text
serve_pose/
- main.py      # FastAPI app factory
- router.py    # POST /analyses/sub/start
- schemas.py   # Request / Response Pydantic models
- service.py   # 분석 흐름 + 완료 callback 전송
```

### 요청/응답 흐름

```text
Spring Boot
  -> POST /analyses/sub/start
       {
         "sub_analysis_id": "aabb1234-e29b-41d4-a716-446655440000",
         "total_analysis_id": "8f2a1b3c-e29b-41d4-a716-446655440000",
         "s3_bucket": "sub",
         "s3_key": "sub/{totalAnalysisId}/{subAnalysisId}/clip_best1.mp4",
         "wannabe_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
         "wannabe_name": "Carlos Alcaraz",
         "wannabe_handedness": "RIGHT"
       }
  <- 202 Accepted
       { "sub_analysis_id": "aabb1234-e29b-41d4-a716-446655440000", "status": "accepted" }

(BackgroundTasks로 분석 수행)

AI -> POST {SERVE_POSE_CALLBACK_BASE_URL}/api/v1/analyses/sub/{sub_analysis_id}/complete
       {
         "status": "SUCCEEDED",
         "result_json": { ... serve-pose analysis result ... },
         "error_message": null
       }

실패 시
       {
         "status": "FAILED",
         "result_json": null,
         "error_message": "error details"
       }
```

### 개발 서버 실행

```bash
# 방법 1
PYTHONPATH=src uvicorn ai.apps.serve_pose.main:app --reload

# 방법 2
bash scripts/run_dev.sh serve_pose 8001
```

### 서비스 callback payload 생성 예시

```python
from ai.apps.serve_pose.schemas import SubAnalysisCompletePayload

try:
    result_json = _execute_sub_analysis(...)
    payload = SubAnalysisCompletePayload.success(result_json)
except Exception as exc:
    payload = SubAnalysisCompletePayload.failure(str(exc))

await send_callback_async(
    complete_callback_url,
    payload.model_dump(),
    api_key_header_name="X-AI-Key",
    retry_on_client_errors=False,
)
```

---

## 3. `src/ai/workers` Docker Worker (CLI)

FastAPI 없이 컨테이너/CLI에서 직접 실행하는 워커 진입점입니다.

### 실행 방법

**로컬 실행**

```bash
PYTHONPATH=src python -m ai.workers.serve_pose_worker \
    --video data/test/serve_pose/sample.mp4 \
    --callback-url http://localhost:8080/api/callback \
    --fps 30
```

**Docker 실행**

```bash
# FastAPI 모드 (기본)
docker run -p 8001:8000 wannabe-ai

# Worker 모드
docker run wannabe-ai \
    python -m ai.workers.serve_pose_worker \
    --video /app/data/test/sample.mp4 \
    --callback-url http://spring-boot:8080/api/callback
```

### worker callback payload 예시

```json
{
  "status": "SUCCEEDED",
  "result_json": {
    "output_path": "outputs/<task_id>/result.json"
  },
  "error_message": null
}
```

### `service.py` vs `worker.py` 비교

| | `apps/serve_pose/service.py` | `workers/serve_pose_worker.py` |
|---|---|---|
| 실행 방식 | FastAPI `BackgroundTasks` | CLI (`--video`, `--callback-url`) |
| callback 호출 방식 | `send_callback_async` (비동기) | `send_callback` (동기) |
| callback URL 결정 | `SERVE_POSE_CALLBACK_BASE_URL` + 고정 경로 조합 | CLI 인자 `--callback-url` |
| callback payload 스키마 | `SubAnalysisCompletePayload` | `SubAnalysisCompletePayload` |
| `result_json` 내용 | 전체 분석 결과(JSON) | `{"output_path": ".../result.json"}` |
