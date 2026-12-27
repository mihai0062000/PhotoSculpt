#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
SRC="$PWD"
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
unset PYTHONHOME PYTHONPATH VIRTUAL_ENV
export PYTHONNOUSERSITE=1 VERCEL_TELEMETRY_DISABLED=1
ROOT="$HOME/Library/Application Support/AtelierRelief"
DEP="$ROOT/deploy-v13"
UV="$ROOT/uv-0.8.22"
TOOLS="$DEP/tools"
SITE="$DEP/site"
finish(){
  result=$?
  if [ "$result" != 0 ]; then echo "Deployment stopped. Check the message above."; fi
  if [ -t 0 ]; then read -r -p "Press Enter to close." _ || true; fi
}
trap finish EXIT
if [ "$(uname -s)" != Darwin ] || [ "$(uname -m)" != arm64 ]; then
 echo "Use native Terminal on an Apple Silicon Mac."; exit 1
fi
echo "Atelier Relief V15 · public deployment without sign-in"
echo "Check your Modal budget. Public requests can incur charges."
mkdir -p "$DEP" "$SITE"
if [ ! -x "$UV" ]; then
  curl -fL --retry 3 --connect-timeout 25 'https://files.pythonhosted.org/packages/d7/ca/bf37d86af6e16e45fa2b1a03300784ff3297aa9252a23dfbeaf6e391e72e/uv-0.8.22-py3-none-macosx_11_0_arm64.whl' -o "$ROOT/uv.zip"
  (cd "$ROOT" && echo '6706b782ad75662df794e186d16b9ffa4946d57c88f21d0eadfd43425794d1b0  uv.zip' | shasum -a 256 -c -)
  unzip -p "$ROOT/uv.zip" 'uv-0.8.22.data/scripts/uv' > "$UV.tmp"
  chmod 700 "$UV.tmp"
  mv "$UV.tmp" "$UV"
  rm -f "$ROOT/uv.zip"
fi
export UV_PYTHON_INSTALL_DIR="$ROOT/python" UV_CACHE_DIR="$ROOT/cache"
if [ ! -x "$TOOLS/bin/python" ]; then
  "$UV" venv --managed-python --python 3.12 "$TOOLS"
fi
export PATH="$TOOLS/bin:$PATH"
echo "1/4 · Preparing deployment tools in a separate environment."
"$UV" pip install --no-cache --link-mode copy --python "$TOOLS/bin/python" --only-binary :all: 'modal==1.7.1' 'nodejs-wheel==24.19.0'
VC="$DEP/cli/node_modules/.bin/vercel"
if [ ! -x "$VC" ]; then
  mkdir -p "$DEP/cli"
  npm install --prefix "$DEP/cli" --no-audit --no-fund --ignore-scripts vercel@69.10.0
fi
if ! modal app list >/dev/null 2>&1; then modal token new --activate; fi
if ! "$VC" whoami >/dev/null 2>&1; then "$VC" login; fi
if [ ! -s "$DEP/project" ]; then
  python -c 'import secrets;print("atelier-relief-"+secrets.token_hex(6))' > "$DEP/project"
fi
PROJECT=$(cat "$DEP/project")
[[ "$PROJECT" =~ ^atelier-relief-[0-9a-f]{12}$ ]] || exit 1
export RELIEF_ORIGIN="https://$PROJECT.vercel.app"
export RELIEF_DAILY_LIMIT=$(cat "$SRC/daily-limit.txt")
[[ "$RELIEF_DAILY_LIMIT" =~ ^[0-9]{1,3}$ ]] || { echo "The limit must be an integer from 0 to 999."; exit 1; }
echo "2/4 · Deploying the Modal backend for $RELIEF_ORIGIN."
cd "$SRC/backend"
modal deploy modal_app.py
API=$(python -c 'import modal; print(modal.Function.from_name("atelier-relief-v13","web").get_web_url())')
[[ "$API" =~ ^https://[a-zA-Z0-9.-]+\.modal\.run$ ]] || { echo "Invalid Modal address."; exit 1; }
echo "3/4 · Checking the backend and deploying the frontend."
python "$SRC/tests/live.py" "$API" "$RELIEF_ORIGIN"
cd "$SITE"
for file in index.html snap.js app.js help.js cloud.js vercel.json; do cp "$SRC/frontend/$file" .; done
printf 'window.RELIEF_API = "%s";\n' "$API" > config.js
DEPLOYMENT=$("$VC" deploy --prod --project "$PROJECT" --create-if-missing --yes)
echo "4/4 · Checking the production domain."
if ! curl --max-time 25 -fsS "$RELIEF_ORIGIN/config.js" | cmp -s - config.js; then
  "$VC" alias set "$DEPLOYMENT" "$PROJECT.vercel.app"
fi
curl --retry 4 --retry-all-errors --max-time 25 -fsS "$RELIEF_ORIGIN/config.js" | cmp -s - config.js
printf "%s\n" "$API" > "$DEP/api"
echo "Atelier Relief V15 · $RELIEF_ORIGIN"
echo "API · $API"
open "$RELIEF_ORIGIN"
