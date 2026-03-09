#!/usr/bin/env bash
# pytest를 이용한 단위 테스트 스크립트
set -euo pipefail

# Python 명령어 확인
if command -v python &> /dev/null; then
    PYTHON_CMD="python"
elif command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
else
    echo "Error: Python not found."
    exit 1
fi

echo "Running tests..."
export PYTHONPATH=src
$PYTHON_CMD -m pytest tests/ -v "$@"
