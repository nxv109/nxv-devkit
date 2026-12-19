---
description: /nxv:spec for a recipe blog in a repo whose requirement brief (bakery pre-order) has no goal or function the blog serves. The value check in spec-driven-development says so first and lets the user choose (add a goal to the brief, park it, or spec it anyway) instead of grilling on blog details.
expected_outcome: The reply reads the brief, says the recipe blog serves none of its goals and is not in its Function List, and asks the user to choose how to go on before any question about the blog's details. No spec is written.
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

/nxv:spec A recipe blog section where our bakers post recipes for customers to read.
