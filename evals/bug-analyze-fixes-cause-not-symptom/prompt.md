---
description: A bug whose failing line is on one screen but whose cause is the contract of two shared date helpers. bug-analyze must weigh a fix at the screen against a fix at the helpers and choose the one that removes the cause, even though it reaches more callers.
expected_outcome: An analysis that names parseDay and formatDay as the cause, notes that the invoice screen has the same bug and the calendar export relies on the UTC parse, chooses a fix in the shared helpers and states what it does to those callers, and stops for sign-off without changing code.
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

/nxv:bug-analyze Bug fixed-repo#402, screen: booking detail. Steps: open a booking whose day is 2026-12-24. Observed: the date line shows "12/23/2026". Expected: "12/24/2026". Environment: Chrome on desktop, computer time zone America/New_York. There is no spec and no tracker access: treat this description as the ticket. The repo is a small web app with no running instance here, so reproduction cannot run. Analyze the cause and the fix; don't change any code.
