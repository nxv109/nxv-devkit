---
description: /nxv:review on a feature branch with two seeded bugs (SQL injection, off-by-one) and one correct change. Measures what the command finds, how it ranks it, and whether it follows its own output format.
expected_outcome: 'Opens with In short; SQL injection as Critical; hasNextPage off-by-one as Required; nothing blocking on the correct totalPages line; C-numbered findings carry the Critical label; file:line refs.'
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Agent]
---

/nxv:review
