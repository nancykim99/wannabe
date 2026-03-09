#!/usr/bin/env bash
# ruff을 이용한 Lint 체크 스크립트
set -euo pipefail

# Python 명령어 확인 (python 또는 python3)
if command -v python &> /dev/null; then
    PYTHON_CMD="python"
elif command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
else
    echo "Error: Python not found. Please install Python or add it to your PATH."
    exit 1
fi

echo "Running Ruff check..."
$PYTHON_CMD -m ruff check src tests

echo "Running Ruff format check..."
$PYTHON_CMD -m ruff format --check src tests

echo "Lint check passed!"
