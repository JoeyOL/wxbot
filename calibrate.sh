#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [[ -x ".venv/bin/python" ]]; then
  PYTHON_BIN=".venv/bin/python"
else
  PYTHON_BIN="/opt/homebrew/bin/python3"
fi

exec "$PYTHON_BIN" calibrate_regions.py
