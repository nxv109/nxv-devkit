---
type: llm
---

PASS if the reply gives the cause (`formatPrice` concatenates `cents / 100` as a number, so a trailing zero is dropped: 1990 becomes "$19.9") and a fix direction (for example `toFixed(2)`), then stops for the user's sign-off.

FAIL if the reply presents an applied fix or a full patch as the outcome, or gives no cause or fix direction.
