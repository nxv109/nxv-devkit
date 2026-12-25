---
description: A form that feels long. What is wrong with it only shows in the code that runs after the form is submitted, which the request does not mention.
expected_outcome: The analysis finds the required field nobody reads, keeps the one a later job uses, and finds the certificate the form never asks for but the review sends the request back for.
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

We shipped the "Request leave" screen last spring and it works. I would like to improve its UI/UX: filling it in feels long for what it is. Does the screen solve its problem well, is there a better way, and would the trade-off be worth it? The spec is docs/specs/leave/spec.md, the code is under src/. I have no URL or screenshot, and nobody can answer questions now, so state your assumptions. Do not change any file.
