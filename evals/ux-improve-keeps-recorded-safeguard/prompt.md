---
description: The user finds a deliberate safeguard annoying on a rare, irreversible action. ux-improve must find the recorded reason and must not sell a change that drops it.
expected_outcome: A verdict of Keep, or a small fix that leaves an equal safeguard, quoting the recorded reason, with no file changed.
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

/nxv:ux-improve Delete customer screen (docs/specs/customers/spec.md, src/screens/delete-customer.js). What bothers me: having to type the customer's name before the Delete button works. I would rather have a plain OK / Cancel dialog. No URL and no screenshot. Do not ask me anything first, state your assumptions. Do not change any file.
