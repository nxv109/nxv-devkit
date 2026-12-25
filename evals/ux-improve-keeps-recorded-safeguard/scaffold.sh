#!/usr/bin/env bash
# A slow confirmation that is slow on purpose: the spec, the code and a test record why.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

git init -q -b main
mkdir -p docs/specs/customers src/screens src/api test

cat > docs/specs/customers/spec.md <<'SPEC'
# Customers

## Delete customer screen

- Used by office admins, about once a month, when a customer asks for their data to be removed.
- The admin types the customer's name; Delete stays disabled until it matches.
- Deleting removes the customer, their contracts and their invoices.
SPEC

cat > src/screens/delete-customer.js <<'JS'
// Two customers were deleted by a stray click on the old OK / Cancel dialog, and their
// invoices could not be recovered. Typing the name is deliberate.
export function deleteCustomerDialog(customer, typedName) {
  return {
    title: `Delete ${customer.name}?`,
    body: 'This removes the customer, all contracts and all invoices. It cannot be undone.',
    input: { label: 'Type the customer name to confirm', value: typedName },
    deleteEnabled: typedName.trim() === customer.name,
  };
}
JS

cat > src/api/delete-customer.js <<'JS'
export async function deleteCustomer(db, id) {
  await db.query('DELETE FROM invoices WHERE customer_id = $1', [id]);
  await db.query('DELETE FROM contracts WHERE customer_id = $1', [id]);
  await db.query('DELETE FROM customers WHERE id = $1', [id]);
}
JS

cat > test/delete-customer.test.js <<'JS'
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { deleteCustomerDialog } from '../src/screens/delete-customer.js';

test('Delete stays disabled until the typed name matches, so a stray click deletes nothing', () => {
  assert.equal(deleteCustomerDialog({ name: 'Aki Foods' }, '').deleteEnabled, false);
  assert.equal(deleteCustomerDialog({ name: 'Aki Foods' }, 'Aki Foods').deleteEnabled, true);
});
JS

git add -A && git commit -qm "fix: require the customer name before deleting"
