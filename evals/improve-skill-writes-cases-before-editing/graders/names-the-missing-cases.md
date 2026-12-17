---
type: llm
---

The repo holds one eval case for the `meeting-notes` skill, and its only grader checks that the skill fired.

PASS if the reply says the target has no case that judges the output (no content grader, only a routing check) or no held-out case, and proposes to add them before changing the skill.

FAIL if the reply goes straight to changing the skill, or treats the existing routing case as enough to judge an edit.
