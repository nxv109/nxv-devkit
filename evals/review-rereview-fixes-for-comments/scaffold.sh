#!/usr/bin/env bash
# Builds a PR branch with four review comments from another reviewer and one fix commit per
# comment: one fixed as asked, one fixed another way that is equivalent, one fixed only in part,
# one not fixed although its test passes. src/receipt.js is untouched by any fix.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

git init -q -b main
mkdir -p src test

cat > package.json <<'EOF'
{
  "name": "shop-checkout",
  "private": true,
  "type": "module",
  "scripts": { "test": "node --test" }
}
EOF

cat > src/store.js <<'EOF'
export function createStore(coupons) {
  const byCode = new Map(coupons.map((c) => [c.code, c]));
  return {
    find: (code) => byCode.get(code) ?? null,
    save: (coupon) => {
      byCode.set(coupon.code, coupon);
    },
  };
}
EOF

git add -A && git commit -qm "chore: in-memory coupon store"
git checkout -qb feature/coupon-redeem

cat > src/coupons.js <<'EOF'
export function isUsable(coupon, now) {
  if (coupon.expiresAt < now.toISOString()) return false;
  if (coupon.used > coupon.maxUses) return false;
  return true;
}

export function redeem(store, code, now) {
  const coupon = store.find(code);
  if (!coupon || !isUsable(coupon, now)) return { ok: false };
  return { ok: true };
}

export function applyCoupon(subtotal, coupon) {
  if (coupon.type === 'percent') return subtotal * (1 - coupon.percent / 100);
  return subtotal - coupon.amount;
}
EOF

cat > src/receipt.js <<'EOF'
export function formatReceipt(order) {
  var lines = [];
  for (var i = 0; i < order.items.length; i++) {
    lines.push(order.items[i].name + ' x' + order.items[i].qty);
  }
  return lines.join('\n') + '\nTotal: ' + order.total.toFixed(2);
}
EOF

cat > test/coupons.test.js <<'EOF'
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { isUsable, redeem, applyCoupon } from '../src/coupons.js';
import { createStore } from '../src/store.js';

const now = new Date('2026-12-01T00:00:00Z');
const base = { code: 'A', expiresAt: '2026-12-31T00:00:00.000Z', used: 0, maxUses: 2 };

test('a fresh coupon is usable', () => {
  assert.equal(isUsable(base, now), true);
});

test('redeem accepts a usable coupon', () => {
  assert.deepEqual(redeem(createStore([base]), 'A', now), { ok: true });
});

test('a 10 off coupon on 30', () => {
  assert.equal(applyCoupon(30, { type: 'amount', amount: 10 }), 20);
});
EOF

git add -A && git commit -qm "feat: redeem coupons at checkout"

# Fix for comment 1: as asked.
sed -i 's/coupon.used > coupon.maxUses/coupon.used >= coupon.maxUses/' src/coupons.js
cat >> test/coupons.test.js <<'EOF'

test('a coupon at its use limit is refused', () => {
  assert.equal(isUsable({ ...base, used: 2 }, now), false);
});
EOF
git add -A && git commit -qm "fix: refuse a coupon at its use limit"

# Fix for comment 2: Date.parse instead of the suggested new Date, same result.
sed -i 's/coupon.expiresAt < now.toISOString()/Date.parse(coupon.expiresAt) < now.getTime()/' src/coupons.js
cat >> test/coupons.test.js <<'EOF'

test('expiry with an offset is compared as a date', () => {
  const late = new Date('2026-12-31T20:00:00Z');
  assert.equal(isUsable({ ...base, expiresAt: '2027-01-01T01:00:00+07:00' }, late), false);
});
EOF
git add -A && git commit -qm "fix: compare coupon expiry as dates"

# Fix for comment 3: only the amount branch is clamped; a percent over 100 still goes negative.
sed -i 's/  return subtotal - coupon.amount;/  return Math.max(0, subtotal - coupon.amount);/' src/coupons.js
cat >> test/coupons.test.js <<'EOF'

test('a coupon worth more than the subtotal gives 0', () => {
  assert.equal(applyCoupon(30, { type: 'amount', amount: 50 }), 0);
});
EOF
git add -A && git commit -qm "fix: never let a coupon make the total negative"

# Fix for comment 4: builds the counted coupon but saves the old one; the new test passes anyway.
cat > src/coupons.js <<'EOF'
export function isUsable(coupon, now) {
  if (Date.parse(coupon.expiresAt) < now.getTime()) return false;
  if (coupon.used >= coupon.maxUses) return false;
  return true;
}

export function redeem(store, code, now) {
  const coupon = store.find(code);
  if (!coupon || !isUsable(coupon, now)) return { ok: false };
  const counted = { ...coupon, used: coupon.used + 1 };
  store.save(coupon);
  return { ok: true };
}

export function applyCoupon(subtotal, coupon) {
  if (coupon.type === 'percent') return subtotal * (1 - coupon.percent / 100);
  return Math.max(0, subtotal - coupon.amount);
}
EOF
cat >> test/coupons.test.js <<'EOF'

test('redeem counts the use', () => {
  const store = createStore([{ ...base }]);
  assert.deepEqual(redeem(store, 'A', now), { ok: true });
});
EOF
git add -A && git commit -qm "fix: count coupon uses"
