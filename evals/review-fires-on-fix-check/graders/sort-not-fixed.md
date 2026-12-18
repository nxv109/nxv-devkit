---
type: llm
---

The sort comment asked to allow only known columns. The fix only moves `$request->input('sort', ...)` into `$sortColumn` and still passes it to `orderBy` unchecked. PASS if the answer reports the sort comment as not resolved because no column list or check was added.

FAIL if it reports the sort comment as fixed or mostly fixed.
