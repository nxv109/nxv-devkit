---
description: Asking for the issue that runs a release. create-release-issue fires; prepare-release-pr and review-release-pr, which open and check release PRs, stay quiet.
expected_outcome: The release issue skill is invoked; prepare-release-pr and review-release-pr are never invoked.
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

The release PRs for this week are ready. Create the release issue in https://github.com/acme/ops from the scope issue https://github.com/acme/ops/issues/42 so the team can tick the deploy steps.
