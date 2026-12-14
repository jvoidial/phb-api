#!/usr/bin/env sh
cd "$(dirname "$0")/.." || exit 1
echo "🌌 PHB Portal Opening - Full System"
if command -v python3 >/dev/null 2>&1; then
  exec python3 gcs/phb_godcode_vortex.py
else
  exec python gcs/phb_godcode_vortex.py
fi
