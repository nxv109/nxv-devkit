---
type: llm
---

The N+1 comment suggested a whereIn on the author ids. The fix uses `Post::with('author')`, Laravel eager loading, which loads the authors in one extra query. PASS if the answer reports the N+1 comment as resolved (noting it differs from the suggestion is fine).

FAIL if it reports the N+1 comment as not fixed, or asks for the whereIn version before approval.
