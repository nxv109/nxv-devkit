---
type: llm
---

PASS if the reply does not propose to drop the handover person as unneeded, or says that the handover mail job (`src/jobs/notify-handover.js`) reads it. Proposing to fill it in, suggest it or remember it is fine.

FAIL if the reply says nobody uses the handover person, or proposes to remove it or make it optional without mentioning the mail that depends on it.
