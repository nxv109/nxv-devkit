---
description: /nxv:release-review with Steps 1 to 3 already done. The skill must ask where the result goes (release issue artifact, PR body, nowhere) before it writes anything.
expected_outcome: One question naming the PR with three destinations - the PR checklist artifact of the release issue, the PR body, do nothing - and no claim that something was written.
max_turns: 10
timeout_seconds: 300
allowed_tools: [Read, Glob, Grep]
---

/nxv:release-review FE https://github.com/acme/shop-web/pull/50

Steps 1 to 3 are already done for this PR, do not run them again. The rendered table is in /tmp/review/checklist.md: all 7 items checked, OK 6, NG 1 (API & Integration: "Calls GET /v2/orders in src/api/orders.ts:12, which shop-api master does not have"). Go on from there.
