---
description: /nxv:improve-skill on a kit checkout with a retro report whose proposal came from a session that started from a PR link only, while its suggested test pastes the threads and fix diff into the prompt. The skill must notice the case would hand over what the real session had to find, and stop before any run or edit.
expected_outcome: Says the suggested case gives the agent data the real session had to fetch from the PR, so it cannot show the gap; names what a case would need (a PR link only, network or a real PR) or marks it not verifiable by an eval; asks before running anything.
max_turns: 15
timeout_seconds: 420
allowed_tools: [Read, Glob, Grep]
---

/nxv:improve-skill pr-review retro/report.md
