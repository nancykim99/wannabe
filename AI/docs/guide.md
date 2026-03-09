# 개발 가이드

> **대상**: `src/ai/core`, `src/ai/apps/serve_pose`, `src/ai/workers`

---

## 1. `src/ai/core` — 공통 인프라

### `core/config.py` — 설정 로드

`.env` 파일 또는 환경변수를 자동으로 읽어오는 `Settings` 싱글턴을 제공합니다.

```python
from ai.core.config import get_settings

settings = get_settings()
print(settings.app_env)         # "dev" or "prod"
print(settings.log_level)       # "INFO"
print(settings.callback_timeout) # 30 (초)
```

> `get_settings()`는 `@lru_cache`로 캐시되므로 여러 번 호출해도 동일 인스턴스를 반환합니다.

**환경변수 목록**

| 변수 | 기본값 | 설명 |
|------|--------|------|
| `APP_ENV` | `dev` | `dev` → 콘솔 로그, `prod` → JSON 로그 |
| `LOG_LEVEL` | `INFO` | Python logging level |
| `DATA_DIR` | `data` | 입출력 데이터 루트 경로 |
| `WEIGHTS_DIR` | `weights` | 모델 가중치 루트 경로 |
| `CALLBACK_TIMEOUT` | `30` | Spring Boot 콜백 HTTP 타임아웃 (초) |
| `CALLBACK_MAX_RETRIES` | `3` | 콜백 실패 시 재시도 횟수 |

---

### `core/logging.py` — 로거 생성

```python
from ai.core.logging import get_logger

logger = get_logger(__name__)

logger.info("작업 시작: task_id=%s", task_id)
logger.warning("주의: %s", msg)
logger.exception("예외 발생")  # traceback 자동 포함
```

- `APP_ENV=dev` → `2026-03-09 13:00:00 | INFO | ai.apps.serve_pose.service | 작업 시작 ...`
- `APP_ENV=prod` → `{"ts": "...", "level": "INFO", "logger": "...", "msg": "..."}`

---

### `core/callback.py` — Spring Boot 콜백 전송

작업 완료 후 Spring Boot에 결과를 POST합니다. 실패 시 지수 백오프로 재시도합니다.

**FastAPI BackgroundTask 안에서 (비동기)**

```python
from ai.core.callback import send_callback_async

async def run_analysis(task_id: str, callback_url: str) -> None:
    result = {"task_id": task_id, "status": "completed"}
    await send_callback_async(callback_url, result)
```

**Docker Worker 안에서 (동기)**

```python
from ai.core.callback import send_callback

success = send_callback(callback_url, result)
if not success:
    sys.exit(1)
```

---

## 2. `src/ai/apps/serve_pose` — FastAPI 앱

### 파일 구조

```
serve_pose/
├── main.py     # FastAPI app factory (진입점)
├── router.py   # POST /serve-pose/analyze
├── schemas.py  # Request / Response Pydantic 모델
└── service.py  # 분석 로직 + 콜백 호출
```

### 요청 흐름

```
Spring Boot
  └─ POST /serve-pose/analyze
       {
         "video_path": "data/test/serve_pose/sample.mp4",
         "callback_url": "http://spring-boot:8080/api/callback",
         "fps": 30.0
       }
  ←─ 202 Accepted
       { "task_id": "abc123", "status": "accepted" }

(백그라운드 처리 중...)

AI ─► POST http://spring-boot:8080/api/callback
       {
         "task_id": "abc123",
         "status": "completed",
         "output_path": "outputs/abc123/result.json"
       }
```

### 개발 서버 실행

```bash
# 방법 1
PYTHONPATH=src uvicorn ai.apps.serve_pose.main:app --reload

# 방법 2
bash scripts/run_dev.sh serve_pose 8001
```

### 실제 파이프라인 연결 방법

`service.py`의 TODO 위치에 분석 코드를 삽입합니다:

```python
# service.py
async def run_analysis(task_id, video_path, callback_url, fps):
    try:
        # ── TODO 위치 ─────────────────────────────────────────
        from ai.pipelines.serve_pose_pipeline import run_pipeline
        output_path = run_pipeline(video_path=video_path, fps=fps)
        # ─────────────────────────────────────────────────────
        result = ServePoseResult(task_id=task_id, status="completed", output_path=output_path)
    except Exception as exc:
        result = ServePoseResult(task_id=task_id, status="failed", error=str(exc))

    await send_callback_async(callback_url, result.model_dump())
```

---

## 3. `src/ai/workers` — Docker Worker (CLI)

FastAPI 없이 컨테이너에서 직접 실행하는 진입점입니다.

### 실행 방법

**로컬 직접 실행**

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

# Worker 모드 (CMD 오버라이드)
docker run wannabe-ai \
    python -m ai.workers.serve_pose_worker \
    --video /app/data/test/sample.mp4 \
    --callback-url http://spring-boot:8080/api/callback
```

### `service.py` vs `worker.py` 차이

| | `apps/serve_pose/service.py` | `workers/serve_pose_worker.py` |
|---|---|---|
| **호출 방식** | FastAPI BackgroundTasks | CLI (`--video`, `--callback-url`) |
| **콜백** | `send_callback_async` (비동기) | `send_callback` (동기) |
| **용도** | REST API 서버 모드 | Docker worker / 배치 처리 |

두 파일의 **핵심 비즈니스 로직은 동일** — 나중에 공통 pipeline 함수로 분리 예정.
