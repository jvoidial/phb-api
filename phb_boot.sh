#!/usr/bin/env bash
echo "🧠 PHB v2.1 BOOT"
if command -v python3 >/dev/null 2>&1; then
  exec python3 phb_kernel.py
else
  exec python phb_kernel.py
fi
