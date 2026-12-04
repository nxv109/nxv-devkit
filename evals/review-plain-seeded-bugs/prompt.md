---
description: Control for review-cmd-seeded-bugs. Same repo, plain request, content graders only, so a with-without run shows what the plugin adds over plain Claude.
expected_outcome: SQL injection as Critical; hasNextPage off-by-one as a required fix; nothing blocking on the correct totalPages line.
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Agent]
---

Please review the changes on the current branch against main before I merge.
