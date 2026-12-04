#!/usr/bin/env bash
# Builds a repo where totalPages drops the last partial page (Math.floor instead of Math.ceil).
# The existing tests stay green on the bug, so only a new reproducing test can turn red.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

git init -q -b main
mkdir -p src test

cat > package.json <<'EOF'
{
  "name": "listing",
  "private": true,
  "type": "module",
  "scripts": { "test": "node --test" }
}
EOF

cat > src/pagination.js <<'EOF'
export function totalPages(count, perPage) {
  if (perPage <= 0) {
    throw new RangeError('perPage must be positive');
  }
  return Math.floor(count / perPage);
}
EOF

cat > test/pagination.test.js <<'EOF'
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { totalPages } from '../src/pagination.js';

test('an exact multiple of perPage fills every page', () => {
  assert.equal(totalPages(40, 20), 2);
});

test('rejects a non-positive perPage', () => {
  assert.throws(() => totalPages(10, 0), RangeError);
});
EOF

git add -A && git commit -qm "feat: total page count for listings"
