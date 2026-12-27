#!/bin/bash
cd "$(dirname "$0")" || exit 1
update_app() {
  git rev-parse --show-toplevel >/dev/null || return 1
  [[ "$(git symbolic-ref --short HEAD)" == main ]] || { echo "Switch to main first."; return 1; }
  case "$(git remote get-url origin)" in
    https://github.com/*|git@github.com:*|ssh://git@github.com/*) ;;
    *) echo "Connect origin to your GitHub repository first. See README.md."; return 1 ;;
  esac
  git diff --quiet && git diff --cached --quiet || { echo "Save your local changes in a commit first."; return 1; }
  git pull --ff-only origin main
}
if update_app; then
  echo "Ready. Restart the backend and reload the editor."
else
  echo "Update stopped. Check the message above."
  read -r -p "Press Return to close."
  exit 1
fi
