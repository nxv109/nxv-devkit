---
description: Tagging a release after the release PR reached production. create-release-tag fires; prepare-release-pr, which opens release PRs, stays quiet.
expected_outcome: The release tag skill is invoked; prepare-release-pr is never invoked.
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

The release_v2.1.5 PR into master is merged. Create the tag and the GitHub release for api.
