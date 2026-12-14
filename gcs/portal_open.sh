#!/usr/bin/env bash
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/.." && pwd)"
echo "[PortalOpen] Opening PHB portal..."
# Add your portal opening code here
date +"%Y-%m-%d %H:%M:%S" >> ~/gcs/logs/portal_open.log
