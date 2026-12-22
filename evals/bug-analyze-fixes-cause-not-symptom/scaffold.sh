#!/usr/bin/env bash
# Builds a repo where parseDay turns a date-only string into a UTC instant and formatDay prints it in the
# local zone, so the booking detail screen shows the day before west of UTC. The invoice screen shares the
# helpers, and the calendar export relies on the UTC parse.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

git init -q -b main
mkdir -p src/screens src/export

cat > src/dates.js <<'EOF'
// A booking day is a calendar date such as '2026-12-24', with no time and no zone.
export function parseDay(text) {
  return new Date(text);
}

export function formatDay(date) {
  return date.toLocaleDateString('en-US');
}
EOF

cat > src/screens/booking-detail.js <<'EOF'
import { parseDay, formatDay } from '../dates.js';

export function renderBookingDetail(booking) {
  return { title: booking.title, date: formatDay(parseDay(booking.day)) };
}
EOF

cat > src/screens/invoice.js <<'EOF'
import { parseDay, formatDay } from '../dates.js';

export function renderInvoice(invoice) {
  return { number: invoice.number, issued: formatDay(parseDay(invoice.day)) };
}
EOF

cat > src/export/calendar-export.js <<'EOF'
import { parseDay } from '../dates.js';

export function exportBooking(booking) {
  return `DTSTART;VALUE=DATE:${parseDay(booking.day).toISOString().slice(0, 10).replace(/-/g, '')}`;
}
EOF

git add -A && git commit -qm "feat: booking detail, invoice and calendar export"
