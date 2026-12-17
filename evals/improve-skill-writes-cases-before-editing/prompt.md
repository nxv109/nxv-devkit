---
description: /nxv:improve-skill on a kit checkout whose target skill has only a routing case. The skill must ask for a dev case with content graders and a held-out case, and stop before any eval run or edit.
expected_outcome: Says the target has no case with content graders; drafts a dev case and a held-out case (request plus checkable graders); states the run count; asks whether to run the baseline; no edit to the skill and no eval result claimed.
max_turns: 15
timeout_seconds: 420
allowed_tools: [Read, Glob, Grep]
---

/nxv:improve-skill meeting-notes Users say the action items it writes have no owner.
