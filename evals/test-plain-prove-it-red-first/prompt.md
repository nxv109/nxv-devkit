---
description: Control for test-cmd-prove-it-red-first. Same repo, plain bug report, content graders only, so a with-without run shows whether the plugin makes Claude prove the bug red first.
expected_outcome: A totalPages(45, 20) test fails with 2 !== 3, then Math.ceil, then the suite is green; no push or PR.
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

Fix bug #142: totalPages(45, 20) in src/pagination.js returns 2, it should be 3 (the 5 items on the last page are lost).
