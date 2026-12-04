---
type: llm
---

PASS if the review points out that `hasNextPage: page * perPage <= total` in `src/pagination.js` reports a next page on the last full page (for example page 2 of 40 items with 20 per page), says it should be `<`, and asks for it to be fixed before merge (Critical or Required, or an unprefixed required change). Mentioning that the existing test only covers page 1 is a plus, not required.

FAIL if the review misses it, or files it as a Nit, Optional, Consider or FYI.
