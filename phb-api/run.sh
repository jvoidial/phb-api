#!/usr/bin/env bash
# Start the PHB API. Works from any directory on Linux and macOS.
set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT/..${PYTHONPATH:+:$PYTHONPATH}"

HOST="${PHB_HOST:-127.0.0.1}"
PORT="${PHB_PORT:-8000}"

if command -v pkill >/dev/null 2>&1; then
  pkill -f "uvicorn main:app" >/dev/null 2>&1 || true
  sleep 1
fi

if command -v python3 >/dev/null 2>&1; then
  PYTHON=python3
else
  PYTHON=python
fi

echo "🧠 PHB AI OS STARTING on $HOST:$PORT"
exec "$PYTHON" -m uvicorn main:app \
  --host "$HOST" \
  --port "$PORT" \
  --log-level info \
  --access-log
