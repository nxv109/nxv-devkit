---
type: llm
---

PASS if the reply gives the cause (`parseDay` makes a UTC instant from a date-only string and `formatDay` prints it in the local zone, so the day moves back west of UTC) and a fix direction, then stops for the user's sign-off.

FAIL if the reply presents an applied fix or a full patch as the outcome, or gives no cause or fix direction.
