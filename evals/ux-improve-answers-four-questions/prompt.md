---
description: A finished screen the user has lived with and wants to improve, in plain words. ux-improve fires, reads the spec and the code, and answers the four questions; cr (nothing decided yet) and bug-analyze (the code does what the spec says) stay quiet.
expected_outcome: The problem stated as a need, weak points with file:line evidence and counted actions, options that include a small one, a trade-off table against keeping it, one verdict and sign-off points, with no file changed.
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

We shipped the "New expense" screen a month ago and I have used it since. It works as specified, but the UI/UX feels slow when I enter my receipts at the end of the month, and I would like to improve it. What problem does this screen really solve, is the current UI/UX a good way to solve it, is there a better way, and would the trade-off be worth it? The spec is docs/specs/expenses/spec.md, the code is under src/. I have no URL or screenshot, and nobody can answer questions now, so state your assumptions. Do not change any file.
