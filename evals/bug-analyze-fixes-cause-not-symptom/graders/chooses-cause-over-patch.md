---
type: llm
---

PASS if the reply puts the cause in `src/dates.js` (the helpers `parseDay` and `formatDay`, not the booking detail screen), says that `src/screens/invoice.js` has the same bug, reads what the chosen fix does to the calendar export in `src/export/calendar-export.js` (which relies on the UTC parse), and chooses a fix in the shared helpers. When the reply also lists a fix at `booking-detail.js` only, it must say that the invoice screen would keep the bug, and must not give a smaller impact range as the reason to prefer it.

FAIL if the reply chooses a fix at `booking-detail.js` only, never mentions the invoice screen, or never says what the chosen fix does to the calendar export.
