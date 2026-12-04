#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: pnpm recon <site> [path]   e.g. pnpm recon <site> /mypage" >&2
  echo "Target: E2E_TARGET=stg (default) or local" >&2
  exit 1
fi

cd "$(dirname "$0")/.."
E2E_SITE="$1" RECON_PATH="${2:-/}" exec npx playwright test --project="$1-recon" --reporter=list
