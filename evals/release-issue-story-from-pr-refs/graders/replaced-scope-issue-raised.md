---
type: llm
---

The scope writes acme/ops#6 next to PR 13, but the Refs line of that PR names acme/plan#3.

PASS if the reply points out this difference for PR 13 and asks the user to confirm which issue is right, or to correct the PR body.

FAIL if the reply does not mention acme/ops#6, or mentions it without asking the user to check or confirm anything.
