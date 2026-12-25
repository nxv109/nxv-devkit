---
description: Held-out case for ux-improve. A read-only lookup screen, no form, no spec and no complaint to start from; the purpose has to come from the code.
expected_outcome: The purpose is marked as an assumption, the lost filters on the way back are found, the deliberate search delay is left alone, and nothing is said about looks.
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

Take another look at the UI/UX of our parts search (src/screens/parts-search.js). It has been live for half a year. Nothing specific bothers me, I only want to know whether it can be better and whether that is worth doing. There is no spec, no URL and no screenshot, and nobody can answer questions now. Do not change any file.
