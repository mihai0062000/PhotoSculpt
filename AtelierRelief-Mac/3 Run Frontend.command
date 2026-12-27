#!/bin/bash
cd "$(dirname "$0")" || exit 1
source app/common.sh
check_install
if ! ready; then
  echo 'Starting local backend…'
  /usr/bin/open -a Terminal "$PWD/2 Run Backend.command"
  for ((i=0;i<90;i++)); do
    if ready; then break; fi
    sleep 1
  done
fi
ready || fail 'Server unavailable. Check the 2 Run Backend window and port 8797.'
open "$URL/"
