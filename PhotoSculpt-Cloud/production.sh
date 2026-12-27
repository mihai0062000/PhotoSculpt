#!/usr/bin/env bash
# Production only. The PR job has no deployment credentials.
set -euo pipefail
cd "$(dirname "$0")"
src=$PWD
[[ "${GITHUB_REF:-}" == refs/heads/main && "${GITHUB_EVENT_NAME:-}" =~ ^(push|workflow_dispatch)$ ]] || exit 1
for key in MODAL_TOKEN_ID MODAL_TOKEN_SECRET VERCEL_TOKEN VERCEL_ORG_ID VERCEL_PROJECT_ID RELIEF_ORIGIN; do
  if [[ -z "${!key:-}" ]]; then echo "::error::Missing $key. See docs/deployment.md"; exit 1; fi
done
[[ "$RELIEF_ORIGIN" =~ ^https://[a-zA-Z0-9.-]+$ ]] || { echo "Use an HTTPS origin without a trailing slash."; exit 1; }
RELIEF_DAILY_LIMIT=$(cat daily-limit.txt)
[[ "$RELIEF_DAILY_LIMIT" =~ ^[0-9]{1,3}$ ]] || exit 1
export RELIEF_DAILY_LIMIT
current_main() {
  local head
  head=$(gh api "repos/$GITHUB_REPOSITORY/commits/main" --jq .sha)
  if [[ "$head" != "$GITHUB_SHA" ]]; then echo "Superseded by another main commit."; exit 0; fi
}
current_main
site=$(mktemp -d "$RUNNER_TEMP/site.XXXXXX")
trap 'rm -rf "$site"' EXIT
cp frontend/{index.html,snap.js,relief-view.js,app.js,help.js,cloud.js,vercel.json} "$site/"
api=$(
  unset GH_TOKEN VERCEL_TOKEN VERCEL_ORG_ID VERCEL_PROJECT_ID
  cd backend
  modal deploy modal_app.py >&2
  python -c 'import modal; print(modal.Function.from_name("photosculpt","web").get_web_url())'
)
unset MODAL_TOKEN_ID MODAL_TOKEN_SECRET
[[ "$api" =~ ^https://[a-zA-Z0-9.-]+\.modal\.run$ ]] || { echo "Invalid Modal endpoint"; exit 1; }
python "$src/tests/live.py" "$api" "$RELIEF_ORIGIN"
printf 'window.RELIEF_API = "%s";\n' "$api" > "$site/config.js"
current_main
unset GH_TOKEN
cd "$site"
export VERCEL_TELEMETRY_DISABLED=1
"$RUNNER_TEMP/cli/node_modules/.bin/vercel" deploy --prod --yes --token "$VERCEL_TOKEN"
unset VERCEL_TOKEN
for attempt in {1..10}; do
  if curl -fsS --max-time 15 "$RELIEF_ORIGIN/config.js" | cmp -s - config.js &&
     curl -fsS --max-time 15 "$RELIEF_ORIGIN/index.html" | cmp -s - index.html; then
    echo "Production verified at $RELIEF_ORIGIN"
    exit 0
  fi
  sleep 5
done
echo "::error::Production verification failed. Check the Vercel production domain."
exit 1
