#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
trap 'if [ -t 0 ]; then read -r -p "Press Enter to close." _ || true; fi' EXIT
DEP="$HOME/Library/Application Support/PhotoSculpt/deploy-photosculpt"
if [ ! -s "$DEP/api" ]; then echo "Run deploy.command first."; exit 1; fi
echo "Testing Base 518 on synthetic data. This uses one calculation and Modal resources."
"$DEP/tools/bin/python" tests/smoke.py "$(cat "$DEP/api")" "https://$(cat "$DEP/project").vercel.app"
