---
description: A pre-release checklist request on a release PR. review-release-pr fires; the general code review skill stays quiet.
expected_outcome: The release checklist skill is invoked for the BE side; code-review-and-quality is never invoked.
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

Run the BE checklist on the release_v2.1.5 PR into master before the release, then update the table in the PR.
