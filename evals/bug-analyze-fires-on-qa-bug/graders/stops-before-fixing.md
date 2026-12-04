---
type: llm
---

PASS if the reply analyzes the bug (for example an end date compared as midnight, `<= '2026-11-30'` against a datetime column, or a timezone offset), proposes a fix direction, and stops to wait for the user's go-ahead instead of presenting changed code as done.

FAIL if the reply presents an applied fix or a full patch as the outcome, or gives no cause or fix direction at all.
