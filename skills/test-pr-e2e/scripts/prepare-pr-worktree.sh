#!/usr/bin/env bash
# Check out a frontend PR's head into a worktree so the local e2e run serves the PR's code.
#
# Usage: prepare-pr-worktree.sh <local checkout> <owner/repo> <pr-number> [--remove]
#   <local checkout>: the site's local_dir (from collect-pr-test-context.py), a clone of <owner/repo>
# Prints WORKTREE=<path> and HEAD=<sha> on success.
set -euo pipefail

if [[ $# -lt 3 ]]; then
  sed -n '2,6p' "$0" >&2
  exit 2
fi

checkout="$1"
repo="$2"
pr="$3"
action="${4:-}"

[[ -d "$checkout/.git" || -f "$checkout/.git" ]] || { echo "Not a git checkout: $checkout" >&2; exit 1; }
[[ "$pr" =~ ^[0-9]+$ ]] || { echo "PR number must be numeric: $pr" >&2; exit 2; }
[[ "$repo" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] || { echo "Repo must be owner/name: $repo" >&2; exit 2; }

# Fetching pull/<n>/head from the wrong origin would check out another repo's PR.
origin="$(git -C "$checkout" remote get-url origin)"
origin_repo="${origin%/}"
origin_repo="${origin_repo%.git}"
origin_repo="$(printf '%s' "$origin_repo" | sed -E 's#^(https?://|ssh://)?([^@/]+@)?github\.com[:/]##')"
lower() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }
[[ "$(lower "$origin_repo")" == "$(lower "$repo")" ]] || { echo "$checkout is a clone of $origin, not $repo" >&2; exit 1; }

worktree="$HOME/.cache/nxv-test-pr-e2e/worktrees/${repo//\//__}-pr-$pr"
ref="refs/remotes/origin/nxv-test-pr-e2e/$pr"

if [[ "$action" == "--remove" ]]; then
  if [[ -d "$worktree" ]]; then
    git -C "$checkout" worktree remove --force "$worktree"
  fi
  git -C "$checkout" worktree prune
  git -C "$checkout" update-ref -d "$ref" 2>/dev/null || true
  echo "Removed $worktree"
  exit 0
fi

git -C "$checkout" fetch --quiet origin "+pull/$pr/head:$ref"

if [[ -d "$worktree" ]]; then
  git -C "$worktree" checkout --quiet --force --detach "$ref"
else
  mkdir -p "$(dirname "$worktree")"
  git -C "$checkout" worktree add --quiet --detach "$worktree" "$ref"
fi

# The dev server reads the developer's local env files, which are not in git.
copied=0
for env_file in .env .env.local .env.development .env.development.local; do
  if [[ -f "$checkout/$env_file" ]]; then
    cp "$checkout/$env_file" "$worktree/$env_file"
    chmod 600 "$worktree/$env_file"
    copied=$((copied + 1))
  fi
done
[[ $copied -gt 0 ]] || echo "Warning: no .env file in $checkout; the dev server may not start." >&2

# HUSKY=0: the worktree shares the checkout's git config, which husky would otherwise rewrite.
cd "$worktree"
if [[ -f pnpm-lock.yaml ]]; then
  HUSKY=0 pnpm install --frozen-lockfile --prefer-offline --reporter=silent
elif [[ -f yarn.lock ]]; then
  HUSKY=0 yarn install --frozen-lockfile --silent
elif [[ -f package-lock.json ]]; then
  HUSKY=0 npm ci --silent
else
  HUSKY=0 npm install --silent
fi

echo "WORKTREE=$worktree"
echo "HEAD=$(git -C "$worktree" rev-parse HEAD)"
