#!/usr/bin/env bash
# A repo whose CLAUDE.md already states the languages, the commands and a minimal-diff rule,
# but has no rule against AI traces and no simplicity or verifiable-goal guidelines.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

git init -q -b main
mkdir -p src test

cat > package.json <<'EOF'
{
  "name": "booking-api",
  "private": true,
  "type": "module",
  "scripts": { "test": "node --test", "lint": "eslint src" }
}
EOF

cat > src/slots.js <<'EOF'
export function freeSlots(slots) {
  return slots.filter((slot) => !slot.booked);
}
EOF

cat > test/slots.test.js <<'EOF'
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { freeSlots } from '../src/slots.js';

test('keeps only free slots', () => {
  assert.deepEqual(freeSlots([{ booked: true }, { booked: false }]), [{ booked: false }]);
});
EOF

cat > CLAUDE.md <<'EOF'
# booking-api

## Commands
- Test: `npm test`
- Lint: `npm run lint`

## Language
- Reply to me in Vietnamese.
- Docs and PR bodies in English.

## Rules
- Keep diffs minimal: do not touch code outside the task, do not reformat neighbouring lines.
EOF

git add -A
git commit -q -m "chore: initial booking api"
