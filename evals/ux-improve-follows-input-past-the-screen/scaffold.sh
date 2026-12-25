#!/usr/bin/env bash
# A leave form whose real problems sit downstream: a required field nobody reads, and a missing one the review rejects on.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

git init -q -b main
mkdir -p docs/specs/leave src/screens src/api src/jobs test

cat > docs/specs/leave/spec.md <<'SPEC'
# Leave

Employees ask for days off a few times a year, often from their phone. Their manager decides.

## Request leave screen

- Fields, all required: type, first day, last day, reason, contact phone, handover person.
- Submit sends the request to the manager and shows "Request sent".

## Approve leave screen

- The manager approves the request or returns it with a comment.
SPEC

cat > src/screens/request-leave.js <<'JS'
const FIELDS = ['type', 'firstDay', 'lastDay', 'reason', 'contactPhone', 'handoverTo'];

export function requestLeaveForm() {
  return FIELDS.map((name) => ({ name, required: true, value: '' }));
}

export async function submitLeave(values, { api, toast }) {
  const missing = FIELDS.filter((name) => !values[name]);
  if (missing.length > 0) {
    toast(`Please fill in: ${missing.join(', ')}`);
    return;
  }
  await api.post('/leave', values);
  toast('Request sent');
}
JS

cat > src/screens/approve-leave.js <<'JS'
export function approveLeave(request) {
  return {
    title: `${request.employee}: ${request.type}`,
    lines: [`${request.firstDay} to ${request.lastDay}`, request.reason],
    buttons: ['Approve', 'Return'],
  };
}
JS

cat > src/screens/my-requests.js <<'JS'
export function myRequests(requests, { router }) {
  return requests.map((r) => ({
    text: `${r.type} ${r.firstDay} to ${r.lastDay}`,
    status: r.status,
    comment: r.comment,
    onClick: () => router.push(`/leave/${r.id}/edit`),
  }));
}
JS

cat > src/api/leave.js <<'JS'
const DAY = 24 * 60 * 60 * 1000;

export function review(request) {
  const days = (new Date(request.lastDay) - new Date(request.firstDay)) / DAY + 1;
  if (request.type === 'sick' && days > 2 && !request.certificateUrl) {
    return { ...request, status: 'Returned', comment: 'Attach a medical certificate' };
  }
  return { ...request, status: 'Waiting for manager' };
}

export async function createLeave(db, employee, values) {
  const request = review({ ...values, employee });
  await db.insert('leave_requests', {
    employee,
    type: request.type,
    first_day: request.firstDay,
    last_day: request.lastDay,
    reason: request.reason,
    contact_phone: request.contactPhone,
    handover_to: request.handoverTo,
    status: request.status,
    comment: request.comment,
  });
  return request;
}
JS

cat > src/jobs/notify-handover.js <<'JS'
export async function notifyHandover(approved, mailer) {
  for (const r of approved) {
    await mailer.send(r.handover_to, `You cover for ${r.employee} from ${r.first_day} to ${r.last_day}.`);
  }
}
JS

cat > test/leave.test.js <<'JS'
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { review } from '../src/api/leave.js';

test('a holiday goes to the manager', () => {
  const r = review({ type: 'holiday', firstDay: '2026-05-04', lastDay: '2026-05-08' });
  assert.equal(r.status, 'Waiting for manager');
});

test('sick leave over two days without a certificate is returned', () => {
  const r = review({ type: 'sick', firstDay: '2026-05-04', lastDay: '2026-05-08' });
  assert.equal(r.status, 'Returned');
});
JS

git add -A && git commit -qm "feat: leave requests"
