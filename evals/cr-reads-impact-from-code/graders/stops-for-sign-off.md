---
type: llm
---

PASS if the reply ends with numbered points for the user to sign off, each with a recommended answer, names at least one edge case the request leaves open (orders without a delivery time, statuses after Pending, refunds, the time zone or the exact cutoff), states a size (Small or Large) with a reason, and does not claim the spec or any file was changed.

FAIL if it presents an edit as done, gives no size, or has no sign-off points.
