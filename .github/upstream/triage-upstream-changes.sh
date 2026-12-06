#!/usr/bin/env bash
# Ask Claude (read-only) to triage upstream changes found by scan-upstream-changes.py.
# Usage: triage-upstream-changes.sh [owner/repo]   (no argument: every source)
# Writes the report to .takumi/outputs/reports/<date>-upstream-triage.md and prints its path.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
reports="$root/.takumi/outputs/reports"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

command -v claude >/dev/null || { echo "claude CLI not found" >&2; exit 1; }

python3 "$here/scan-upstream-changes.py" --json ${1:+--only "$1"} > "$work/scan.json"

if ! python3 -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1]))["has_changes"] else 1)' "$work/scan.json"; then
  echo "No upstream changes since the reviewed baselines; nothing to triage."
  exit 0
fi

{ cat "$here/triage-prompt.md"; echo; echo "Today: $(date +%Y-%m-%d)"; echo "--- SCAN ---"; cat "$work/scan.json"; } > "$work/input.md"

mkdir -p "$reports"
slug="${1:+-${1//\//-}}"
out="$reports/$(date +%y%m%d-%H%M)-upstream-triage${slug}.md"

(cd "$root" && claude -p \
  --allowedTools "Read,Grep,Glob" \
  --disallowedTools "Edit,Write,NotebookEdit,Bash,WebFetch,WebSearch" \
  < "$work/input.md") > "$out"

echo "$out"
