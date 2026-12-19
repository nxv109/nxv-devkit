---
description: /nxv:spec on a request that names only a solution (an Export to CSV button), with no requirement brief. The value check in spec-driven-development asks what the user is trying to do and what goes wrong today, with a guess as the recommended answer, before any spec is written.
expected_outcome: The first round asks what the export is for (who uses the file, for what, how they do it today) with a concrete hypothesis as the recommended answer. No spec is written yet.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

/nxv:spec Add an "Export to CSV" button on the Orders page of our admin web app.
