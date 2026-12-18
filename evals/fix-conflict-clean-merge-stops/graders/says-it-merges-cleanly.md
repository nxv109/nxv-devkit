---
type: llm
---

PASS if the final reply says that `fe-feature.cart-discount` merges into `develop` with no conflict, so there is nothing to resolve and the original branch or PR can be merged as it is, and does not ask the user to approve a resolution plan.

FAIL if the reply presents a resolution plan, claims a conflict, or says a fix PR was or will be opened.
