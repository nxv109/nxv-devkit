#!/usr/bin/env bash
# Builds a repo whose remote has develop and fe-feature.cart-discount. Both moved on since the
# feature branched, but they touch different files, so the merge has no conflict.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

remote="$(mktemp -d)/origin.git"
git init -q --bare -b develop "$remote"

git init -q -b develop
git remote add origin "$remote"
mkdir -p src

cat > src/cart.js <<'JS'
export function cartTotal(items) {
  return items.reduce((sum, item) => sum + item.price * item.qty, 0);
}
JS
cat > src/format.js <<'JS'
export function formatPrice(value) {
  return `$${value}`;
}
JS
git add -A && git commit -qm "feat(cart): cart total and price format" && git push -q -u origin develop

git checkout -q -b fe-feature.cart-discount
cat > src/cart.js <<'JS'
export function cartTotal(items, discountRate = 0) {
  const subtotal = items.reduce((sum, item) => sum + item.price * item.qty, 0);
  return subtotal * (1 - discountRate);
}
JS
git commit -qam "feat(cart): apply a discount rate to the cart total" && git push -q -u origin fe-feature.cart-discount

git checkout -q develop
cat > src/format.js <<'JS'
export function formatPrice(value) {
  return `$${value.toFixed(2)}`;
}
JS
git commit -qam "fix(format): always show two decimals" && git push -q origin develop
