#!/usr/bin/env bash
# Boot the PHB kernel (single-instance lock under ~/.phb).
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
cd "$ROOT"
echo "🧠 PHB UNIFIED OS STARTING..."
if command -v python3 >/dev/null 2>&1; then
  exec python3 phb/kernel/boot.py
else
  exec python phb/kernel/boot.py
fi
