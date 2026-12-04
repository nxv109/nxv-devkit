#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
if [[ $# -lt 1 || "$1" == -* ]]; then
  echo "Usage: pnpm test:local <site> [playwright args]" >&2
  echo "Sites: $(node -e "console.log(require('./sites.json').sites.map((s) => s.name).join(', '))") (one per run)" >&2
  exit 1
fi

site="$1"
shift
E2E_TARGET=local E2E_SITE="$site" exec npx playwright test "$@"
