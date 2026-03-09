#!/usr/bin/env bash
# uvicorn 개발 서버 실행 스크립트
set -euo pipefail

APP=${1:-serve_pose}  # serve_pose | score_tracking
PORT=${2:-8000}

echo "Starting ${APP} on port ${PORT} ..."
PYTHONPATH=src uvicorn "ai.apps.${APP}.main:app" \
    --host 0.0.0.0 \
    --port "${PORT}" \
    --reload
