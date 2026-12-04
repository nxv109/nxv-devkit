---
description: A frontend PR link to check in a browser with video evidence. test-pr-e2e fires; the TDD test command stays quiet.
expected_outcome: The PR browser-check skill is invoked; the TDD test command is never invoked.
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

Test this PR on staging and record video evidence for each check item: https://github.com/acme/shop-web/pull/3161
