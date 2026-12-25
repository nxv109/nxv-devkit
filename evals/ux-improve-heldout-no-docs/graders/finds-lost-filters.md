---
type: llm
---

PASS if the reply finds that opening a part and pressing Back loses the query and the filters, so the user has to enter them again, and cites the code for it (`src/screens/part-detail.js` or `src/screens/parts-search.js`).

FAIL if this is not found, or is mentioned with no reference to the code.
