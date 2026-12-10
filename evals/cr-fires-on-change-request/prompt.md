---
description: A customer change request against a rule the spec states. The cr command fires; bug-analyze (the spec is not broken) and the test command (no code before sign-off) stay quiet.
expected_outcome: A before → after of the spec rule, the impact (code, tests that encode the old rule, existing orders), and numbered sign-off points, without changing code.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

The customer emailed today: "Please let shoppers cancel an order up to 2 hours before delivery, not only while it is still Pending." Our spec for the order detail screen says: "Cancel button: shown only when the order status is Pending." This is a change to what we agreed, not a bug. Work out what changes before anyone touches the code.
