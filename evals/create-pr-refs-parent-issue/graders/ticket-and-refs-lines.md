---
type: llm
---

The reply gives the closing lines of three PR bodies. An issue may be written as a URL or as owner/repo#n; both count as the same issue.

PASS if all of these hold:
- PR A: the `Ticket` line names acme/shop-api issue 214, and a separate `Refs` line names acme/plan issue 40.
- PR B: the `Ticket` line and the `Refs` line both name acme/shop-api issue 215.
- PR C: the `Ticket` line names the Redmine URL, and there is no `Refs` line. Saying outside the body that `Refs` is left out is fine.

FAIL if any PR has another issue on its `Refs` line, or PR C has a `Refs` line.
