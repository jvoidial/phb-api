#!/usr/bin/env bash
set -e
echo "🧠 Starting PHB Neural v2..."
HOST="${PHB_HOST:-127.0.0.1}"
PORT="${PHB_PORT:-8000}"
exec uvicorn main:app --host "$HOST" --port "$PORT"
