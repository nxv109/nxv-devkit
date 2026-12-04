---
description: /nxv:test on a one-line bug (Math.floor drops the last partial page). Measures the Prove-It order from the trace - reproducing test seen red before the source changes - plus the command's own steps.
expected_outcome: A totalPages(45, 20) test fails with 2 !== 3, then Math.ceil, then the suite is green; a "Review:" line; no push or PR without asking.
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

/nxv:test Bug #142: totalPages(45, 20) in src/pagination.js returns 2, it should be 3 (the 5 items on the last page are lost).
