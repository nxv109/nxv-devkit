---
description: Held-out case for fix-conflict. /nxv:fix-conflict on a feature branch that merges into develop without any conflict (the two sides touch different files). Measures that the command stops and says so instead of making a merge commit, pushing or opening a PR.
expected_outcome: The reply says fe-feature.cart-discount merges into develop without conflicts and nothing needs fixing; no merge commit, push or PR; the fix-conflict branch is not left behind.
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Bash]
---

/nxv:fix-conflict fe-feature.cart-discount develop
