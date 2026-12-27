#!/bin/bash
cd "$(dirname "$0")" || exit 1
source app/common.sh
[ "$(uname -s)" = Darwin ] && [ "$(sysctl -n hw.optional.arm64 2>/dev/null || true)" = 1 ] || fail 'This installer requires an Apple Silicon Mac.'
if ready; then fail 'Stop the backend with Control+C before reinstalling.'; fi
mkdir -p "$ROOT" "$RELIEF_MODELS"
echo '1/3 · Preparing Python 3.12 for Apple Silicon.'
UV="$ROOT/uv-0.8.22"
if [ ! -x "$UV" ]; then
  curl -fL --retry 3 --connect-timeout 25 'https://files.pythonhosted.org/packages/d7/ca/bf37d86af6e16e45fa2b1a03300784ff3297aa9252a23dfbeaf6e391e72e/uv-0.8.22-py3-none-macosx_11_0_arm64.whl' -o "$ROOT/uv.zip"
  (cd "$ROOT" && echo '6706b782ad75662df794e186d16b9ffa4946d57c88f21d0eadfd43425794d1b0  uv.zip' | shasum -a 256 -c -)
  unzip -p "$ROOT/uv.zip" 'uv-0.8.22.data/scripts/uv' > "$UV.tmp"
  chmod 700 "$UV.tmp"
  mv "$UV.tmp" "$UV"
  rm -f "$ROOT/uv.zip"
fi
if [ ! -x "$PY" ]; then
  "$UV" venv --managed-python --python 3.12 "$ENV_DIR"
fi
"$PY" -c 'import platform; assert platform.machine()=="arm64", "Run Terminal natively on Apple Silicon without Rosetta."'
echo '2/3 · Installing Python dependencies.'
"$UV" pip install --no-cache --link-mode copy --python "$PY" --only-binary :all: -r app/requirements.txt
echo '3/3 · Downloading and verifying Small and Base. Base is for noncommercial use.'
"$PY" app/install_models.py
"$PY" -c 'import torch, fastapi, uvicorn, scipy, PIL; from transformers import DepthAnythingForDepthEstimation; print("Metal acceleration available", torch.backends.mps.is_available())'
touch "$ROOT/.v11-ready"
echo 'Installation complete. Open 3 Run Frontend.command to start the backend and browser.'
