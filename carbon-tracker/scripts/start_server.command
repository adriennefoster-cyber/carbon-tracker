#!/usr/bin/env bash
set -e

# Double-clickable on macOS: runs the same as start_server.sh
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../../" && pwd)"

osascript -e 'tell application "Terminal" to activate'

if [ -f "$PROJECT_ROOT/.venv/bin/activate" ]; then
  # Open a new terminal window and run the server inside the venv
  osascript <<EOF
tell application "Terminal"
  do script "cd '$PROJECT_ROOT/carbon-tracker' && source '$PROJECT_ROOT/.venv/bin/activate' && python web.py"
  activate
end tell
EOF
else
  osascript <<EOF
tell application "Terminal"
  do script "cd '$PROJECT_ROOT/carbon-tracker' && python web.py"
  activate
end tell
EOF
fi
