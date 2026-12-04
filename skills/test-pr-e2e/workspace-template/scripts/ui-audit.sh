#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
if [[ $# -lt 1 || "$1" == -* ]]; then
  echo "Usage: pnpm ui-audit <site> [path ...]   e.g. pnpm ui-audit <site> / /pricing" >&2
  echo "Target: E2E_TARGET=stg (default) or local" >&2
  exit 1
fi

site="$1"
shift
paths="$(IFS=,; echo "${*:-/}")"
E2E_SITE="$site" UI_AUDIT_PATHS="$paths" exec npx playwright test --project="$site-ui-audit" --reporter=list
