#!/usr/bin/env bash
# redmine.sh — minimal Redmine REST client for nxv-devkit: read an issue, add a journal note.
#
# Usage:
#   redmine.sh show <id>          issue JSON with journals
#   redmine.sh note <id> <file>   add <file> (markdown/textile) as a journal note; prints "HTTP <code>"
#
# Credentials, first match wins (never commit them):
#   1. env REDMINE_URL / REDMINE_API_KEY
#   2. file ${NXV_REDMINE_CREDENTIALS:-~/.config/nxv-devkit/redmine.env}, mode 600, containing
#        REDMINE_URL=https://redmine.example.com
#        REDMINE_API_KEY=<your api key>
#      The file is parsed, not sourced — only these two keys are read.
set -euo pipefail

CRED_FILE="${NXV_REDMINE_CREDENTIALS:-$HOME/.config/nxv-devkit/redmine.env}"

read_cred() { # read_cred <KEY> — value of KEY=... from the credentials file, quotes stripped
  sed -n "s/^[[:space:]]*$1[[:space:]]*=[[:space:]]*//p" "$CRED_FILE" | tail -n 1 | sed -E "s/^['\"]//; s/['\"]$//"
}

if [[ -r "$CRED_FILE" ]] && { [[ -z "${REDMINE_URL:-}" ]] || [[ -z "${REDMINE_API_KEY:-}" ]]; }; then
  mode="$(stat -f '%OLp' "$CRED_FILE" 2>/dev/null || stat -c '%a' "$CRED_FILE" 2>/dev/null || echo '')"
  if [[ -n "$mode" && "$mode" != "600" ]]; then
    echo "redmine.sh: warning — $CRED_FILE has mode $mode, run 'chmod 600' on it." >&2
  fi
  REDMINE_URL="${REDMINE_URL:-$(read_cred REDMINE_URL)}"
  REDMINE_API_KEY="${REDMINE_API_KEY:-$(read_cred REDMINE_API_KEY)}"
fi
: "${REDMINE_URL:?missing REDMINE_URL — set it in env or $CRED_FILE}"
: "${REDMINE_API_KEY:?missing REDMINE_API_KEY — set it in env or $CRED_FILE}"
BASE="${REDMINE_URL%/}"

api() { curl -sS -H "X-Redmine-API-Key: $REDMINE_API_KEY" -H "Content-Type: application/json" "$@"; }

require_id() {
  [[ "${1:-}" =~ ^[0-9]+$ ]] || { echo "redmine.sh: issue id must be numeric, got '${1:-}'" >&2; exit 2; }
}

cmd="${1:-help}"; shift || true
case "$cmd" in
  show)
    require_id "${1:-}"
    api "$BASE/issues/$1.json?include=journals"
    ;;
  note)
    require_id "${1:-}"
    [[ -r "${2:-}" ]] || { echo "redmine.sh: note file not readable: '${2:-}'" >&2; exit 2; }
    body="$(python3 -I -c 'import json,sys;print(json.dumps({"issue":{"notes":open(sys.argv[1],encoding="utf-8").read()}}))' "$2")"
    api -X PUT "$BASE/issues/$1.json" -d "$body" -o /dev/null -w "HTTP %{http_code}\n"
    ;;
  *)
    echo "usage: redmine.sh <show <id> | note <id> <file>>" >&2
    exit 1
    ;;
esac
