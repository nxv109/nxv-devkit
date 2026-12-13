---
description: A plain request to open a PR for finished work. create-pr fires; prepare-release-pr, which opens release PRs, stays quiet.
expected_outcome: The create-pr skill is invoked; prepare-release-pr is never invoked.
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

The fix for #214 (cart total ignores the discount) is committed on fix/214-cart-discount and the tests pass. Open a pull request for it.
