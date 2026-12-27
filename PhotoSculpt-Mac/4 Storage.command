#!/bin/bash
# Works without an installed Python. Only approved application paths can be changed.
set -eu
umask 077
export PATH="/usr/bin:/bin:/usr/sbin:/sbin"
ROOT="$HOME/Library/Application Support/PhotoSculpt"
# Keep existing Python environments in place because they use absolute paths.
legacy="$HOME/Library/Application Support/AtelierRelief"
if [ ! -e "$ROOT/.v11-ready" ] && [ -f "$legacy/.v11-ready" ]; then ROOT="$legacy"; fi
CACHE="$ROOT/cache"
UV="$ROOT/uv-0.8.22"
finish_storage(){
  code=$?
  if [ "$code" -ne 0 ]; then echo "Stopped. Check the message above."; fi
  if [ -t 0 ]; then read -r -p "Press Enter to close. " end || true; fi
}
trap finish_storage EXIT
storage_stop(){ echo "$1" >&2; exit 1; }
storage_show(){
  if [ -L "$1" ]; then echo "Skipped symbolic link $1"
  elif [ -e "$1" ]; then du -sh "$1"; fi
}
storage_idle(){
  if curl --noproxy '*' -s --max-time 2 http://127.0.0.1:8797/health >/dev/null 2>&1; then
    storage_stop 'Stop the local server with Control+C, then try again.'
  fi
}
echo 'PhotoSculpt · storage report'
echo 'These estimates can include shared files. Reclaimed space may be smaller.'
echo 'Keep the following files for your working installation'
for name in runtime-v11 python models/small models/base uv-0.8.22 deploy-v13; do
  storage_show "$ROOT/$name"
done
storage_show "$HOME/Library/Application Support/PhotoSculpt/deploy-photosculpt"
echo 'App-specific uv package cache'
storage_show "$CACHE"
if [ ! -e "$ROOT" ]; then echo 'No shared installation found.'; fi
echo 'Older start.sh editions can have their own hidden .venv folder.'
echo 'Do not run cleanup during an installation or deployment.'
echo 'Return  Exit without changes'
echo '1       Clear the PhotoSculpt uv cache'
echo '2       Inspect an old start.sh project folder'
read -r -p 'Choose an option. ' choice || exit 0
case "$choice" in
  1)
    [ ! -L "$ROOT" ] && [ ! -L "$CACHE" ] && [ ! -L "$UV" ] || storage_stop 'Refusing a redirected cleanup path.'
    [ -d "$CACHE" ] || { echo 'No cache to clear.'; exit 0; }
    [ -x "$UV" ] || storage_stop 'The app copy of uv is missing. No changes made.'
    echo "Only this cache will be cleared: $CACHE"
    echo 'Future installations may download packages again.'
    read -r -p 'Type CLEAR to proceed. ' answer || exit 0
    [ "$answer" = CLEAR ] || exit 0
    storage_idle
    unset UV_NO_CACHE UV_LINK_MODE
    "$UV" cache clean --cache-dir "$CACHE" --no-config
    echo 'Cache cleared. Installed libraries, Python and models were kept.'
    ;;
  2)
    if [ "$#" -eq 1 ]; then old="$1"
    else
      old=$(osascript -e 'POSIX path of (choose folder with prompt "Select an old PhotoSculpt folder containing start.sh")') || exit 0
    fi
    [ -n "$old" ] && [ -d "$old" ] && [ ! -L "${old%/}" ] || storage_stop 'Invalid project folder.'
    old=$(cd "$old" && pwd -P)
    case "$old" in "$ROOT"|"$ROOT"/*|"$HOME/.Trash"/*) storage_stop 'Select an old source folder instead.';; esac
    v="$old/.venv"
    [ -f "$old/start.sh" ] && [ ! -L "$old/start.sh" ] && [ -f "$old/engine.py" ] &&
      [ -f "$old/main.py" ] && [ -f "$old/solid.py" ] && [ -f "$old/requirements-ai.txt" ] &&
      grep -Fq '.venv/bin/python -m uvicorn main:app' "$old/start.sh" ||
      storage_stop 'Unrecognized project. No changes made.'
    [ -d "$v" ] && [ ! -L "$v" ] && [ -f "$v/pyvenv.cfg" ] &&
      { [ -f "$v/requirements-ai.txt.installed" ] || [ -f "$v/requirements.txt.installed" ]; } ||
      storage_stop 'No recognized legacy virtual environment. Nothing was moved.'
    storage_show "$v"
    echo 'This moves the entire selected .venv into Trash, including anything you saved inside it.'
    echo 'The old copy will need to reinstall its libraries if you start it again.'
    read -r -p 'Type MOVE to continue. ' answer || exit 0
    [ "$answer" = MOVE ] || exit 0
    storage_idle
    [ -d "$HOME/.Trash" ] && [ ! -L "$HOME/.Trash" ] || storage_stop 'Trash is not available.'
    target="$HOME/.Trash/PhotoSculpt-legacy-venv-$(date +%Y%m%d-%H%M%S)-$$"
    [ ! -e "$target" ] && [ ! -L "$target" ] || storage_stop 'Destination exists.'
    [ "$(stat -f %d "$v")" = "$(stat -f %d "$HOME/.Trash")" ] || storage_stop 'Source and Trash must be on the same drive.'
    mv "$v" "$target"
    echo "Moved to $target"
    echo 'After checking the current app, delete only this item from Trash to free its space.'
    ;;
  *) echo 'No changes made.';;
esac
