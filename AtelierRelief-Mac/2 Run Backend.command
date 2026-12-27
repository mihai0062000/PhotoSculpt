#!/bin/bash
cd "$(dirname "$0")" || exit 1
source app/common.sh
check_install
if ready; then echo 'The backend is already running.'; exit 0; fi
echo 'Atelier Relief · Local server. Keep this window open. Press Control+C to stop.'
cd app
"$PY" -m uvicorn main:app --host 127.0.0.1 --port 8797 --workers 1 --no-access-log
