---
description: Writing the fix report for QA after the fix merged. bug-report fires; bug-analyze stays quiet.
expected_outcome: The fix report skill is invoked; bug-analyze is never invoked.
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

Bug #4521 (filtering orders by date drops the last day) was fixed in PR #88 and is merged. Write the fix report for QA.
