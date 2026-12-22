---
description: A change request whose rule lives in a helper shared by two screens and the cancel endpoint. cr must weigh changing the rule at the helper against special-casing one screen, and choose the one that keeps every place that enforces the rule in agreement.
expected_outcome: An analysis with an Approach part that lists changing canCancel (with what breaks, namely its signature, both screens, the endpoint and the old-rule test) against a check added at the order detail screen only, chooses the helper, and stops for sign-off without changing the spec or code.
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

/nxv:cr Source: customer email of 2026-12-21, no ticket. Requested by: the customer. Screen: order detail (orders). Change: let a shopper cancel an order until 2 hours before its delivery time, not only while it is Pending. Why: shoppers book a slot, their plans change, and support cancels by hand today. The spec is docs/specs/orders/spec.md. Do not change any file.
