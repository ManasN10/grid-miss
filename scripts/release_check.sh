#!/bin/bash
# Clone the committed repo into an empty folder and prove it works from there.
set -euo pipefail
root=$(git rev-parse --show-toplevel)
[ -z "$(git status --porcelain)" ] || { echo "release-check: commit your changes first"; exit 1; }
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
git clone -q "$root" "$tmp/grid-miss"
cd "$tmp/grid-miss"
env -u VIRTUAL_ENV make setup
env -u VIRTUAL_ENV make verify
env -u VIRTUAL_ENV uv run --frozen python scripts/check_readme.py
if git -C "$root" log --all -p | grep -nE '(api_key|X-Api-Key|EIA_API_KEY)["'"'"']?\s*[=:]\s*["'"'"']?[A-Za-z0-9]{30,}|BEGIN [A-Z ]*PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{30,}'; then
  echo "release-check: something that looks like a secret is in the history"; exit 1
fi
if git -C "$root" log --all -p | grep -nE '/(home|Users)/[a-z]+/'; then
  echo "release-check: a personal path is in the history"; exit 1
fi
echo "release-check: passed"
