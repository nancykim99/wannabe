#!/usr/bin/env bash
# Lint와 Unit Test를 모두 수행하는 통합 스크립트
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "========================================"
echo "Phase 1: Running Lint Check"
echo "========================================"
bash "$SCRIPT_DIR/run_lint.sh"

echo ""
echo "========================================"
echo "Phase 2: Running Unit Tests"
echo "========================================"
bash "$SCRIPT_DIR/run_tests.sh"

echo ""
echo "All quality checks passed successfully!"
