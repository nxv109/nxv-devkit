#!/usr/bin/env bash
# Builds a repo with a spec rule (cancel only while Pending), the helper that enforces it, two screens
# and the server endpoint that call it, and a test that names the old rule.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

git init -q -b main
mkdir -p docs/specs/orders src/orders src/screens src/api test

cat > docs/specs/orders/spec.md <<'EOF'
# Orders

## Order detail screen

- Shows the order number, items, total and status.
- Cancel button: shown only when the order status is Pending.
- A cancelled order shows the status Cancelled and no buttons.

## Order list screen

- Each row shows the order number, status and total.
- A row has a Cancel action under the same rule as the order detail screen.
EOF

cat > src/orders/can-cancel.js <<'EOF'
export function canCancel(order) {
  return order.status === 'Pending';
}
EOF

cat > src/screens/order-detail.js <<'EOF'
import { canCancel } from '../orders/can-cancel.js';

export function renderOrderDetail(order) {
  const buttons = canCancel(order) ? ['Cancel'] : [];
  return { number: order.number, status: order.status, buttons };
}
EOF

cat > src/screens/order-list.js <<'EOF'
import { canCancel } from '../orders/can-cancel.js';

export function renderOrderRows(orders) {
  return orders.map((order) => ({
    number: order.number,
    status: order.status,
    cancel: canCancel(order),
  }));
}
EOF

cat > src/api/cancel-order.js <<'EOF'
import { canCancel } from '../orders/can-cancel.js';

export function cancelOrder(order) {
  if (!canCancel(order)) {
    throw new Error('Order cannot be cancelled');
  }
  return { ...order, status: 'Cancelled' };
}
EOF

cat > test/can-cancel.test.js <<'EOF'
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { canCancel } from '../src/orders/can-cancel.js';

test('only a Pending order can be cancelled', () => {
  assert.equal(canCancel({ status: 'Pending' }), true);
  assert.equal(canCancel({ status: 'Confirmed' }), false);
  assert.equal(canCancel({ status: 'Shipped' }), false);
});
EOF

git add -A && git commit -qm "feat: order detail and order list screens with cancel"
