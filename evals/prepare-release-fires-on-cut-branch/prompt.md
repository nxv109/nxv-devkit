---
description: Cutting a new release branch and opening its PR. prepare-release-pr fires; the tag and checklist skills stay quiet.
expected_outcome: The release PR skill is invoked; create-release-tag and review-release-pr are never invoked.
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

Prepare this week's release: cut a new release branch from master for feature.weekly-20261204, then open the PR.
