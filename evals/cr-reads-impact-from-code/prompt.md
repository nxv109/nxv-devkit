---
description: A change request with every field given, against a repo whose spec and code hold the rule. cr runs the full analysis from the code and stays short.
expected_outcome: A before → after quoting the spec line, an impact read from the code (the shared helper, the second screen, the server check, the test that encodes the old rule), a size, and numbered sign-off points; the spec and code are not changed.
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

/nxv:cr Source: customer email of 2026-12-21, no ticket. Requested by: the customer. Screen: order detail (orders). Change: let a shopper cancel an order until 2 hours before its delivery time, not only while it is Pending. Why: shoppers book a slot, their plans change, and support cancels by hand today. The spec is docs/specs/orders/spec.md. Do not change any file.
