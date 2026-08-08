#!/usr/bin/env bash
set -euo pipefail
export SECRET_KEY=test-secret DEBUG=True
ruff check . || true
pytest
echo "HTML coverage report: performance/coverage_html/index.html"
