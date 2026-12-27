set -eu
umask 077
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
ROOT="$HOME/Library/Application Support/PhotoSculpt"
# Keep existing Python environments in place because they use absolute paths.
legacy="$HOME/Library/Application Support/AtelierRelief"
if [ ! -e "$ROOT/.v11-ready" ] && [ -f "$legacy/.v11-ready" ]; then ROOT="$legacy"; fi
ENV_DIR="$ROOT/runtime-v11"
PY="$ENV_DIR/bin/python"
export RELIEF_MODELS="$ROOT/models"
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 PYTHONNOUSERSITE=1
export PYTORCH_ENABLE_MPS_FALLBACK=1
export UV_PYTHON_INSTALL_DIR="$ROOT/python" UV_CACHE_DIR="$ROOT/cache"
unset PYTHONHOME PYTHONPATH VIRTUAL_ENV
URL=http://127.0.0.1:8797
ready() {
  [ "$(curl --noproxy '*' -fsS --max-time 2 "$URL/health" 2>/dev/null || true)" = photosculpt-mac-v15 ]
}
fail() { echo "$1" >&2; exit 1; }
check_install() {
  [ -x "$PY" ] && [ -f "$ROOT/.v11-ready" ] || fail 'Run 1 Install.command first.'
}
finish() {
  status=$?
  if [ "$status" -ne 0 ] && [ -t 0 ]; then
    echo 'Operation stopped. Check the message above. Press Enter to close.'
    read -r line || true
  fi
}
trap finish EXIT
