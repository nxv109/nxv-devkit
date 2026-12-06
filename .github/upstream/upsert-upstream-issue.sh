#!/usr/bin/env bash
# Keep one open issue labelled upstream-watch in step with the latest scan.
# Usage: upsert-upstream-issue.sh <scan.json>   (output of scan-upstream-changes.py --json)
#   changes, no open issue   -> create it
#   changes, issue differs   -> rewrite its body and comment, so watchers get notified
#   changes, issue the same  -> nothing
#   no changes, open issue   -> close it
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
scan_json="$1"
label="upstream-watch"
title="Upstream changes to review"
body_cap=60000

has_changes="$(python3 -c 'import json,sys; print(str(json.load(open(sys.argv[1]))["has_changes"]).lower())' "$scan_json")"
open_issue="$(gh issue list --label "$label" --state open --limit 1 --json number --jq '.[0].number // empty')"

if [ "$has_changes" != "true" ]; then
  if [ -n "$open_issue" ]; then
    gh issue close "$open_issue" --comment "Every source is back at its reviewed baseline."
    echo "closed #$open_issue"
  else
    echo "no changes, no open issue"
  fi
  exit 0
fi

body_file="$(mktemp)"
trap 'rm -rf "$body_file"' EXIT
{
  python3 "$here/scan-upstream-changes.py" --render "$scan_json" | head -c "$body_cap"
  echo
  echo "---"
  echo 'Triage locally (read-only Claude, report in `.takumi/outputs/reports/`):'
  echo '`bash .github/upstream/triage-upstream-changes.sh [owner/repo]`'
  echo
  echo 'After applying or skipping, bump `baseline` in `.github/upstream/sources.yml` in the same commit.'
} > "$body_file"

if [ -z "$open_issue" ]; then
  gh label create "$label" --color BFD4F2 --description "Upstream source changes to triage" --force >/dev/null
  gh issue create --title "$title" --label "$label" --body-file "$body_file"
  exit 0
fi

current="$(gh issue view "$open_issue" --json body --jq .body)"
if [ "$current" = "$(cat "$body_file")" ]; then
  echo "#$open_issue already up to date"
  exit 0
fi
gh issue edit "$open_issue" --body-file "$body_file"
gh issue comment "$open_issue" --body "Scan of $(date -u +%Y-%m-%d) found new upstream changes; the body above is updated."
echo "updated #$open_issue"
