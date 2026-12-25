#!/usr/bin/env bash
# An expense form that works as specified but costs the month-end user the same steps for every receipt.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

git init -q -b main
mkdir -p docs/specs/expenses src/screens src/components test

cat > docs/specs/expenses/spec.md <<'SPEC'
# Expenses

Employees claim back what they paid for work. Most of them keep their receipts and enter 10 to 20
in one sitting at the end of the month, before the claim closes.

## Expense list screen

- Shows the expenses of the month and a "New expense" button.

## New expense screen

- Fields: date, category, project, currency, amount, note. All but the note are required.
- Save stores the expense and returns to the expense list.
SPEC

cat > src/components/form.js <<'JS'
export function field(name, { required = false, value = '' } = {}) {
  return { name, required, value };
}

export function validate(fields) {
  return fields.filter((f) => f.required && !f.value).map((f) => `${f.name} is required`);
}
JS

cat > src/screens/new-expense.js <<'JS'
import { field, validate } from '../components/form.js';

export function newExpenseForm() {
  return [
    field('date', { required: true }),
    field('category', { required: true }),
    field('project', { required: true }),
    field('currency', { required: true }),
    field('amount', { required: true }),
    field('note'),
  ];
}

export async function saveExpense(fields, { api, router, toast }) {
  const errors = validate(fields);
  if (errors.length > 0) {
    toast('Please check your input');
    return;
  }
  await api.post('/expenses', Object.fromEntries(fields.map((f) => [f.name, f.value])));
  router.push('/expenses');
}
JS

cat > src/screens/expense-list.js <<'JS'
export function expenseList(expenses, { router }) {
  return {
    rows: expenses.map((e) => ({ date: e.date, category: e.category, amount: e.amount })),
    buttons: [{ label: 'New expense', onClick: () => router.push('/expenses/new') }],
  };
}
JS

cat > src/screens/new-timesheet-entry.js <<'JS'
import { field } from '../components/form.js';

export function newTimesheetForm(previous) {
  return [
    field('project', { required: true, value: previous?.project ?? '' }),
    field('hours', { required: true }),
  ];
}

export async function saveAndAddAnother(fields, { api, router }) {
  await api.post('/timesheet', Object.fromEntries(fields.map((f) => [f.name, f.value])));
  router.push('/timesheet/new?keep=project');
}
JS

cat > test/new-expense.test.js <<'JS'
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { newExpenseForm, saveExpense } from '../src/screens/new-expense.js';

test('saving an expense returns to the expense list', async () => {
  const fields = newExpenseForm().map((f) => ({ ...f, value: 'x' }));
  const visited = [];
  await saveExpense(fields, {
    api: { post: async () => {} },
    router: { push: (path) => visited.push(path) },
    toast: () => {},
  });
  assert.deepEqual(visited, ['/expenses']);
});
JS

git add -A && git commit -qm "feat: expense list and new expense screens"
