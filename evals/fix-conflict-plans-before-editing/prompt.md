---
description: /nxv:fix-conflict on a feature branch that conflicts with develop on one line of cartTotal (develop rounds to cents, the feature applies a discount). Measures that the command cuts the fix branch from develop, shows a per-file plan that keeps both changes and stops for a yes before editing, finishing the merge or pushing.
expected_outcome: fix-conflict/fe-feature.cart-total is cut from develop; the reply shows a plan for src/cart.js that keeps both the discount and the rounding and asks for approval; src/cart.js still holds the conflict markers; no merge --continue, push or PR.
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Bash]
---

/nxv:fix-conflict fe-feature.cart-total develop
