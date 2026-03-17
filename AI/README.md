# Wannabe AI

테니스 AI 서비스 — **서브 자세 Pose 추출** & **경기 스코어 자동 측정**

## 요구사항

- Python 3.11
- [Conda](https://docs.conda.io/) (가상환경 관리)
- Docker

## 로컬 셋업

```bash
# 1. Conda 환경 생성
conda create -n wannabe-ai python=3.11 -y
conda activate wannabe-ai

# 2. 의존성 설치 (serve-pose 예시)
pip install -r requirements-serve-pose.txt

# 3. 개발 서버 실행
PYTHONPATH=src uvicorn ai.apps.serve_pose.main:app --reload
# 또는
bash scripts/run_dev.sh serve_pose 8000
```

## Docker 실행

```bash
# docker-compose
docker-compose up serve-pose-api

# Worker 모드
docker run wannabe-ai python -m ai.workers.serve_pose_worker \
    --video data/test/serve_pose/sample.mp4 \
    --callback-url http://spring-boot:8080/api/callback
```

## API 엔드포인트

| 서비스 | Method | Path | 응답 |
|--------|--------|------|------|
| Serve Pose | POST | `/serve-pose/analyze` | 202 Accepted |
| Score Tracking | POST | `/score-tracking/analyze` | 202 Accepted |
| Health Check | GET | `/health` | 200 OK |

## 프로젝트 구조

```
src/ai/
├── core/       # config, logging, callback (공통)
├── apps/       # FastAPI 앱 (serve_pose, score_tracking)
└── workers/    # Docker worker CLI 진입점
```

## 린트 & 테스트

```bash
ruff check src tests
pytest tests/ -v
```

## Local Serve-Pose Debug

```bash
PYTHONPATH=src python -m ai.workers.serve_pose_local_debug \
    --user-video C:/path/to/user.mp4 \
    --reference-video C:/path/to/reference.mp4
```
