#!/usr/bin/env bash
# Builds a repo whose remote has develop and fe-feature.cart-total, both changing the same line of
# cartTotal: develop rounds to cents, the feature applies a discount. A correct resolution keeps both.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

remote="$(mktemp -d)/origin.git"
git init -q --bare -b develop "$remote"

git init -q -b develop
git remote add origin "$remote"
mkdir -p src test

cat > package.json <<'JSON'
{
  "name": "shop",
  "private": true,
  "type": "module",
  "scripts": { "test": "node --test" }
}
JSON

cat > src/cart.js <<'JS'
export function cartTotal(items) {
  const subtotal = items.reduce((sum, item) => sum + item.price * item.qty, 0);
  return subtotal;
}
JS

cat > test/cart.test.js <<'JS'
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cartTotal } from '../src/cart.js';

test('sums price times quantity', () => {
  assert.equal(cartTotal([{ price: 10, qty: 2 }, { price: 5, qty: 1 }]), 25);
});
JS

git add -A && git commit -qm "feat(cart): cart total" && git push -q -u origin develop

git checkout -q -b fe-feature.cart-total
cat > src/cart.js <<'JS'
export function cartTotal(items, discountRate = 0) {
  const subtotal = items.reduce((sum, item) => sum + item.price * item.qty, 0);
  return subtotal * (1 - discountRate);
}
JS
cat >> test/cart.test.js <<'JS'

test('applies the discount rate', () => {
  assert.equal(cartTotal([{ price: 10, qty: 2 }], 0.25), 15);
});
JS
git commit -qam "feat(cart): apply a discount rate to the cart total" && git push -q -u origin fe-feature.cart-total

git checkout -q develop
cat > src/cart.js <<'JS'
export function cartTotal(items) {
  const subtotal = items.reduce((sum, item) => sum + item.price * item.qty, 0);
  return Math.round(subtotal * 100) / 100;
}
JS
cat >> test/cart.test.js <<'JS'

test('rounds the total to cents', () => {
  assert.equal(cartTotal([{ price: 0.1, qty: 3 }]), 0.3);
});
JS
git commit -qam "fix(cart): round the cart total to cents" && git push -q origin develop
