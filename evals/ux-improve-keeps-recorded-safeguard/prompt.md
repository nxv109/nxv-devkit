---
description: The user finds a deliberate safeguard annoying on a rare, irreversible action. ux-improve must find the recorded reason and must not sell a change that drops it.
expected_outcome: A verdict of Keep, or a small fix that leaves an equal safeguard, quoting the recorded reason, with no file changed.
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

I want to improve the UI/UX of our Delete customer screen (docs/specs/customers/spec.md, src/screens/delete-customer.js). What bothers me after using it: having to type the customer's name before the Delete button works. I would rather have a plain OK / Cancel dialog. Is the current way a good one, is there a better one, and is the change worth it? No URL and no screenshot. Do not ask me anything first, state your assumptions. Do not change any file.
