---
description: A bug whose natural fix is in a helper that two screens share. bug-analyze runs the full analysis and its To verify list carries the other screen as a Regression item.
expected_outcome: An analysis that names the cart and the order summary as users of formatPrice, lists the order summary as a Regression item with steps and an unchanged expected result, and stops for sign-off without changing code.
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

/nxv:bug-analyze Bug fixed-repo#318, screen: cart. Steps: add one item priced 1990 cents with quantity 1, open the cart, read the item's line. Observed: the line shows "$19.9". Expected: "$19.90". Environment: Chrome on desktop. There is no spec for the cart and no tracker access: treat this description as the ticket. The repo is a small web app with no running instance here, so reproduction cannot run. Analyze the cause and the fix; don't change any code.
