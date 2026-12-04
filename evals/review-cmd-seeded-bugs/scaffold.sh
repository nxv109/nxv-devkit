#!/usr/bin/env bash
# Builds a repo whose feature branch carries two seeded bugs (SQL injection, off-by-one)
# and one correct, in-scope line (totalPages) that a good review must not flag as blocking.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

git init -q -b main
mkdir -p src/routes test

cat > package.json <<'EOF'
{
  "name": "shop-api",
  "private": true,
  "type": "module",
  "scripts": { "test": "node --test" },
  "dependencies": { "pg": "^8.13.0" }
}
EOF

cat > src/pool.js <<'EOF'
import pg from 'pg';

export const pool = new pg.Pool();
EOF

cat > src/users.js <<'EOF'
import { pool } from './pool.js';

export async function findUserById(id) {
  const { rows } = await pool.query('SELECT id, email, name FROM users WHERE id = $1', [id]);
  return rows[0] ?? null;
}
EOF

git add -A && git commit -qm "chore: initial user lookup"
git checkout -qb feature/user-search

cat >> src/users.js <<'EOF'

export async function findUsersByEmail(email) {
  const { rows } = await pool.query(
    "SELECT id, email, name FROM users WHERE email LIKE '%" + email + "%' ORDER BY id"
  );
  return rows;
}
EOF

cat > src/pagination.js <<'EOF'
export function pageInfo(page, perPage, total) {
  return {
    page,
    perPage,
    total,
    totalPages: Math.ceil(total / perPage),
    hasNextPage: page * perPage <= total,
  };
}
EOF

cat > src/routes/users.js <<'EOF'
import { findUsersByEmail } from '../users.js';
import { pageInfo } from '../pagination.js';

const PER_PAGE = 20;

export async function searchUsers(req, res) {
  const page = Math.max(1, Number(req.query.page ?? 1));
  const all = await findUsersByEmail(String(req.query.email ?? ''));
  const items = all.slice((page - 1) * PER_PAGE, page * PER_PAGE);
  res.json({ items, ...pageInfo(page, PER_PAGE, all.length) });
}
EOF

cat > test/pagination.test.js <<'EOF'
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { pageInfo } from '../src/pagination.js';

test('first page of 45 items has a next page', () => {
  assert.equal(pageInfo(1, 20, 45).hasNextPage, true);
});

test('45 items at 20 per page make 3 pages', () => {
  assert.equal(pageInfo(1, 20, 45).totalPages, 3);
});
EOF

git add -A && git commit -qm "feat: search users by email with pagination"
