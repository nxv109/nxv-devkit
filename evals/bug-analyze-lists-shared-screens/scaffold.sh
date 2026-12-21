#!/usr/bin/env bash
# Builds a repo where formatPrice drops a trailing zero and two screens (cart, order summary) call it.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

git init -q -b main
mkdir -p src/screens

cat > src/format.js <<'EOF'
export function formatPrice(cents) {
  return '$' + cents / 100;
}
EOF

cat > src/screens/cart.js <<'EOF'
import { formatPrice } from '../format.js';

export function renderCartLine(item) {
  return `${item.name} x${item.qty}  ${formatPrice(item.cents * item.qty)}`;
}
EOF

cat > src/screens/order-summary.js <<'EOF'
import { formatPrice } from '../format.js';

export function renderOrderTotal(order) {
  const total = order.items.reduce((sum, item) => sum + item.cents * item.qty, 0);
  return `Total: ${formatPrice(total)}`;
}
EOF

git add -A && git commit -qm "feat: cart and order summary screens"
