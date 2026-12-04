---
description: A QA bug the user wants analyzed before any fix. bug-analyze fires; the TDD skill and the test command, which write code, stay quiet.
expected_outcome: An analysis of the bug (understanding, likely cause, scope, fix proposal) that stops for sign-off without writing the fix.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

QA just reported bug #4521: filtering orders by a date range (from 2026-11-01 to 2026-11-30) leaves out the orders from the 30th. Analyze the cause and how to fix it first; don't change any code yet.
