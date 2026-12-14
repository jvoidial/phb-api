#!/usr/bin/env bash
# Start the neural OS API from any checkout location.
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/.." && pwd)"
cd "$ROOT"
if command -v pkill >/dev/null 2>&1; then
  pkill -f "uvicorn main:app" >/dev/null 2>&1 || true
fi
if command -v python3 >/dev/null 2>&1; then
  PYTHON=python3
else
  PYTHON=python
fi
exec "$PYTHON" -m uvicorn main:app --host "${PHB_HOST:-127.0.0.1}" --port "${PHB_PORT:-8000}"
