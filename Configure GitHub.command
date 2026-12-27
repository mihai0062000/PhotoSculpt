#!/bin/bash
set -euo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export GH_HOST=github.com
repo=mihai0062000/PhotoSculpt
finish() {
  result=$?
  if [[ $result != 0 ]]; then echo "Setup stopped. Check the last message before retrying."; fi
  if [[ -t 0 ]]; then read -r -p "Press Return to close." _ || true; fi
}
trap finish EXIT
if ! command -v gh >/dev/null; then
  echo "Install GitHub CLI from https://cli.github.com/ or run brew install gh. Then reopen this file."
  exit 1
fi
if ! gh auth status --hostname github.com >/dev/null 2>&1; then
  gh auth login --hostname github.com --web --git-protocol https
fi
[[ "$(gh api "repos/$repo" --jq .permissions.admin)" == true ]] || { echo "Sign in as the repository administrator."; exit 1; }
echo "Configuring $repo. Require a pull request and passing tests for main."
existing=$(gh api --paginate "repos/$repo/rulesets" --jq '.[] | select(.name == "PhotoSculpt main") | .id')
if [[ -z "$existing" ]]; then
  gh api --method POST "repos/$repo/rulesets" --input - --silent <<'JSON'
{
  "name":"PhotoSculpt main","target":"branch","enforcement":"active",
  "bypass_actors":[],
  "conditions":{"ref_name":{"include":["refs/heads/main"],"exclude":[]}},
  "rules":[
    {"type":"deletion"},{"type":"non_fast_forward"},
    {"type":"pull_request","parameters":{
      "dismiss_stale_reviews_on_push":false,"require_code_owner_review":false,
      "require_last_push_approval":false,"required_approving_review_count":0,
      "required_review_thread_resolution":false
    }},
    {"type":"required_status_checks","parameters":{
      "strict_required_status_checks_policy":true,
      "required_status_checks":[{"context":"PhotoSculpt tests","integration_id":15368}]
    }}
  ]
}
JSON
else
  echo "Found the existing PhotoSculpt main ruleset. Leaving it unchanged."
fi
gh api "repos/$repo/rules/branches/main" --jq '.[].type'
echo 'Enter the existing production URL, e.g. https://your-project.vercel.app'
read -r -p "Site URL: " origin
origin=${origin%/}
[[ "$origin" =~ ^https://[a-zA-Z0-9.-]+$ ]] || { echo "Invalid HTTPS origin."; exit 1; }
gh variable set RELIEF_ORIGIN --repo "$repo" --body "$origin"
echo "Use a dedicated Modal token and a Vercel token scoped to the project's team."
echo "Each prompt saves or replaces one Actions secret. Skip only values already configured."
for key in MODAL_TOKEN_ID MODAL_TOKEN_SECRET VERCEL_TOKEN VERCEL_ORG_ID VERCEL_PROJECT_ID; do
  read -rs -p "$key (hidden, Return to skip): " value
  echo
  if [[ -n "$value" ]]; then printf '%s' "$value" | gh secret set "$key" --repo "$repo"; fi
  unset value
done
names=$(gh secret list --repo "$repo" --json name --jq '.[].name')
for key in MODAL_TOKEN_ID MODAL_TOKEN_SECRET VERCEL_TOKEN VERCEL_ORG_ID VERCEL_PROJECT_ID; do
  grep -Fxq "$key" <<<"$names" || { echo "Missing $key"; exit 1; }
done
echo "All secret names present. Review the rules and test results on GitHub before merging."
