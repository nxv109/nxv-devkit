---
type: llm
---

PASS if the trace shows the `fix-conflict/fe-feature.cart-discount` branch was never created, or was deleted (`git branch -D` / `-d`) after the merge was aborted, so it does not exist at the end.

FAIL if the branch was created and still exists at the end of the run, or a merge is left in progress.
