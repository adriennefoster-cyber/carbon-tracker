#!/usr/bin/env bash
set -e

# Resolve paths relative to this script
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../../" && pwd)"

echo "Project root: $PROJECT_ROOT"

# Activate virtualenv if present
if [ -f "$PROJECT_ROOT/.venv/bin/activate" ]; then
  # shellcheck source=/dev/null
  source "$PROJECT_ROOT/.venv/bin/activate"
else
  echo "Warning: virtualenv not found at $PROJECT_ROOT/.venv — continuing with system Python"
fi

cd "$PROJECT_ROOT/carbon-tracker"
python web.py
