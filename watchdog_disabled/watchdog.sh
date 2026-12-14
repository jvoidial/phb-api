#!/usr/bin/env bash
# Disabled watchdog retained for reference.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
echo "🛡 PHB v9 WATCHDOG ACTIVE"
while true; do
  if command -v pgrep >/dev/null 2>&1; then
    pgrep -f "uvicorn main:app" >/dev/null || {
      echo "[WATCHDOG] restarting kernel..."
      nohup python3 -m uvicorn main:app --host 127.0.0.1 --port "${PHB_PORT:-8000}" > log.txt 2>&1 &
    }
  fi
  sleep 5
done
